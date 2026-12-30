"use strict";

const $ = (id) => document.getElementById(id);
const state = { questions: [], selected: null, mode: "recorded", trace: null, step: 0, evidence: "cited", busy: false, request: 0 };
const titles = {
  dense_retrieval: "Dense retrieval", router_dense_retrieval: "Router retrieval",
  hybrid_retrieval: "Hybrid retrieval and RRF", router_hybrid_retrieval: "Router retrieval and RRF",
  rerank: "Rerank chunks", router_rerank: "Rerank Router chunks", router_decision: "Router decision",
  tool_discovery: "Retrieve tool candidates", tool_selection: "Select tools",
  document_gate: "Check document threshold", source_context: "Attach source context",
  answer: "Generate answer", agentic_answer: "Agentic final answer",
  answer_citations: "Check citations", answer_status_validation: "Check answer status",
  tool_arguments: "Validate tool arguments", agentic_tool_arguments: "Rejected tool calls",
};
const workflowName = (key) => ({ router: "Router", simple: "Simple", enhanced: "Enhanced", agentic: "Agentic" })[key] || key;
const getWorkflow = () => document.querySelector('input[name="workflow"]:checked').value;

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}

async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}

function message(text, error = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", error);
}

function selectQuestion(item) {
  state.selected = item;
  $("question-id").value = item.id;
  $("question").value = item.text;
  document.querySelectorAll("#examples button").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.textContent === item.id));
  });
  if (state.mode === "recorded") replay();
  else {
    render(null);
    message("Question loaded. Select Run live to start.");
  }
}

function recordedQuestion() {
  const text = $("question").value.trim();
  return state.selected?.text === text ? state.selected : state.questions.find((item) => item.text === text);
}

function setMode(mode) {
  state.mode = mode;
  state.request += 1;
  document.querySelectorAll("[data-mode]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.mode === mode));
  });
  $("run").textContent = mode === "recorded" ? "Replay question" : "Run live";
  if (mode === "recorded" && recordedQuestion()) replay();
  else {
    render(null);
    message(mode === "live" ? "Live requests use API credit." : "Choose a benchmark question to replay.");
  }
}

async function replay() {
  const item = recordedQuestion();
  const request = ++state.request;
  if (!item) {
    render(null);
    return message("Select a benchmark question for replay, or use Live for a new question.", true);
  }
  const workflow = getWorkflow();
  message("Loading recorded run…");
  try {
    const trace = await api("/api/recorded?" + new URLSearchParams({ question_id: item.id, workflow }));
    if (request !== state.request) return;
    const toolStep = trace.steps.findIndex((step) => step.kind === "tool" && step.name !== "search_documents");
    state.step = Math.max(toolStep, 0);
    render(trace);
    message(item.id + " · Question " + item.number + " · " + workflowName(workflow) + " · Saved trace");
  } catch (error) {
    if (request === state.request) {
      render(null);
      message(error.message, true);
    }
  }
}

async function runLive() {
  const question = $("question").value.trim();
  if (!question || state.busy) return message("Enter a question to run.", true);
  state.busy = true;
  state.step = 0;
  render(null);
  const selectors = "textarea, #question-picker input, #question-picker button, #examples button, .workflows input, [data-mode], #run";
  const controls = [...document.querySelectorAll(selectors)].filter((element) => !element.disabled);
  controls.forEach((element) => { element.disabled = true; });
  message("Starting workflow. Local models may take time to load…");
  try {
    const started = await api("/api/live", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, workflow: getWorkflow(), question_id: recordedQuestion()?.id }),
    });
    let running = true;
    let lastTrace = "";
    while (running) {
      const job = await api("/api/live?" + new URLSearchParams({ id: started.id }));
      if (job.trace) {
        const trace = JSON.stringify(job.trace);
        if (trace !== lastTrace) render(job.trace);
        lastTrace = trace;
      }
      running = job.running;
      if (job.error || (!running && job.trace?.error)) {
        message(job.error || job.trace.error.message || "The workflow failed.", true);
        break;
      }
      if (!running) message("Live run complete.");
      else await new Promise((resolve) => setTimeout(resolve, 700));
    }
  } catch (error) {
    message(error.message, true);
  } finally {
    state.busy = false;
    controls.forEach((element) => { element.disabled = false; });
  }
}

