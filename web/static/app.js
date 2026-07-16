"use strict";

const form = document.querySelector("#query-form");
const question = document.querySelector("#question");
const language = document.querySelector("#language");
const count = document.querySelector("#character-count");
const answerRegion = document.querySelector("#answer-region");
const answerStatus = document.querySelector("#answer-status");
const answerMetrics = document.querySelector("#answer-metrics");
const answerText = document.querySelector("#answer-text");
const citationButtons = document.querySelector("#citation-buttons");
const citationDialog = document.querySelector("#citation-dialog");
const citationContent = document.querySelector("#dialog-content");
const sourcesDialog = document.querySelector("#sources-dialog");
const sourceList = document.querySelector("#source-list");
const sourceSummary = document.querySelector("#source-summary");

const statusLabels = {
  answered: "Grounded answer",
  abstained: "Insufficient evidence",
  safety_redirect: "Use a current official service",
};

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function setLoading(loading) {
  const button = form.querySelector("button[type='submit']");
  button.disabled = loading;
  button.querySelector("span").textContent = loading ? "Searching local evidence..." : "Find grounded guidance";
}

function renderCitation(citation, ordinal) {
  citationContent.replaceChildren();
  const card = element("article", "citation-detail");
  card.append(element("p", "eyebrow", `Citation ${ordinal + 1}`));
  card.append(element("h3", "", `${citation.agency} - ${citation.title}`));
  const quote = element("blockquote", "", citation.excerpt);
  card.append(quote);
  const details = element("dl");
  [
    ["Evidence ID", citation.evidence_id || "Not listed"],
    ["Page / section", `${citation.page} / ${citation.section}`],
    ["Published", citation.published_date || "Not listed"],
    ["Accessed", citation.accessed_date || "Not listed"],
    ["Checksum", citation.checksum || "Not listed"],
    ["Checksum status", citation.checksum_status || "unverified"],
    ["Hazards", (citation.hazard_tags || []).join(", ") || "General"],
    ["Evidence type", citation.evidence_type || "source_extract"],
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

function renderResult(result) {
  answerRegion.hidden = false;
  answerRegion.dataset.status = result.status;
  answerStatus.textContent = statusLabels[result.status] || result.status;
  const support = Math.round((result.evidence_support || 0) * 100);
  answerMetrics.textContent = `${result.retrieval_mode} | ${support}% support | ${result.latency_ms.toFixed(1)} ms`;
  answerText.textContent = result.answer;
  citationButtons.replaceChildren();
  (result.citations || []).forEach((citation, index) => {
    const button = element("button", "", `[${index + 1}] ${citation.agency} - ${citation.page}`);
    button.type = "button";
    button.addEventListener("click", () => renderCitation(citation, index));
    citationButtons.append(button);
  });
  answerRegion.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const value = question.value.trim();
  if (value.length < 2) {
    question.focus();
    return;
  }
  setLoading(true);
  try {
    const response = await fetch("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: value, language: language.value }),
    });
    if (!response.ok) throw new Error(`Request failed (${response.status})`);
    renderResult(await response.json());
  } catch (error) {
    renderResult({
      status: "abstained",
      answer: "The local service could not complete this request. Run verify.cmd, then restart LIGTAS-AI.",
      citations: [],
      retrieval_mode: "hybrid",
      evidence_support: 0,
      latency_ms: 0,
    });
  } finally {
    setLoading(false);
  }
});

question.addEventListener("input", () => {
  count.textContent = `${question.value.length} / 500`;
});

document.querySelectorAll(".hazard-card").forEach((card) => {
  card.addEventListener("click", () => {
    question.value = card.dataset.question || "";
    question.dispatchEvent(new Event("input"));
    document.querySelector("#ask").scrollIntoView({ behavior: "smooth" });
    window.setTimeout(() => question.focus(), 350);
  });
});

document.querySelector("#close-dialog").addEventListener("click", () => citationDialog.close());
citationDialog.addEventListener("click", (event) => {
  if (event.target === citationDialog) citationDialog.close();
});

function renderSource(source) {
  const card = element("article", "source-detail");
  card.append(element("p", "eyebrow", source.agency));
  card.append(element("h3", "", source.title));
  card.append(element("p", "", `Hazards: ${(source.hazard_tags || []).join(", ") || "General"}`));
  card.append(element("p", "", `Accessed: ${source.accessed_date || "Not listed"} | Checksum: ${source.checksum || "Not listed"} (${source.checksum_status || "unverified"})`));
  if (source.url) {
    const link = element("a", "", "Open source");
    link.href = source.url;
    link.target = "_blank";
    link.rel = "noreferrer";
    card.append(link);
  }
  sourceList.append(card);
}

document.querySelector("#view-sources").addEventListener("click", async () => {
  sourceList.replaceChildren();
  sourceSummary.textContent = "Loading local source metadata...";
  sourcesDialog.showModal();
  try {
    const response = await fetch("/api/sources");
    if (!response.ok) throw new Error("Source register unavailable");
    const result = await response.json();
    sourceSummary.textContent = `${result.count} sources in corpus ${result.corpus_version}.`;
    result.sources.forEach(renderSource);
  } catch (error) {
    sourceSummary.textContent = "The source register could not be loaded. Run verify.cmd and restart the app.";
  }
});

document.querySelector("#close-sources-dialog").addEventListener("click", () => sourcesDialog.close());
sourcesDialog.addEventListener("click", (event) => {
  if (event.target === sourcesDialog) sourcesDialog.close();
});

const navToggle = document.querySelector(".nav-toggle");
const nav = document.querySelector("#main-nav");
navToggle.addEventListener("click", () => {
  const open = nav.classList.toggle("open");
  navToggle.setAttribute("aria-expanded", String(open));
});
nav.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => {
  nav.classList.remove("open");
  navToggle.setAttribute("aria-expanded", "false");
}));
