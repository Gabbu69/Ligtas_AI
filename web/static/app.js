"use strict";

const form = document.querySelector("#query-form");
const question = document.querySelector("#question");
const language = document.querySelector("#language");
const count = document.querySelector("#character-count");
const answerRegion = document.querySelector("#answer-region");
const answerStatus = document.querySelector("#answer-status");
const answerMetrics = document.querySelector("#answer-metrics");
const answerText = document.querySelector("#answer-text");
const answerContext = document.querySelector("#answer-context");
const citationButtons = document.querySelector("#citation-buttons");
const citationDialog = document.querySelector("#citation-dialog");
const citationContent = document.querySelector("#dialog-content");
const sourcesDialog = document.querySelector("#sources-dialog");
const sourceList = document.querySelector("#source-list");
const sourceSummary = document.querySelector("#source-summary");
const agencyFilter = document.querySelector("#source-agency-filter");
const hazardFilter = document.querySelector("#source-hazard-filter");
const copyAnswerButton = document.querySelector("#copy-answer");
const clearAnswerButton = document.querySelector("#clear-answer");
const answerActionStatus = document.querySelector("#answer-action-status");
const readinessItems = [...document.querySelectorAll("[data-readiness-item]")];
const readinessProgress = document.querySelector("#readiness-progress");
const readinessPercent = document.querySelector("#readiness-percent");
const readinessCount = document.querySelector("#readiness-count");
const readinessStatus = document.querySelector("#readiness-status");
const resetReadinessButton = document.querySelector("#reset-readiness");
const printPlanButton = document.querySelector("#print-plan");

let sources = [];
let lastCitationTrigger = null;
let lastSourcesTrigger = null;
const readinessStorageKey = "ligtas-readiness-v1";

const statusLabels = {
  answered: "Grounded answer",
  abstained: "Insufficient evidence",
  safety_redirect: "Use a current official service",
  service_error: "Local service unavailable",
};

const metricLabels = {
  ndcg_at_5: "nDCG@5",
  unsupported_answer_rate: "Unsupported answers",
  answerable_coverage: "Answerable coverage",
  citation_precision: "Citation precision",
};

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function humanize(value) {
  return String(value || "not recorded").replaceAll("_", " ");
}

function usefulLocation(value) {
  const normalized = String(value || "").trim().toLowerCase();
  return normalized && !["n/a", "na", "none", "not listed", "unknown"].includes(normalized);
}

function citationLocation(citation) {
  if (usefulLocation(citation.page)) return `p. ${citation.page}`;
  if (usefulLocation(citation.section)) return citation.section;
  return "Location unavailable";
}

function setLoading(loading) {
  const button = form.querySelector("button[type='submit']");
  form.setAttribute("aria-busy", String(loading));
  button.disabled = loading;
  button.querySelector("span").textContent = loading ? "Searching local evidence..." : "Find grounded guidance";
}

function renderCitation(citation, ordinal, trigger) {
  lastCitationTrigger = trigger;
  citationContent.replaceChildren();
  const card = element("article", "citation-detail");
  card.append(element("p", "eyebrow", `Citation ${ordinal + 1}`));
  card.append(element("h3", "", `${citation.agency} - ${citation.title}`));
  card.append(element("blockquote", "", citation.excerpt));
  const details = element("dl");
  [
    ["Evidence ID", citation.evidence_id || "Not available"],
    ["Page", usefulLocation(citation.page) ? citation.page : "Not available in this corpus"],
    ["Section", usefulLocation(citation.section) ? citation.section : "Not available in this corpus"],
    ["Published", citation.published_date || "Not recorded"],
    ["Accessed", citation.accessed_date || "Not recorded"],
    ["Checksum", citation.checksum || "Not recorded"],
    ["Checksum status", humanize(citation.checksum_status || "unverified")],
    ["Hazards", (citation.hazard_tags || []).join(", ") || "General"],
    ["Evidence type", humanize(citation.evidence_type || "source_extract")],
  ].forEach(([label, value]) => {
    details.append(element("dt", "", label), element("dd", "", value));
  });
  card.append(details);
  if (citation.url) {
    const link = element("a", "", "Open official source");
    link.href = citation.url;
    link.target = "_blank";
    link.rel = "noreferrer";
    card.append(link);
  }
  citationContent.append(card);
  citationDialog.showModal();
}

function resultMetadata(result) {
  const latency = Number.isFinite(result.latency_ms) ? `${result.latency_ms.toFixed(1)} ms` : "";
  if (result.status === "service_error") return "Request not completed";
  if (result.status === "safety_redirect") return ["fixed safety routing", latency].filter(Boolean).join(" | ");
  const context = result.system_context;
  const gate = context?.gate_calibrated
    ? `${Math.round((result.evidence_support || 0) * 100)}% calibrated gate score`
    : "preliminary gate";
  return [result.retrieval_mode, gate, latency].filter(Boolean).join(" | ");
}

