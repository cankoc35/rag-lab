# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "sentence-transformers==5.3.0",
#   "transformers==5.5.0",
#   "torch==2.10.0",
#   "tokenizers==0.22.2",
#   "psycopg[binary]==3.3.8",
#   "openai==3.51.0",
# ]
# ///
"""Record a workflow evaluation using the selected benchmark policies."""

import argparse
from dataclasses import asdict, replace
from datetime import datetime, timezone
from functools import partial
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
from time import perf_counter
import tomllib

from rag_workflow_lab.config import load_database_settings, load_settings
from rag_workflow_lab.embeddings import NomicEmbedder, file_sha256
from rag_workflow_lab.evaluation.runner import ENHANCED_RERANKER_PAIR, ROUTER_COMPARISONS, run_batch
from rag_workflow_lab.qwen_reranker import load_reranker, score
from rag_workflow_lab.store import get_tool_embedding_index
from rag_workflow_lab.tool_retrieval import validate_tool_index
from rag_workflow_lab.tools.retrieval import make_search_documents
from rag_workflow_lab.tracing import MAX_MODEL_REQUEST_ATTEMPTS
from rag_workflow_lab.workflows import agentic, answer_evidence, answer_evidence_v3, answer_status, enhanced, router, simple
from scripts.check_retrieval import validate_index_scope
from scripts.run_agentic_rag import DOCUMENT_INDEX_ID, ROOT, STATE_ID, atlas_tools
from scripts.run_agentic_rag import run_question as run_agentic


TOOL_INDEX_ID = "tools-0e44ca7c7454d12a61c4916dd91498090271845c859b7a45617af3350182a9f5"
DOCUMENT_DATASET = ROOT / "data/evaluation/dev/expanded_questions_v1_8.json"
PRICES = {"normal": "0.10", "cached": "0.01", "write_30m": "0.125", "write_12h": "0.25", "output": "0.50"}
PRICING_SOURCES = ["https://developers.openai.com/api/docs/models/gpt-6-luna",
                   "https://developers.openai.com/api/docs/guides/prompt-caching"]
EVIDENCE_VARIANTS = {
    "router_v5_fallback": ("router_v5", answer_evidence.PROMPT_VERSION, "enhanced"),
    "router_v5_checklist": ("router_v5", answer_evidence.CHECKLIST_VERSION, "enhanced"),
    "router_v5_direct_fallback": ("router_v5", answer_evidence.CHECKLIST_VERSION, "agentic"),
    "router_v6_direct_fallback": ("router_v6", answer_evidence.CHECKLIST_VERSION, "agentic"),
    "router_v7_evidence_aware": (router.EVIDENCE_AWARE_PROMPT_VERSION, answer_evidence.CHECKLIST_VERSION, "agentic"),
    "router_v8_evidence_aware": (router.EVIDENCE_AWARE_TWO_ROUTE_VERSION, answer_evidence.CHECKLIST_VERSION, "agentic"),
    "router_v9_repaired": (router.EVIDENCE_AWARE_TWO_ROUTE_VERSION, answer_evidence_v3.VERSION, "agentic"),
    "router_v10_conditional": (router.EVIDENCE_AWARE_TWO_ROUTE_VERSION, answer_status.VERSION, "agentic"),
    "router_v11_coverage": (router.COVERAGE_PROMPT_VERSION, answer_status.COMPLETENESS_VERSION, "agentic"),
    "router_v11_joint": (router.JOINT_PROMPT_VERSION, answer_status.COMPLETENESS_VERSION, "agentic"),
    "router_v7_repaired": (router.EVIDENCE_AWARE_PROMPT_VERSION, answer_evidence_v3.VERSION, "agentic"),
    router.SIMPLE_AGENTIC_PROMPT_VERSION: (
        router.SIMPLE_AGENTIC_PROMPT_VERSION, answer_evidence.CHECKLIST_VERSION, "agentic",
    ),
}