function stageTitle(step) {
  if (step.name.startsWith("agentic_turn_")) return "Agentic turn " + step.name.split("_").at(-1);
  return titles[step.name] || step.name;
}

function stageSummary(step) {
  if (step.name.startsWith("agentic_turn_")) {
    const calls = step.output.tool_calls || [];
    if (calls.length) return "Requested " + calls.map((call) => call.name).join(", ");
    if (step.output.answer) return "Returned an answer";
  }
  if (step.status === "running") return "Running";
  if (step.error) return step.error.message;
  return "";
}

function render(trace) {
  state.trace = trace;
  const metrics = trace?.metrics || {};
  $("duration").textContent = metrics.seconds == null ? "—" : metrics.seconds.toFixed(2) + " s";
  $("model-calls").textContent = metrics.model_calls ?? "—";
  $("tool-calls").textContent = metrics.tool_calls ?? "—";
  $("tokens").textContent = metrics.tokens?.toLocaleString("en-US") ?? "—";
  $("cost").textContent = metrics.cost == null ? "—" : "$" + Number(metrics.cost).toFixed(6);

  const route = trace?.route || {};
  $("route").hidden = !route.selected_workflow;
  $("route").textContent = route.selected_workflow ? "Router selected " + workflowName(route.selected_workflow) : "";
  if (route.final_workflow && route.final_workflow !== route.selected_workflow) {
    $("route").append(" · Fallback to " + workflowName(route.final_workflow));
  }
  const steps = trace?.steps || [];
  state.step = Math.max(0, Math.min(state.step, steps.length - 1));
  $("steps").replaceChildren();
  steps.forEach((step, index) => {
    const button = node("button", undefined, step.parent_id ? "nested" : "");
    if (index === state.step) button.setAttribute("aria-current", "step");
    const elapsed = step.seconds == null ? "—" : Math.max(0, step.seconds).toFixed(2) + " s";
    button.append(node("span", String(index + 1), "step-index"),
                  node("strong", stageTitle(step)), node("span", elapsed, "time"));
    const summary = stageSummary(step);
    if (summary) button.append(node("span", summary, "step-sub" + (step.error ? " failure" : "")));
    button.onclick = () => focusStep(index);
    const row = node("li");
    row.append(button);
    $("steps").append(row);
  });
  $("previous").disabled = state.step <= 0;
  $("next").disabled = state.step >= steps.length - 1;
  renderStep(steps[state.step]);
  renderEvidence();
  renderAnswer(trace);
}

function focusStep(index) {
  state.step = index;
  render(state.trace);
  $("steps").children[index]?.scrollIntoView({ block: "nearest" });
}

function details(label, value, open) {
  const block = node("details", undefined, "detail-section");
  block.open = open;
  block.append(node("summary", label), node("pre", JSON.stringify(value, null, 2)));
  return block;
}

function fields(label, values) {
  const section = node("section", undefined, "detail-section");
  section.append(node("h3", label));
  const list = node("dl", undefined, "fields");
  for (const [key, value] of Object.entries(values)) {
    const name = key.replaceAll("_", " ").replace(/^./, (letter) => letter.toUpperCase());
    list.append(node("dt", name), node("dd", typeof value === "object" ? JSON.stringify(value) : value));
  }
  section.append(list);
  return section;
}