function resultContextText(result) {
  const context = result.system_context;
  if (!context) return "";
  const evidence = context.evidence_status === "research_fixture" ? "Demo evidence" : "Source extracts";
  return `${evidence} | Corpus ${context.corpus_version} (${context.corpus_date}) | ${humanize(context.dense_backend)} | Gate ${humanize(context.gate_status)}`;
}

function renderResult(result) {
  answerRegion.hidden = false;
  answerRegion.dataset.status = result.status;
  answerStatus.textContent = statusLabels[result.status] || humanize(result.status);
  answerMetrics.textContent = resultMetadata(result);
  answerText.textContent = result.answer;
  answerContext.textContent = resultContextText(result);
  citationButtons.replaceChildren();
  (result.citations || []).forEach((citation, index) => {
    const button = element("button", "", `[${index + 1}] ${citation.agency} - ${citationLocation(citation)}`);
    button.type = "button";
    button.addEventListener("click", () => renderCitation(citation, index, button));
    citationButtons.append(button);
  });
  answerRegion.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function copyRenderedAnswer() {
  const sourceLines = [...citationButtons.querySelectorAll("button")]
    .map((button) => button.textContent.trim());
  const content = [
    answerText.textContent.trim(),
    sourceLines.length ? `Sources:\n${sourceLines.join("\n")}` : "",
    answerContext.textContent.trim(),
  ].filter(Boolean).join("\n\n");

  try {
    await navigator.clipboard.writeText(content);
    answerActionStatus.textContent = "Guidance copied.";
  } catch (error) {
    answerActionStatus.textContent = "Copy was blocked by the browser.";
  }
}

copyAnswerButton.addEventListener("click", copyRenderedAnswer);
clearAnswerButton.addEventListener("click", () => {
  answerRegion.hidden = true;
  question.value = "";
  question.dispatchEvent(new Event("input"));
  answerActionStatus.textContent = "";
  question.focus();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const value = question.value.trim();
  if (value.length < 2) {
    question.focus();
    return;
  }
  setLoading(true);
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: value, language: language.value }),
      signal: controller.signal,
    });
    if (!response.ok) throw new Error(`Request failed (${response.status})`);
    renderResult(await response.json());
  } catch (error) {
    renderResult({
      status: "service_error",
      answer: "The local service could not complete this request. Run verify.cmd, restart LIGTAS-AI, and try again.",
      citations: [],
      retrieval_mode: "local",
      latency_ms: 0,
    });
  } finally {
    window.clearTimeout(timeout);
    setLoading(false);
  }
});

question.addEventListener("input", () => {
  count.textContent = `${question.value.length} / 500`;
});

function checkedReadinessValues() {
  return readinessItems.filter((item) => item.checked).map((item) => item.value);
}

function updateReadiness({ announce = false } = {}) {
  const checked = checkedReadinessValues();
  const total = readinessItems.length;
  const percentage = total ? Math.round((checked.length / total) * 100) : 0;
  readinessProgress.value = percentage;
  readinessProgress.textContent = `${percentage}%`;
  readinessPercent.textContent = `${percentage}%`;
  readinessCount.textContent = `${checked.length} of ${total}`;
  resetReadinessButton.disabled = checked.length === 0;
  if (announce) readinessStatus.textContent = `Progress updated to ${percentage}%.`;

  try {
    window.localStorage.setItem(readinessStorageKey, JSON.stringify(checked));
  } catch (error) {
    readinessStatus.textContent = "Progress is available for this visit only.";
  }
}

function restoreReadiness() {
  try {
    const stored = JSON.parse(window.localStorage.getItem(readinessStorageKey) || "[]");
    const selected = new Set(Array.isArray(stored) ? stored : []);
    readinessItems.forEach((item) => { item.checked = selected.has(item.value); });
  } catch (error) {
    readinessItems.forEach((item) => { item.checked = false; });
  }
  updateReadiness();
}

readinessItems.forEach((item) => item.addEventListener("change", () => updateReadiness({ announce: true })));
resetReadinessButton.addEventListener("click", () => {
  readinessItems.forEach((item) => { item.checked = false; });
  updateReadiness();
  readinessStatus.textContent = "Checklist progress cleared.";
});
printPlanButton.addEventListener("click", () => window.print());

document.querySelectorAll(".hazard-card").forEach((card) => {
  card.addEventListener("click", () => {
    const selected = language.value;
    const key = selected === "fil" ? "questionFil" : selected === "taglish" ? "questionTaglish" : "question";
    question.value = card.dataset[key] || card.dataset.question || "";
    question.dispatchEvent(new Event("input"));
    document.querySelector("#ask").scrollIntoView({ behavior: "smooth" });
    window.setTimeout(() => question.focus(), 350);
  });
});

document.querySelector("#close-dialog").addEventListener("click", () => citationDialog.close());
citationDialog.addEventListener("click", (event) => {
  if (event.target === citationDialog) citationDialog.close();
});
citationDialog.addEventListener("close", () => lastCitationTrigger?.focus());