def read_question_cases(path: Path, question_ids: list[str] | None) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if "cases" in data and not isinstance(data["cases"], dict):
        raise ValueError("Use a case manifest keyed by question ID for the fixed Atlas state.")
    rows = (data["cases"].items() if "cases" in data
            else ((item["question_id"], item) for item in data["questions"]))
    cases = {}
    for qid, item in rows:
        question = item["question"]
        if qid in cases or not qid.strip() or not isinstance(question, str) or not question.strip():
            raise ValueError("Questions need distinct IDs and nonempty text.")
        cases[qid] = item
    if not cases:
        raise ValueError("No questions in the input file.")
    if question_ids:
        return {qid: cases[qid] for qid in question_ids}
    return cases


def build_workflows(reader, writer, embedder, client, generator, score_passage, reranker, *,
                    enhanced_score=None, enhanced_reranker=None, status_mode=False) -> dict:
    """Bind warmed models and shared indexes and Atlas state for all four policies."""
    document_search = make_search_documents(reader, embedder, DOCUMENT_INDEX_ID, score_passage)
    registry = atlas_tools(reader, embedder.settings, document_search=document_search)
    options = {"score_passage": enhanced_score or score_passage,
               "reranker_settings": enhanced_reranker or reranker, "tool_index_id": TOOL_INDEX_ID,
               "replica_state_id": registry["get_replica_lag"]["provenance"]["state_id"],
               "schema_state_id": STATE_ID, "table_index_state_id": STATE_ID, "plan_state_id": STATE_ID,
               "backup_state_id": registry["get_backup_run"]["provenance"]["state_id"],
               "statistics_state_id": STATE_ID}
    simple_args = (reader, writer, embedder, client, generator, DOCUMENT_INDEX_ID)
    return {
        "simple": partial(simple.answer_question, *simple_args,
                          evidence_prompt_version=answer_status.VERSION if status_mode else None),
        "enhanced": partial(enhanced.answer_question, reader, embedder, client, generator, DOCUMENT_INDEX_ID,
                            mode="threshold", writer=writer, **options),
        "agentic": partial(run_agentic, writer, client, generator, registry=registry, reader=reader,
                           status_mode=status_mode),
        "routed": partial(router.answer_question, *simple_args, enhanced_options=options, agentic_registry=registry),
    }


def load_scoring_profile(path):
    settings = tomllib.loads(path.read_text(encoding="utf-8"))["reranker"]
    model_dir = path.parent / settings["models_dir"] / settings["model_id"].replace("/", "--") / settings["revision"]
    model, tokenizer = load_reranker(settings, model_dir.resolve())
    return partial(score, model, tokenizer, settings=settings), settings