function renderStep(step) {
  const target = $("step-details");
  target.replaceChildren();
  if (!step) {
    target.append(node("p", "Choose a run to inspect its steps.", "muted"));
    return;
  }
  const body = node("div", undefined, "step-body");
  const title = node("div", undefined, "detail-title");
  title.append(node("h3", stageTitle(step)), node("small", step.status));
  body.append(title);
  if (step.error) body.append(node("p", step.error.message || step.error.type, "failure"));
  if (step.kind === "tool" && step.input.arguments) {
    body.append(fields("Input", step.input.arguments));
    const priority = ["replay_lag_seconds", "observation_id", "table_name", "total_bytes", "estimated_rows",
      "query_id", "backup_id", "status"];
    const facts = Object.fromEntries(priority.filter((key) => step.output[key] != null)
      .map((key) => [key, step.output[key]]));
    if (step.output.chunks) facts.returned_chunks = step.output.chunks.length;
    if (Object.keys(facts).length) body.append(fields("Output", facts));
    body.append(details("Recorded tool inputs and outputs", { input: step.input, output: step.output }, false));
    target.append(body);
    return;
  }
  if (step.name === "router_decision" && step.output.requirements?.length) {
    const requirements = node("ul", undefined, "requirements");
    for (const item of step.output.requirements) {
      const row = node("li");
      row.append(node("strong", item.supported ? "Supported" : "Missing evidence",
                      item.supported ? "supported" : "failure"));
      row.append(node("span", item.fact));
      if (item.source_labels?.length) row.append(node("small", item.source_labels.join(", ")));
      requirements.append(row);
    }
    body.append(requirements);
  }
  body.append(details("Input", step.input, step.kind === "tool"));
  const ranking = step.output.ranking;
  if (ranking?.length) {
    const table = node("table", undefined, "rankings");
    const header = node("tr");
    ["Chunk", "RRF rank", "Rerank score"].forEach((label) => header.append(node("th", label)));
    table.append(header);
    const selected = new Set(step.output.selected_chunk_ids || []);
    ranking.forEach((item) => {
      const chunk = state.trace.chunks.find((candidate) => candidate.chunk_id === item.chunk_id);
      const row = node("tr");
      const title = chunk?.title || item.chunk_id;
      [selected.has(item.chunk_id) ? title + " (selected)" : title,
        item.rrf_rank ?? "—", item.reranker_score?.toFixed(4) ?? "—"]
        .forEach((value) => row.append(node("td", String(value))));
      table.append(row);
    });
    body.append(table);
  }
  const retrieved = step.kind === "retrieval" ? step.output.chunks : null;
  if (retrieved?.length) {
    const table = node("table", undefined, "rankings");
    const header = node("tr");
    const hybrid = retrieved.some((chunk) => chunk.rrf_score != null);
    const columns = hybrid ? ["Chunk", "Dense rank", "Text rank", "RRF"] : ["Chunk", "Cosine distance"];
    columns.forEach((label) => header.append(node("th", label)));
    table.append(header);
    for (const chunk of retrieved) {
      const row = node("tr");
      const scores = hybrid ? [chunk.dense_rank, chunk.full_text_rank, chunk.rrf_score?.toFixed(4)] :
        [chunk.distance?.toFixed(4)];
      for (const value of [chunk.title || chunk.chunk_id, ...scores]) row.append(node("td", value ?? "—"));
      table.append(row);
    }
    body.append(table);
  }
  body.append(details("Output", step.output, !ranking?.length && !retrieved?.length));
  target.append(body);
}

function renderEvidence(focusLabel) {
  document.querySelectorAll("[data-evidence]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.evidence === state.evidence));
  });
  const container = $("evidence");
  container.replaceChildren();
  const sources = state.trace?.[state.evidence] || [];
  if (!sources.length) {
    container.append(node("p", state.evidence === "cited" ? "No cited sources in this result." : "No document chunks recorded.", "muted"));
    return;
  }
  for (const source of sources) {
    const entry = node("details");
    const label = source.label ? "[" + source.label + "] " : "";
    const title = source.title || source.tool_name || source.source_id || "Source";
    entry.append(node("summary", label + title));
    if (source.chunk_id) entry.append(node("small", source.chunk_id));
    if (source.result) entry.append(node("pre", JSON.stringify(source.result, null, 2)));
    else if (source.text) entry.append(node("p", source.text));
    container.append(entry);
    if (focusLabel && source.label === focusLabel) {
      entry.open = true;
      entry.scrollIntoView({ block: "nearest" });
      entry.querySelector("summary").focus({ preventScroll: true });
    }
  }
}

