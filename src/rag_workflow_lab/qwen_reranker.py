"""Load and score with the pinned local Qwen reranker."""

import math
from pathlib import Path


def load_reranker(settings: dict, model_dir: Path):
    """Load the configured local snapshot without downloads or remote code."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if settings["device"] == "mps" and not torch.backends.mps.is_available():
        raise ValueError("MPS is unavailable for the configured reranker.")
    tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(
        model_dir, local_files_only=True, trust_remote_code=False, use_safetensors=True,
        dtype=getattr(torch, settings["dtype"]),
    ).to(settings["device"]).eval()
    if settings["device"] == "mps":
        torch.mps.synchronize()
    return model, tokenizer


def pair_tokens(tokenizer, question: str, document: str, instruction: str) -> list[int]:
    """Use the pinned model's own reranker template without truncation."""
    return tokenizer.apply_chat_template([
        {"role": "system", "content": instruction},
        {"role": "query", "content": question},
        {"role": "document", "content": document},
    ], tokenize=True, add_generation_prompt=False, truncation=False, return_dict=False)


def yes_probability(yes: float, no: float) -> float:
    if not all(math.isfinite(value) for value in (yes, no)):
        raise ValueError("Reranker returned non-finite logits.")
    maximum = max(yes, no)
    yes, no = math.exp(yes - maximum), math.exp(no - maximum)
    return yes / (yes + no)


def score(model, tokenizer, question: str, document: str, settings: dict) -> float:
    import torch

    ids = pair_tokens(tokenizer, question, document, settings["instruction"])
    if len(ids) > settings["max_tokens"]:
        raise ValueError("Reranker input exceeds max_tokens; it was not truncated.")
    tokens = torch.tensor([ids], device=settings["device"])
    with torch.inference_mode():
        logits = model(input_ids=tokens, attention_mask=torch.ones_like(tokens),
                       use_cache=False, logits_to_keep=1).logits[0, -1]
    yes, no = logits[[tokenizer.convert_tokens_to_ids("yes"), tokenizer.convert_tokens_to_ids("no")]].float().tolist()
    return yes_probability(yes, no)