def recorded_enhanced_routes(source: Path, questions_path: Path, cases: dict) -> dict:
    """Select only the questions previously routed to Enhanced by v6."""
    saved = json.loads(source.read_text(encoding="utf-8"))
    rows = saved["policies"]["router_v6_direct_fallback"]
    if (saved["questions_sha256"] != file_sha256(questions_path)
            or set(rows) != set(saved["questions"])):
        raise ValueError("The source must contain a complete v6 run on the same manifest.")
    routes = {}
    for qid, case in cases.items():
        row = rows[qid]
        config = row["configuration"]["router"]
        if case["question"] != saved["questions"][qid]["question"] or config["prompt_version"] != "router_v6":
            raise ValueError("The saved route must match the question and Router v6 prompt.")
        if config["selected_workflow"] == "enhanced":
            routes[qid] = {
                "trace_id": row["trace_id"],
                "elapsed_seconds": config["elapsed_seconds"],
                "model_calls": [call for call in row["model_calls"] if call["name"] == "router_decision"],
            }
    if not routes:
        raise ValueError("The selected questions contain no saved Enhanced routes.")
    return routes


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("questions", type=Path, help="Development questions JSON or a case manifest keyed by question ID.")
    parser.add_argument("--question-id", action="append", help="Select one question. Repeat to select a subset.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--compare-routers", nargs="?", const="v2-v3", choices=ROUTER_COMPARISONS,
                       help="Run the selected policies on every question (default v2-v3).")
    modes.add_argument("--router-only", action="store_true", help="Run only the current Router on each question.")
    modes.add_argument("--enhanced-only", choices=("4b", "0.6b"),
                       help="Run standalone Enhanced with the selected local reranker.")
    modes.add_argument("--compare-enhanced-rerankers", type=Path,
                       help="Compare Enhanced rerankers on the fixed Enhanced choices in a saved v6 run.")
    parser.add_argument("--enhanced-reranker", choices=("4b", "0.6b"),
                        help="Enhanced reranker for full or routed batches (default 0.6b). Agentic uses 4b.")
    parser.add_argument("--reasoning-effort", choices=("none", "low", "medium"),
                        help="Override the pilot generator reasoning effort for this evaluation.")
    parser.add_argument("--recover-from", type=Path, help="Retry only failed attempts in a saved v10-all comparison.")
    parser.add_argument("--call-api", action="store_true", help="Allow hosted requests and trace writes.")
    args = parser.parse_args(argv)
    if args.enhanced_reranker and (args.enhanced_only or args.compare_enhanced_rerankers):
        parser.error("Select the reranker through the Enhanced-only or paired comparison mode.")
    if args.recover_from and (args.compare_routers != "v10-all" or args.question_id):
        parser.error("Recovery requires v10-all and the original full question manifest.")
    if not args.call_api:
        parser.error("Pass --call-api to allow hosted requests and trace writes.")
    if not os.environ.get("OPENAI_API_KEY", "").strip():
        parser.error("Set OPENAI_API_KEY or load .env with uv --env-file.")
    try:
        previous = (json.loads(args.recover_from.read_text(encoding="utf-8")) if args.recover_from else None)
        cases = read_question_cases(args.questions, args.question_id)
        recorded_routes = None
        if args.compare_enhanced_rerankers:
            recorded_routes = recorded_enhanced_routes(args.compare_enhanced_rerankers, args.questions, cases)
            cases = {qid: cases[qid] for qid in recorded_routes}
        questions = {qid: case["question"] for qid, case in cases.items()}
        labels = {qid: {"group": case["group"], "expected_abstention": case["expected_abstention"]}
                  for qid, case in cases.items() if "expected_abstention" in case}
        for qid, label in labels.items():
            if "split" in cases[qid]:
                label["split"] = cases[qid]["split"]
            if args.compare_routers and "target_workflow" in cases[qid]:
                label["target_workflow"] = cases[qid]["target_workflow"]
        if labels and (labels.keys() != questions.keys()
                       or any(type(label["expected_abstention"]) is not bool for label in labels.values())):
            raise ValueError("A labeled batch requires a Boolean expected_abstention for every question.")
        settings = load_settings(ROOT / "configs/pilot.toml")
        if settings.embedding is None or settings.generator is None or settings.generator.model_id != "gpt-6-luna":
            raise ValueError("Evaluation requires the pilot embedding settings and the priced gpt-6-luna model.")
        generator = settings.generator
        if args.reasoning_effort is not None:
            generator = replace(generator, reasoning_effort=args.reasoning_effort)
        if previous is not None and previous.get("generator", asdict(settings.generator)) != asdict(generator):
            raise ValueError("Recovery requires the same generator settings as the saved run.")
    except (OSError, KeyError, ValueError) as exc:
        parser.error(str(exc))

    from openai import OpenAI
    import psycopg

    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                      TOKENIZERS_PARALLELISM="false")
    small_path = ROOT / "configs/reranker_qwen06b.toml"
    large_path = ROOT / "configs/reranker.toml"
    reranker_path = small_path if args.enhanced_only == "0.6b" else large_path
    enhanced_path = (large_path if recorded_routes is not None or
                     (args.enhanced_only or args.enhanced_reranker) == "4b" else small_path)
    database = load_database_settings().connect_kwargs()
    with (psycopg.connect(**database, options="-c statement_timeout=5000 -c default_transaction_read_only=on",
                          autocommit=True) as reader,
          psycopg.connect(**database, options="-c statement_timeout=5000", autocommit=True) as writer,
          OpenAI(base_url="https://api.openai.com/v1", timeout=30, max_retries=0) as client):
        reader.read_only = True
        validate_index_scope(reader, DOCUMENT_INDEX_ID, json.loads(DOCUMENT_DATASET.read_text(encoding="utf-8")))
        validate_tool_index(get_tool_embedding_index(reader, TOOL_INDEX_ID), settings.embedding)
        started = perf_counter()
        embedder = NomicEmbedder.from_local(settings.embedding)
        primary_score, reranker = load_scoring_profile(reranker_path)
        enhanced_score, enhanced_reranker = primary_score, reranker
        if enhanced_path != reranker_path:
            enhanced_score, enhanced_reranker = load_scoring_profile(enhanced_path)
        status_mode = args.compare_routers in ("v10-all", "v11-all", "v11-agentic")
        workflows = build_workflows(reader, writer, embedder, client, generator,
                                    primary_score, reranker, enhanced_score=enhanced_score,
                                    enhanced_reranker=enhanced_reranker,
                                    status_mode=status_mode)
        router_prompts = {router.PROMPT_VERSION, router.DEFAULT_EVIDENCE_PROMPT_VERSION}
        if recorded_routes is not None:
            small_score, small = load_scoring_profile(small_path)
            routed = partial(workflows["routed"], prompt_version="router_v6", fixed_workflow="enhanced")
            small_options = {
                **routed.keywords["enhanced_options"],
                "score_passage": small_score,
                "reranker_settings": small,
            }
            workflows = {
                ENHANCED_RERANKER_PAIR[0]: routed,
                ENHANCED_RERANKER_PAIR[1]: partial(routed, enhanced_options=small_options),
            }
            router_prompts = {"router_v6", router.DEFAULT_EVIDENCE_PROMPT_VERSION}
        if args.enhanced_only:
            workflows = {"enhanced": workflows["enhanced"]}
            router_prompts = set()
        if args.router_only:
            workflows = {"routed": workflows["routed"]}
        if args.compare_routers:
            base_workflows = workflows
            routed = base_workflows["routed"]
            workflows, router_prompts = {}, set()
            for name in ROUTER_COMPARISONS[args.compare_routers]:
                if name in ("simple", "enhanced", "agentic"):
                    workflows[name] = base_workflows[name]
                    continue
                evidence_variant = EVIDENCE_VARIANTS.get(name)
                prompt_version = name
                options = {"evidence_fallback": False}
                if evidence_variant:
                    prompt_version, evidence_version, fallback_workflow = evidence_variant
                    options = {"evidence_fallback": True, "evidence_prompt_version": evidence_version,
                               "simple_document_fallback": fallback_workflow}
                    router_prompts.add(evidence_version)
                    if evidence_version == answer_evidence_v3.VERSION:
                        router_prompts.update({answer_evidence_v3.REVIEW_VERSION, agentic.REVIEWED_CONTROLLER_VERSION})
                    if evidence_version in answer_status.VERSIONS:
                        router_prompts.update({answer_status.REVIEW_VERSION, agentic.REVIEWED_CONTROLLER_VERSION})
                    if prompt_version in router.COVERAGE_PROMPTS:
                        router_score, router_reranker = enhanced_score, enhanced_reranker
                        if enhanced_path != small_path:
                            router_score, router_reranker = load_scoring_profile(small_path)
                        options["router_rerank_options"] = {
                            "score_passage": router_score, "reranker_settings": router_reranker,
                        }
                    if prompt_version == router.JOINT_PROMPT_VERSION:
                        router_prompts.add(router.COVERAGE_PROMPT_VERSION)
                workflows[name] = partial(routed, prompt_version=prompt_version, **options)
                router_prompts.add(prompt_version)
        if status_mode:
            router_prompts.add(answer_status.VERSION)
        metadata = {
            "generator": asdict(generator),
            "prices": PRICES, "pricing_sources": PRICING_SOURCES, "prices_checked_on": "2026-12-11",
            "api_request_policy": {"timeout_seconds": 30, "sdk_retries": 0,
                                   "max_attempts_on_connection_error": MAX_MODEL_REQUEST_ATTEMPTS},
            "model_setup_seconds": perf_counter() - started, "timing": "Models loaded once before all timed attempts.",
            "questions_path": str(args.questions), "questions_sha256": file_sha256(args.questions),
            "document_dataset_sha256": file_sha256(DOCUMENT_DATASET),
            "reranker": {key: reranker[key] for key in ("model_id", "revision", "device", "dtype", "max_tokens",
                                                        "instruction")},
            "reranker_config": str(reranker_path.relative_to(ROOT)),
            "reranker_config_sha256": file_sha256(reranker_path),
            "enhanced_reranker": {key: enhanced_reranker[key] for key in (
                "model_id", "revision", "device", "dtype", "max_tokens", "instruction",
            )},
            "enhanced_reranker_config": str(enhanced_path.relative_to(ROOT)),
            "enhanced_reranker_config_sha256": file_sha256(enhanced_path),
            "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "git_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)),
            "libraries": {name: version(name) for name in (
                "sentence-transformers", "transformers", "torch", "tokenizers", "psycopg", "openai",
            )},
            "prompt_sha256": {name: file_sha256(ROOT / f"src/rag_workflow_lab/prompts/{name}.md") for name in (
                *sorted(router_prompts), enhanced.SELECTOR_PROMPT_VERSION, enhanced.STATISTICS_ANSWER_PROMPT_VERSION,
                agentic.CONTROLLER_PROMPT_VERSION, agentic.ANSWER_PROMPT_VERSION,
            )},
        }
        if args.compare_routers in ("v11-coverage", "v11-joint", "v11-all", "v11-agentic"):
            metadata["router_reranker_config"] = str(small_path.relative_to(ROOT))
            metadata["router_reranker_config_sha256"] = file_sha256(small_path)
            metadata["router_reranker"] = {key: router_reranker[key] for key in metadata["reranker"]}
        if recorded_routes is not None:
            metadata["fixed_routes"] = recorded_routes
            metadata["fixed_routes_source"] = str(args.compare_enhanced_rerankers)
            metadata["fixed_routes_source_sha256"] = file_sha256(args.compare_enhanced_rerankers)
            metadata["small_reranker_config"] = str(small_path.relative_to(ROOT))
            metadata["small_reranker_config_sha256"] = file_sha256(small_path)
            metadata["small_reranker"] = {key: small[key] for key in metadata["reranker"]}
        if previous is not None:
            for key in ("prices", "api_request_policy", "questions_sha256", "document_dataset_sha256",
                        "reranker_config_sha256", "enhanced_reranker_config_sha256", "libraries", "prompt_sha256"):
                if previous[key] != metadata[key]:
                    parser.error(f"Recovery settings differ from the saved run: {key}.")
            metadata["recovery_source"] = {"path": str(args.recover_from), "sha256": file_sha256(args.recover_from)}
        run_id = datetime.now(timezone.utc).strftime("evaluation-%Y%m%dT%H%M%S%fZ")
        output = run_batch(writer, questions, workflows, ROOT / "outputs/evaluation" / run_id, metadata,
                           case_labels=labels, previous=previous)
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