function renderAnswer(trace) {
  const target = $("answer");
  target.replaceChildren();
  $("answer-status").textContent = trace?.outcome || trace?.status || "";
  if (!trace?.answer) {
    target.textContent = trace?.status === "error" ? "The run failed before producing an answer." :
      state.busy ? "Waiting for an answer…" : "Select a question to open its answer.";
    return;
  }
  const text = trace.answer.replaceAll("**", "").replaceAll("`", "");
  let start = 0;
  const citations = /\[([Ss]\d+(?:\s*[,;]\s*[Ss]\d+)*)\]|\(([Ss]\d+(?:\s*[,;]\s*[Ss]\d+)*)\)/g;
  for (const match of text.matchAll(citations)) {
    target.append(text.slice(start, match.index));
    for (const label of (match[1] || match[2]).toUpperCase().split(/\s*[,;]\s*/)) {
      const button = node("button", "[" + label + "]", "citation");
      button.disabled = !trace.cited.some((source) => source.label === label);
      button.onclick = () => {
        state.evidence = "cited";
        renderEvidence(label);
      };
      target.append(button);
    }
    start = match.index + match[0].length;
  }
  target.append(text.slice(start));
}

async function initialize() {
  try {
    const config = await api("/api/questions");
    state.questions = config.questions;
    const live = document.querySelector('[data-mode="live"]');
    live.disabled = !config.live;
    if (!config.live) live.title = "Start the demo with --live to enable this mode.";
    state.questions.forEach((item) => {
      const option = node("option", item.text);
      option.value = item.id;
      $("questions").append(option);
    });
    for (const id of ["P07", "N035", "N015"]) {
      const button = node("button", id);
      button.type = "button";
      button.onclick = () => selectQuestion(state.questions.find((item) => item.id === id));
      $("examples").append(button);
    }
    selectQuestion(state.questions.find((item) => item.id === "N035"));
  } catch (error) {
    message(error.message, true);
  }
}

$("question-picker").onsubmit = (event) => {
  event.preventDefault();
  const value = $("question-id").value.trim().toUpperCase();
  const item = state.questions.find((entry) => entry.id === value || (/^\d+$/.test(value) && entry.number === Number(value)));
  if (item) selectQuestion(item);
  else message("Enter a benchmark ID or a number from 1 to " + state.questions.length + ".", true);
};
$("random").onclick = () => {
  if (state.questions.length) selectQuestion(state.questions[Math.floor(Math.random() * state.questions.length)]);
};
document.querySelectorAll('input[name="workflow"]').forEach((input) => {
  input.onchange = () => {
    if (state.mode === "recorded") replay();
    else {
      render(null);
      message("Workflow selected. Select Run live to start.");
    }
  };
});
document.querySelectorAll("[data-mode]").forEach((button) => {
  button.onclick = () => setMode(button.dataset.mode);
});
document.querySelectorAll("[data-evidence]").forEach((button) => {
  button.onclick = () => { state.evidence = button.dataset.evidence; renderEvidence(); };
});
$("question").oninput = () => {
  state.request += 1;
  document.querySelectorAll("#examples button").forEach((button) => button.setAttribute("aria-pressed", "false"));
  render(null);
  message("Press " + (state.mode === "recorded" ? "Replay question" : "Run live") + " to continue.");
};
$("run").onclick = () => { if (state.mode === "recorded") replay(); else runLive(); };
$("previous").onclick = () => focusStep(state.step - 1);
$("next").onclick = () => focusStep(state.step + 1);
initialize();