function renderSource(source) {
  const card = element("article", "source-detail");
  card.append(element("p", "eyebrow", source.agency));
  card.append(element("h3", "", source.title));
  card.append(element("p", "", `Hazards: ${(source.hazard_tags || []).join(", ") || "General"}`));
  card.append(element("p", "", `Accessed: ${source.accessed_date || "Not recorded"} | Checksum: ${humanize(source.checksum_status || "unverified")}`));
  if (source.url) {
    const link = element("a", "", "Open source");
    link.href = source.url;
    link.target = "_blank";
    link.rel = "noreferrer";
    card.append(link);
  }
  sourceList.append(card);
}

function populateFilter(select, values, allLabel, format = (value) => value) {
  select.replaceChildren(element("option", "", allLabel));
  select.options[0].value = "";
  [...new Set(values.filter(Boolean))].sort().forEach((value) => {
    const option = element("option", "", format(value));
    option.value = value;
    select.append(option);
  });
}

function renderFilteredSources() {
  const agency = agencyFilter.value;
  const hazard = hazardFilter.value;
  const filtered = sources.filter((source) => {
    const agencyMatches = !agency || source.agency === agency;
    const hazardMatches = !hazard || (source.hazard_tags || []).includes(hazard);
    return agencyMatches && hazardMatches;
  });
  sourceList.replaceChildren();
  filtered.forEach(renderSource);
  sourceSummary.textContent = `${filtered.length} of ${sources.length} sources shown.`;
}

document.querySelector("#view-sources").addEventListener("click", async (event) => {
  lastSourcesTrigger = event.currentTarget;
  sourceList.replaceChildren();
  sourceSummary.textContent = "Loading local source metadata...";
  sourcesDialog.showModal();
  try {
    const response = await fetch("/api/sources");
    if (!response.ok) throw new Error("Source register unavailable");
    const result = await response.json();
    sources = result.sources || [];
    populateFilter(agencyFilter, sources.map((source) => source.agency), "All agencies");
    populateFilter(
      hazardFilter,
      sources.flatMap((source) => source.hazard_tags || []),
      "All hazards",
      humanize,
    );
    renderFilteredSources();
  } catch (error) {
    sourceSummary.textContent = "The source register could not be loaded. Run verify.cmd and restart the app.";
  }
});

agencyFilter.addEventListener("change", renderFilteredSources);
hazardFilter.addEventListener("change", renderFilteredSources);
document.querySelector("#close-sources-dialog").addEventListener("click", () => sourcesDialog.close());
sourcesDialog.addEventListener("click", (event) => {
  if (event.target === sourcesDialog) sourcesDialog.close();
});
sourcesDialog.addEventListener("close", () => lastSourcesTrigger?.focus());

function formatInterval(interval) {
  if (!interval || !Number.isFinite(interval.point)) return "Pending";
  const point = `${(interval.point * 100).toFixed(1)}%`;
  if (!Number.isFinite(interval.low) || !Number.isFinite(interval.high)) return point;
  return `${point} (${(interval.low * 100).toFixed(1)}-${(interval.high * 100).toFixed(1)})`;
}

function renderResearchSystem(system) {
  const card = element("article", "result-system");
  const header = element("div", "result-system-heading");
  header.append(element("h4", "", system.label), element("span", "", humanize(system.status)));
  card.append(header);
  const metrics = element("dl");
  Object.entries(metricLabels).forEach(([key, label]) => {
    const interval = system.metrics?.[key];
    if (!interval) return;
    metrics.append(element("dt", "", label), element("dd", "", formatInterval(interval)));
  });
  if (metrics.children.length) card.append(metrics);
  if (!metrics.children.length) card.append(element("p", "", system.reason || "No validated metrics are available."));
  return card;
}

async function loadResearchResults() {
  const panel = document.querySelector("#research-results");
  const status = document.querySelector("#results-status");
  const title = document.querySelector("#results-title");
  const message = document.querySelector("#results-message");
  const systems = document.querySelector("#result-systems");
  try {
    const response = await fetch("/api/results");
    if (!response.ok) throw new Error("Results unavailable");
    const result = await response.json();
    panel.dataset.status = result.status;
    status.textContent = humanize(result.status);
    title.textContent = result.status === "ready" ? "Locked evaluation results" : result.status === "partial" ? "Partial evaluation results" : "Locked evaluation pending";
    message.textContent = result.message;
    systems.replaceChildren(...(result.systems || []).map(renderResearchSystem));
  } catch (error) {
    panel.dataset.status = "error";
    status.textContent = "Unavailable";
    title.textContent = "Evaluation artifact could not be read";
    message.textContent = "No research values are displayed. Run verify.cmd and inspect the stored report.";
    systems.replaceChildren();
  } finally {
    panel.setAttribute("aria-busy", "false");
  }
}

const navToggle = document.querySelector(".nav-toggle");
const nav = document.querySelector("#main-nav");
navToggle.addEventListener("click", () => {
  const open = nav.classList.toggle("open");
  navToggle.setAttribute("aria-expanded", String(open));
  navToggle.textContent = open ? "Close" : "Menu";
});
nav.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => {
  nav.classList.remove("open");
  navToggle.setAttribute("aria-expanded", "false");
  navToggle.textContent = "Menu";
}));

restoreReadiness();
loadResearchResults();
