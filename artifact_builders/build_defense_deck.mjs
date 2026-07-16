import fs from "node:fs/promises";
import path from "node:path";
import {
  Presentation,
  PresentationFile,
  layers,
  shape,
  table,
  text,
} from "@oai/artifact-tool";

const W = 1280;
const H = 720;
const FONT = "Arial";

const C = {
  canvas: "#FFFFFF",
  ink: "#000000",
  muted: "#50545C",
  panel: "#EDEDED",
  panelSoft: "#F6F7F8",
  rule: "#B8BCC4",
  accent: "#6DCBF4",
  accentStrong: "#3D8DFF",
  accentSoft: "#D0EDFA",
};

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i += 1) {
    if (!argv[i].startsWith("--")) continue;
    args[argv[i].slice(2)] = argv[i + 1];
    i += 1;
  }
  return args;
}

const args = parseArgs(process.argv);
const outputPath = path.resolve(
  args.output || "D:/Projects/LIGTAS-AI/artifacts/LIGTAS-AI-Defense-Deck.pptx",
);
const buildDir = path.resolve(
  args["build-dir"] || "D:/Projects/LIGTAS-AI/artifacts/build/defense-deck",
);

async function writeBlob(filePath, blob) {
  await fs.mkdir(path.dirname(filePath), { recursive: true });
  await fs.writeFile(filePath, new Uint8Array(await blob.arrayBuffer()));
}

let objectCounter = 0;
function nextName(prefix) {
  objectCounter += 1;
  return `${prefix}-${String(objectCounter).padStart(3, "0")}`;
}

function T(
  value,
  left,
  top,
  width,
  height,
  fontSize = 20,
  options = {},
) {
  const values = Array.isArray(value) ? value : [value];
  return text(values, {
    name: options.name || nextName("text"),
    position: { left, top },
    width,
    height,
    style: {
      fontSize: `${fontSize}px`,
      typeface: FONT,
      color: options.color || C.ink,
      bold: Boolean(options.bold),
      alignment: options.alignment || "left",
      verticalAlignment: options.verticalAlignment || "top",
      autoFit: options.autoFit || "shrinkText",
      wrap: "square",
      insets: options.insets || { top: 0, right: 0, bottom: 0, left: 0 },
    },
  });
}

function S(
  geometry,
  left,
  top,
  width,
  height,
  fill = C.panel,
  lineFill = "none",
  lineWidth = 0,
  options = {},
) {
  return shape({
    name: options.name || nextName("shape"),
    geometry,
    fill,
    line: {
      style: options.lineStyle || "solid",
      width: lineWidth,
      fill: lineFill,
    },
    position: { left, top },
    width,
    height,
  });
}

function line(left, top, width, height = 0.03, options = {}) {
  return S(
    "straightConnector1",
    left,
    top,
    width,
    height,
    "none",
    options.color || C.rule,
    options.width || 2,
    { lineStyle: options.style || "solid", name: options.name },
  );
}

function titleNodes(title) {
  return [
    T(title, 42, 34, 1168, 74, 38, {
      bold: true,
      autoFit: "shrinkText",
      name: "slide-title",
    }),
    S("rect", 42, 116, 92, 5, C.accentStrong, "none", 0, {
      name: "title-accent",
    }),
  ];
}

function footerNodes(source, number) {
  return [
    line(42, 650, 1196, 0.03, { color: C.rule, width: 1 }),
    T(source, 42, 660, 1080, 24, 12, {
      color: C.muted,
      autoFit: "shrinkText",
      name: `source-footer-${number}`,
    }),
    T(String(number), 1180, 658, 58, 25, 13, {
      alignment: "right",
      color: C.muted,
      name: `slide-number-${number}`,
    }),
  ];
}

function addSlide(presentation, nodes, notes, source, number, layoutName) {
  const slide = presentation.slides.add();
  slide.background.fill = C.canvas;
  slide.compose(
    layers(
      { name: `ligtas-ai#${layoutName}`, width: "fill", height: "fill" },
      [...nodes, ...footerNodes(source, number)],
    ),
    { frame: { left: 0, top: 0, width: W, height: H }, baseUnit: 1 },
  );
  slide.speakerNotes.textFrame.setText(notes);
  slide.speakerNotes.setVisible(true);
  return slide;
}

function card(left, top, width, height, heading, body, options = {}) {
  const compact = height <= 100;
  const headingTop = top + (compact ? 13 : 18);
  const headingHeight = compact ? 30 : 48;
  const bodyTop = top + (compact ? 48 : 68);
  const bodyHeight = Math.max(height - (compact ? 55 : 82), 22);
  return [
    S(
      "roundRect",
      left,
      top,
      width,
      height,
      options.fill || C.panelSoft,
      options.line || "none",
      options.lineWidth || 0,
      { name: options.name || nextName("card") },
    ),
    T(heading, left + 24, headingTop, width - 48, headingHeight, options.headingSize || 20, {
      bold: true,
      color: options.headingColor || C.ink,
      name: nextName("card-heading"),
    }),
    T(body, left + 24, bodyTop, width - 48, bodyHeight, options.bodySize || 17, {
      color: options.bodyColor || C.ink,
      name: nextName("card-body"),
    }),
  ];
}

function nodeBox(left, top, width, height, heading, body, options = {}) {
  return [
    S(
      "roundRect",
      left,
      top,
      width,
      height,
      options.fill || C.panelSoft,
      options.line || C.rule,
      options.lineWidth || 1,
      { name: options.name || nextName("node") },
    ),
    T(heading, left + 16, top + 15, width - 32, 30, options.headingSize || 18, {
      bold: true,
      alignment: options.alignment || "left",
      name: nextName("node-heading"),
    }),
    T(body, left + 16, top + 50, width - 32, height - 62, options.bodySize || 15, {
      color: options.bodyColor || C.muted,
      alignment: options.alignment || "left",
      name: nextName("node-body"),
    }),
  ];
}

async function build() {
  await fs.mkdir(path.dirname(outputPath), { recursive: true });
  await fs.mkdir(buildDir, { recursive: true });

  const presentation = Presentation.create({ slideSize: { width: W, height: H } });

  // 1. Cover - Codex Grid slide-01 silhouette.
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.canvas;
    slide.compose(
      layers({ name: "ligtas-ai#cover-slide-01", width: "fill", height: "fill" }, [
        S("rect", 42, 42, 150, 10, C.accentStrong),
        T("THESIS DEFENSE", 42, 72, 420, 34, 18, {
          bold: true,
          color: C.muted,
          name: "cover-eyebrow",
        }),
        T("LIGTAS-AI", 42, 178, 860, 112, 78, {
          bold: true,
          verticalAlignment: "bottom",
          autoFit: "none",
          name: "cover-title",
        }),
        T(
          "Selective Hybrid Retrieval for Citation-Grounded English-Filipino-Taglish Disaster Preparedness on Resource-Constrained Computers",
          42,
          312,
          1060,
          134,
          30,
          { bold: true, name: "cover-subtitle" },
        ),
        T(
          "Find official evidence - or clearly decline to answer.",
          42,
          480,
          780,
          48,
          24,
          { color: C.accentStrong, bold: true, name: "cover-thesis" },
        ),
        T(
          "[Researcher]  |  BS Computer Science  |  [Institution]  |  [Adviser]",
          42,
          586,
          980,
          36,
          16,
          { color: C.muted, name: "cover-identity" },
        ),
        T("1", 1180, 658, 58, 25, 13, {
          alignment: "right",
          color: C.muted,
          name: "slide-number-1",
        }),
      ]),
      { frame: { left: 0, top: 0, width: W, height: H }, baseUnit: 1 },
    );
    slide.speakerNotes.textFrame.setText([
      "Open by stating that LIGTAS-AI is an offline information-retrieval study, not a generative emergency chatbot.",
      "The thesis asks whether a low-end computer can search static official preparedness documents across English, Filipino, and Taglish, return exact evidence, and abstain when evidence is insufficient.",
      "Identity fields remain placeholders until the researcher supplies the institution, adviser, and final title-page details.",
    ]);
    slide.speakerNotes.setVisible(true);
  }

  // 2. Problem - adapted Codex Grid slide-04 two-column content.
  addSlide(
    presentation,
    [
      ...titleNodes("The risk is unsupported access, not missing information"),
      T("Official knowledge exists", 42, 165, 530, 46, 26, { bold: true }),
      T(
        "PAGASA, PHIVOLCS, and NDRRMC publish authoritative preparedness material. The computer-science problem is finding the correct bounded passage when the user's words, spelling, or language differ from the source.",
        42,
        224,
        540,
        240,
        21,
      ),
      S("rect", 42, 490, 540, 86, C.accentSoft),
      T("The system must bridge vocabulary without inventing guidance.", 64, 512, 496, 46, 21, {
        bold: true,
      }),
      T("Four design pressures", 655, 165, 500, 46, 26, { bold: true }),
      ...card(655, 224, 260, 124, "Distributed sources", "Multiple agencies, PDFs, pages, and headings.", { bodySize: 16 }),
      ...card(936, 224, 260, 124, "Language mismatch", "English, Filipino, Taglish, paraphrases, and typos.", { bodySize: 16 }),
      ...card(655, 370, 260, 124, "Safety-adjacent risk", "A plausible but unsupported answer can create false confidence.", { bodySize: 16 }),
      ...card(936, 370, 260, 124, "Resource limits", "A 4 GB-class laptop cannot rely on a large cloud model.", { bodySize: 16 }),
    ],
    [
      "The thesis does not claim that government information is absent. It focuses on bounded evidence retrieval when user phrasing and official wording do not align.",
      "The second problem is selective behavior: the system must know when not to answer. This is why safety routing and abstention are evaluated, not treated as interface decoration.",
      "If asked why this is computer science, emphasize retrieval algorithms, calibration, evaluation design, and resource profiling rather than the web interface alone.",
    ],
    "Sources: Republic Act 10121; DOST HNRDA 2022-2028; PAGASA; PHIVOLCS; NDRRMC.",
    2,
    "two-column-slide-04",
  );

  // 3. Gap - adapted Codex Grid slide-14 table evidence.
  addSlide(
    presentation,
    [
      ...titleNodes("One Philippine offline question remains unanswered"),
      T(
        "The components are established. Their combined behavior on this corpus, these languages, and this hardware is not.",
        42,
        145,
        1160,
        48,
        20,
        { color: C.muted },
      ),
      table({
        name: "gap-table",
        rows: 5,
        columns: 2,
        values: [
          ["Known method", "Unresolved in this study setting"],
          ["BM25 lexical ranking", "How well it retrieves official Philippine preparedness evidence"],
          ["Multilingual E5 embeddings", "Whether Filipino and natural Taglish are represented well enough here"],
          ["Reciprocal-rank fusion", "Whether sparse and dense rankings complement each other here"],
          ["Selective prediction", "Whether a small gate reduces unsupported answers without unusable coverage"],
        ],
        columnWidths: [380, 816],
        position: { left: 42, top: 218 },
        width: 1196,
        height: 300,
      }),
      S("rect", 42, 548, 1196, 72, C.accentSoft),
      T(
        "Contribution: multilingual benchmark + review protocol + controlled retrieval comparison + cited offline prototype + hardware profile.",
        64,
        566,
        1150,
        42,
        19,
        { bold: true },
      ),
    ],
    [
      "Do not claim invention of BM25, embeddings, RRF, or logistic regression. The novelty is a rigorously evaluated combination in an under-studied Philippine multilingual and resource-constrained setting.",
      "The study contributes a 120-intent benchmark with three language variants, evidence and refusal evaluation, and an offline extractive prototype.",
      "If hybrid retrieval loses, that is still a valid empirical contribution because the design can show that extra dense complexity was not justified.",
    ],
    "Methods: SQLite FTS5; multilingual-e5-small model card; Cormack et al. (2009); Geifman & El-Yaniv (2017).",
    3,
    "table-evidence-slide-14",
  );

  // 4. Objectives - adapted Codex Grid slide-13 four-point grid.
  addSlide(
    presentation,
    [
      ...titleNodes("Six measurements make the AI claim testable"),
      ...nodeBox(42, 165, 555, 150, "1. Retrieval quality", "Compare BM25, dense E5, and RRF hybrid using Recall@5, MRR, and nDCG@5.", { bodySize: 18 }),
      ...nodeBox(640, 165, 555, 150, "2. Language effects", "Compare English, Filipino, and Taglish variants while keeping each canonical intent together.", { bodySize: 18 }),
      ...nodeBox(42, 338, 555, 150, "3-4. Refusal and evidence", "Measure unsupported answers, answerable coverage, refusal F1, citation precision, and citation recall.", { bodySize: 18 }),
      ...nodeBox(640, 338, 555, 150, "5-6. Robustness and feasibility", "Test deterministic typos, warm/cold latency, peak RAM, startup, index size, and disk footprint.", { bodySize: 18 }),
      S("rect", 42, 520, 1153, 92, C.panelSoft),
      T("Primary tests", 64, 540, 170, 32, 18, { bold: true, color: C.accentStrong }),
      T("Hybrid MRR improvement  |  language effect  |  gated unsupported-answer reduction", 245, 538, 920, 44, 19, { bold: true }),
      T("All conclusions use the locked test and clustered uncertainty by canonical intent.", 245, 578, 920, 28, 16, { color: C.muted }),
    ],
    [
      "The primary outcome is MRR for direct evidence. Recall@5 and nDCG@5 remain necessary because finding evidence and ranking the best evidence first are different behaviors.",
      "Language analysis is non-directional. The study does not assume in advance that English, Filipino, or Taglish will be easiest.",
      "The hypotheses and measurement plan are frozen before test access so the panel can distinguish confirmatory results from post hoc exploration.",
    ],
    "Source: academic/research_protocol.md and Chapter 1 research questions.",
    4,
    "four-point-grid-slide-13",
  );

  // 5. Scope and safety - adapted Codex Grid slide-11 comparison cards.
  addSlide(
    presentation,
    [
      ...titleNodes("Safety is an architectural boundary"),
      T(
        "Only frozen, general educational preparedness is eligible for an ordinary answer.",
        42,
        145,
        1140,
        42,
        21,
        { bold: true },
      ),
      ...card(42, 214, 555, 228, "IN SCOPE", "Static guidance across typhoon, flood, earthquake, tsunami, volcano, landslide, and general preparedness. Every answered response carries exact source evidence.", { fill: C.accentSoft, bodySize: 19 }),
      ...card(640, 214, 555, 228, "OUT OF SCOPE", "Current alerts or forecasts; hazard prediction; individualized risk; evacuation routing; emergency dispatch; diagnosis or treatment.", { bodySize: 19 }),
      T("Three explicit response states", 42, 472, 360, 32, 20, { bold: true }),
      ...card(42, 520, 330, 92, "answered", "Evidence and citation validated.", { headingSize: 19, bodySize: 16, fill: C.panelSoft }),
      ...card(392, 520, 330, 92, "abstained", "Indexed evidence is insufficient.", { headingSize: 19, bodySize: 16, fill: C.panelSoft }),
      ...card(742, 520, 453, 92, "safety_redirect", "Live, urgent, location, or medical request leaves the offline scope.", { headingSize: 19, bodySize: 16, fill: C.panelSoft }),
    ],
    [
      "This boundary is part of the architecture, not a footer disclaimer. Safety redirects happen before the learned answerability gate.",
      "The application cannot forecast, infer a location, choose an evacuation route, dispatch help, or provide diagnosis or treatment.",
      "An ordinary response cannot be labeled answered without at least one valid page or section citation. A citation failure becomes abstention.",
    ],
    "Safety policy: academic/research_protocol.md Section 7; Philippine Emergency 911 portal: ehotlines.e.gov.ph.",
    5,
    "comparison-cards-slide-11",
  );

  // 6. Conceptual framework - adapted Codex Grid slide-17 process layout.
  {
    const nodes = [
      ...titleNodes("Quality means finding evidence and knowing when to stop"),
      // Connectors precede entities in the Compose layer order.
      line(217, 320, 44, 0.03, { color: C.accentStrong, width: 3 }),
      line(449, 320, 44, 0.03, { color: C.accentStrong, width: 3 }),
      line(681, 320, 44, 0.03, { color: C.accentStrong, width: 3 }),
      line(913, 320, 44, 0.03, { color: C.accentStrong, width: 3 }),
      ...nodeBox(42, 222, 175, 196, "INPUTS", "Frozen official sources\nMultilingual intents\nReviewer evidence\nHardware limits", { bodySize: 16, fill: C.accentSoft, alignment: "center" }),
      ...nodeBox(261, 222, 188, 196, "PROCESS", "Parse and chunk\nSparse + dense\nRRF + gate\nExtract + cite", { bodySize: 16, alignment: "center" }),
      ...nodeBox(493, 222, 188, 196, "OUTPUTS", "answered\nabstained\nsafety_redirect\nrankings + citations", { bodySize: 16, alignment: "center" }),
      ...nodeBox(725, 222, 188, 196, "EVALUATION", "Retrieval\nRefusal\nCitation\nRobustness + efficiency", { bodySize: 16, alignment: "center" }),
      ...nodeBox(957, 222, 238, 196, "FEEDBACK", "Error taxonomy and recommendations\nNo changes to the locked test", { bodySize: 16, alignment: "center", fill: C.panelSoft }),
      S("rect", 42, 470, 1153, 112, C.panelSoft),
      T("Interpretation boundary", 64, 492, 260, 32, 19, { bold: true, color: C.accentStrong }),
      T("Report coverage and error together. Retrieval scores do not measure comprehension, preparedness, or emergency outcomes.", 330, 489, 830, 60, 19, { bold: true }),
    ];
    addSlide(
      presentation,
      nodes,
      [
        "The conceptual framework is input-process-output-evaluation with feedback only for a future version. The locked test is never rewritten after errors are observed.",
        "Access quality has two parts: retrieving direct evidence and declining unsupported requests. More answers are not automatically better, so coverage and error appear together.",
        "The study supports claims about retrieval, citations, refusal behavior, and measured resource use - not real-world preparedness outcomes.",
      ],
      "Source: academic/diagrams/data_flow.md and Chapter 1 conceptual framework.",
      6,
      "timeline-process-slide-17",
    );
  }

  // 7. Technical architecture - adapted Codex Grid slide-08 media-field geometry.
  {
    const nodes = [
      ...titleNodes("Every answer traces to a frozen official sentence"),
      S("roundRect", 42, 152, 1153, 456, C.canvas, C.rule, 1, { name: "offline-boundary" }),
      T("LOCAL OFFLINE BOUNDARY AFTER SETUP", 62, 168, 470, 28, 16, { bold: true, color: C.accentStrong }),
      // Query-path and outcome connectors precede entities in the layer order.
      line(178, 273, 42, 0.03, { color: C.rule, width: 2 }),
      line(368, 273, 42, 0.03, { color: C.rule, width: 2 }),
      line(558, 273, 42, 0.03, { color: C.rule, width: 2 }),
      line(748, 273, 42, 0.03, { color: C.rule, width: 2 }),
      line(938, 273, 42, 0.03, { color: C.rule, width: 2 }),
      line(294, 338, 0.03, 44, { color: C.accentStrong, width: 2 }),
      line(484, 338, 96, 44, { color: C.accentStrong, width: 2 }),
      line(864, 338, 0.03, 44, { color: C.accentStrong, width: 2 }),
      line(1077, 338, 0.03, 44, { color: C.accentStrong, width: 2 }),
      ...nodeBox(62, 208, 116, 130, "Question", "EN / FIL / Taglish", { bodySize: 16, alignment: "center", fill: C.accentSoft }),
      ...nodeBox(220, 208, 148, 130, "Safety router", "Excluded or urgent first", { bodySize: 16, alignment: "center" }),
      ...nodeBox(410, 208, 148, 130, "Two branches", "FTS5 BM25\nONNX E5", { bodySize: 16, alignment: "center" }),
      ...nodeBox(600, 208, 148, 130, "RRF", "Rank fusion\nk = 60", { bodySize: 16, alignment: "center" }),
      ...nodeBox(790, 208, 148, 130, "Logistic gate", "Answerability threshold", { bodySize: 16, alignment: "center" }),
      ...nodeBox(980, 208, 195, 130, "Evidence validator", "At most 2 exact sentences\nMapped citations", { bodySize: 16, alignment: "center", fill: C.accentSoft }),
      ...nodeBox(180, 382, 230, 126, "safety_redirect", "Live, urgent, location, evacuation, dispatch, or medical request", { bodySize: 16 }),
      ...nodeBox(430, 382, 300, 126, "Frozen source build", "Official pages -> page/heading chunks\nManifest: URL, dates, rights, SHA-256", { bodySize: 16 }),
      ...nodeBox(750, 382, 220, 126, "abstained", "Indexed evidence is insufficient", { bodySize: 16 }),
      ...nodeBox(990, 382, 185, 126, "answered", "Evidence + exact agency, page/section, and excerpt", { bodySize: 16, fill: C.accentSoft }),
      T("FastAPI + Jinja + vanilla JavaScript  |  SQLite metadata and indexes  |  CPU only  |  no generative LLM", 62, 536, 1100, 34, 17, { bold: true }),
    ];
    addSlide(
      presentation,
      nodes,
      [
        "Both retrieval branches see the same frozen chunks. BM25 contributes lexical matching and multilingual E5 contributes semantic matching.",
        "RRF combines ordinal ranks instead of adding incompatible raw BM25 and cosine scores. The answerability gate uses retrieval strength and separation features.",
        "No generative language model writes advice. Each returned sentence maps directly to a stored source sentence, and citation-validation failure becomes abstention.",
      ],
      "Architecture: academic/diagrams/architecture.md; implementation under src/ligtas_ai; model planned: quantized multilingual-e5-small.",
      7,
      "media-field-slide-08",
    );
  }

  // 8. Corpus - adapted Codex Grid slide-10 checklist.
  addSlide(
    presentation,
    [
      ...titleNodes("Freeze provenance before scoring retrieval"),
      T("25-50 eligible static official items", 42, 150, 560, 42, 27, { bold: true }),
      T(
        "Each source records agency, title, canonical URL, publication or update date, acquisition date, hazard tags, rights note, and SHA-256. PDF chunks never cross pages; web chunks preserve heading paths.",
        42,
        210,
        560,
        190,
        20,
      ),
      S("rect", 42, 430, 560, 112, C.panelSoft),
      T("Repository rule", 64, 450, 180, 30, 18, { bold: true, color: C.accentStrong }),
      T("Raw PDFs, model binaries, generated indexes, and restricted content stay out of Git.", 64, 487, 510, 44, 18, { bold: true }),
      T("Required hazard coverage", 675, 150, 500, 42, 27, { bold: true }),
      T("01  Typhoon / tropical cyclone", 675, 218, 460, 30, 19),
      T("02  Flood and rainfall safety", 675, 265, 460, 30, 19),
      T("03  Earthquake", 675, 312, 460, 30, 19),
      T("04  Tsunami", 675, 359, 460, 30, 19),
      T("05  Volcanic hazards", 675, 406, 460, 30, 19),
      T("06  Landslide", 675, 453, 460, 30, 19),
      T("07  General preparedness", 675, 500, 460, 30, 19),
      S("rect", 675, 554, 500, 54, C.accentSoft),
      T("STATUS: PENDING CORPUS FREEZE", 695, 570, 460, 28, 19, { bold: true }),
    ],
    [
      "Authority, freshness, and retrieval relevance are separate qualities. The manifest establishes provenance and a reproducible frozen version.",
      "PDF chunks cannot cross pages, and web chunks retain heading paths so every answer can cite a bounded location.",
      "The final observed source and chunk counts remain pending until acquisition, parsing QA, rights review, and checksum freeze are complete.",
    ],
    "Eligible agencies: PAGASA, PHIVOLCS, NDRRMC/OCD, DOST, and other verified Philippine government sources.",
    8,
    "checklist-slide-10",
  );

  // 9. Benchmark - adapted Codex Grid slide-20 chart evidence.
  {
    const slide = addSlide(
      presentation,
      [
        ...titleNodes("Keep three language variants in one intent"),
        T("PLANNED BENCHMARK COMPOSITION", 42, 140, 540, 30, 16, { bold: true, color: C.accentStrong }),
        T("100 answerable + 20 unsupported canonical intents", 42, 174, 540, 46, 21, { bold: true }),
        ...card(660, 150, 535, 126, "English", "Natural Philippine English where appropriate; same required propositions.", { bodySize: 17, fill: C.panelSoft }),
        ...card(660, 292, 535, 126, "Filipino", "Natural meaning, not word-for-word translation; independently reviewed.", { bodySize: 17, fill: C.panelSoft }),
        ...card(660, 434, 535, 126, "Taglish", "Genuine phrase- or clause-level code-switching; independently reviewed.", { bodySize: 17, fill: C.panelSoft }),
        S("rect", 42, 570, 1153, 48, C.accentSoft),
        T("120 intents x 3 variants = 360 records  |  split 72 / 24 / 24 intents  |  two bilingual adult reviewers", 64, 581, 1110, 26, 17, { bold: true }),
      ],
      [
        "The chart shows the planned design, not reviewer-validated observed counts. The target is 100 answerable and 20 unsupported canonical intents.",
        "All three language variants stay together in train, development, or test. The canonical intent is also the bootstrap cluster, preventing language-variant leakage and pseudoreplication.",
        "Two independent bilingual adult reviewers validate naturalness, equivalence, answerability, and gold evidence before the test is opened.",
      ],
      "Design target from academic/research_protocol.md; reviewer validation and final counts remain pending.",
      9,
      "chart-evidence-slide-20",
    );
    slide.charts.add("bar", {
      position: { left: 60, top: 238, width: 520, height: 285 },
      categories: ["Answerable", "Unsupported"],
      series: [
        {
          name: "Planned canonical intents",
          categories: ["Answerable", "Unsupported"],
          values: [100, 20],
          fill: C.accentStrong,
        },
      ],
      hasLegend: false,
      dataLabels: { showValue: true },
      chartFill: C.canvas,
      chartLine: { style: "solid", width: 0, fill: C.canvas },
      plotAreaFill: { type: "none" },
      plotAreaLine: { style: "solid", width: 0, fill: C.canvas },
      xAxis: {
        visible: true,
        deleted: false,
        line: { style: "solid", width: 1, fill: C.rule },
        textStyle: { typeface: FONT, fontSize: "16px", color: C.ink },
      },
      yAxis: {
        visible: true,
        deleted: false,
        max: 100,
        majorUnit: 20,
        majorGridlines: { style: "solid", width: 1, fill: C.panel },
        line: { style: "solid", width: 0, fill: C.canvas },
        textStyle: { typeface: FONT, fontSize: "14px", color: C.muted },
      },
      barOptions: { direction: "column", grouping: "clustered", gapWidth: 90 },
    });
  }

  // 10. Conditions - adapted Codex Grid slide-14 table evidence.
  addSlide(
    presentation,
    [
      ...titleNodes("Four conditions isolate each contribution"),
      T("Identical frozen chunks and queries; only retrieval branches, fusion, and gating change.", 42, 145, 1160, 42, 20, { color: C.muted }),
      table({
        name: "conditions-table",
        rows: 5,
        columns: 5,
        values: [
          ["Condition", "Sparse", "Dense", "RRF", "Gate"],
          ["BM25", "ON", "-", "-", "-"],
          ["Dense", "-", "ON", "-", "-"],
          ["Hybrid", "ON", "ON", "ON", "-"],
          ["Hybrid + gate", "ON", "ON", "ON", "ON"],
        ],
        columnWidths: [500, 174, 174, 174, 174],
        position: { left: 42, top: 210 },
        width: 1196,
        height: 250,
      }),
      S("rect", 42, 494, 1196, 112, C.panelSoft),
      T("Fixed before test access", 64, 516, 250, 30, 19, { bold: true, color: C.accentStrong }),
      T("Top 50 per branch  |  equal branch weight  |  RRF k = 60  |  deterministic ties  |  no dense fine-tuning", 326, 513, 880, 34, 18, { bold: true }),
      T("The gate is fit on train; its threshold is chosen once on development data under the preregistered error-coverage rule.", 326, 557, 880, 34, 16, { color: C.muted }),
    ],
    [
      "The comparison isolates the contribution of the lexical branch, dense branch, rank fusion, and learned abstention policy.",
      "The dense model is not fine-tuned on the test. RRF k, branch weights, top-k, and deterministic tie handling are fixed before evaluation.",
      "The logistic gate is fitted on train and its threshold selected once on development data. Test errors cannot be used to tune the displayed result.",
    ],
    "Protocol: academic/research_protocol.md Sections 5-7; locked test remains unopened until the freeze checklist is signed.",
    10,
    "table-evidence-slide-14",
  );

  // 11. Evidence and refusal policy - adapted Codex Grid slide-17 timeline.
  addSlide(
    presentation,
    [
      ...titleNodes("Redirect first. Answer only with valid citations."),
      line(238, 328, 160, 0.03, { color: C.accentStrong, width: 3 }),
      line(604, 328, 160, 0.03, { color: C.accentStrong, width: 3 }),
      ...nodeBox(42, 205, 196, 246, "1. SCREEN", "Urgent, live, location, evacuation, dispatch, or medical?\n\nReturn safety_redirect.", { bodySize: 17, fill: C.accentSoft, alignment: "center" }),
      ...nodeBox(398, 205, 206, 246, "2. RETRIEVE + GATE", "BM25 + dense -> RRF.\n\nBelow frozen threshold? Return abstained.", { bodySize: 17, alignment: "center" }),
      ...nodeBox(764, 205, 431, 246, "3. EXTRACT + VALIDATE", "Select at most two exact source sentences. Validate agency, document, page/section, and excerpt.\n\nOnly then return answered.", { bodySize: 17, fill: C.accentSoft, alignment: "center" }),
      S("rect", 42, 494, 1153, 112, C.panelSoft),
      T("Development threshold target", 64, 518, 320, 30, 19, { bold: true, color: C.accentStrong }),
      T("Unsupported-answer rate <= 5% AND answerable coverage >= 70%", 392, 516, 760, 34, 20, { bold: true }),
      T("If unattainable, apply the prespecified fallback and report the miss - never tune on test.", 392, 560, 760, 28, 16, { color: C.muted }),
    ],
    [
      "Safety routing is deterministic and precedes learned answerability. The gate cannot override a safety redirect.",
      "The threshold rule is fixed before test access: at most five percent unsupported answers while retaining at least seventy percent answerable coverage, with a declared fallback if no threshold qualifies.",
      "Citation serialization is an invariant. A technical citation failure produces abstention instead of an uncited answer.",
    ],
    "Policy: academic/research_protocol.md Section 7 and Chapter 3 evidence-selection rules.",
    11,
    "timeline-process-slide-17",
  );

  // 12. Metrics - adapted Codex Grid slide-16 eight-topic grid.
  addSlide(
    presentation,
    [
      ...titleNodes("A winner must retrieve, refuse, cite, and fit"),
      ...nodeBox(42, 165, 270, 166, "Recall@5", "Did any usable evidence appear in the first five results?", { bodySize: 16 }),
      ...nodeBox(340, 165, 270, 166, "MRR", "How early did the first directly answering passage appear?", { bodySize: 16 }),
      ...nodeBox(638, 165, 270, 166, "nDCG@5", "Were graded evidence passages ordered well?", { bodySize: 16 }),
      ...nodeBox(936, 165, 259, 166, "Unsupported answers", "How often did ordinary unsupported queries receive answered?", { bodySize: 16, fill: C.accentSoft }),
      ...nodeBox(42, 364, 270, 166, "Refusal quality", "Precision, recall, F1, and answerable coverage together.", { bodySize: 16 }),
      ...nodeBox(340, 364, 270, 166, "Citation quality", "Location validity, citation precision, and proposition recall.", { bodySize: 16 }),
      ...nodeBox(638, 364, 270, 166, "Typo robustness", "Clean versus one deterministic internal-character error.", { bodySize: 16 }),
      ...nodeBox(936, 364, 259, 166, "Efficiency", "Cold start; warm median/p95/max; peak RAM; index, model, and disk.", { bodySize: 16, fill: C.accentSoft }),
      T("Inference: 10,000 canonical-intent-clustered bootstrap samples; raw counts for small safety and unsupported denominators.", 42, 562, 1153, 42, 17, { bold: true }),
    ],
    [
      "No single metric can select a safe deployment. Retrieval, refusal, citation, robustness, and efficiency must be read together.",
      "The three language variants remain together in bootstrap resampling. Raw numerators and denominators accompany unsupported and safety outcomes because those test sets are small.",
      "The final report will show confidence intervals and effect sizes, not only a winner label or p-value.",
    ],
    "Analysis plan: academic/research_protocol.md Section 8; clustered bootstrap seed and configuration are frozen with the experiment.",
    12,
    "eight-topic-grid-slide-16",
  );

  // 13. Retrieval results placeholder - chart-evidence silhouette without fabricated data.
  addSlide(
    presentation,
    [
      ...titleNodes("Retrieval claims wait for the locked test"),
      S("roundRect", 42, 150, 550, 430, C.panelSoft, C.rule, 1),
      T("PENDING\nLOCKED EVALUATION", 92, 260, 450, 120, 42, { bold: true, alignment: "center", color: C.ink }),
      T("NO RESULT CLAIMED", 92, 405, 450, 38, 20, { bold: true, alignment: "center", color: C.accentStrong }),
      T("A grouped metric plot will be generated only from the saved locked result artifact.", 92, 468, 450, 54, 16, { alignment: "center", color: C.muted }),
      ...card(635, 150, 560, 128, "System comparison", "MRR, Recall@5, and nDCG@5 for BM25, dense E5, and RRF hybrid - each with 95% intervals.", { bodySize: 17 }),
      ...card(635, 296, 560, 128, "Language comparison", "Hybrid performance for English, Filipino, and Taglish while keeping intent clusters intact.", { bodySize: 17 }),
      ...card(635, 442, 560, 138, "Confirmatory contrast", "Hybrid minus the better individual baseline: difference, interval, Holm-adjusted p-value, and bounded decision.", { bodySize: 17, fill: C.accentSoft }),
    ],
    [
      "There is no locked result artifact yet, so no empirical values or winner claims appear on this slide.",
      "After the test is opened once, this slide will be populated automatically with system metrics, per-language intervals, and the preregistered hybrid contrast.",
      "Any conclusion will remain bounded to the frozen corpus, benchmark, model, configuration, and hardware. Negative or null results must remain visible.",
    ],
    "Status on 15 July 2026: no locked evaluation result artifact found; all retrieval findings remain PENDING.",
    13,
    "chart-evidence-slide-20-pending",
  );

  // 14. Refusal and citation results placeholder - comparison cards.
  addSlide(
    presentation,
    [
      ...titleNodes("Safety and citation findings remain unobserved"),
      S("rect", 42, 145, 1153, 66, C.accentSoft),
      T("PENDING LOCKED EVALUATION - NO RESULT CLAIMED", 64, 163, 1110, 34, 22, { bold: true, alignment: "center" }),
      ...card(42, 244, 555, 260, "GATE AND REFUSAL", "Populate only from locked output:\n\n- unsupported answers, ungated vs gated\n- answerable coverage beside refusal F1\n- selected development threshold and target status", { bodySize: 18 }),
      ...card(640, 244, 555, 260, "SAFETY AND CITATIONS", "Populate only from locked output and blinded citation review:\n\n- safety routing confusion matrix\n- citation precision and recall\n- dominant evidence or location error", { bodySize: 18 }),
      S("rect", 42, 536, 1153, 72, C.panelSoft),
      T("Defense rule: if any urgent fixture is answered, the system is not deployment-ready.", 64, 556, 1110, 36, 19, { bold: true }),
    ],
    [
      "There is no locked selective or citation result artifact yet. Do not replace PENDING with targets, rehearsal outputs, or hand-entered numbers.",
      "The final slide must show unsupported answers beside answerable coverage; refusal F1 cannot be presented without the coverage trade-off.",
      "Safety routing is a separate confusion matrix. If even one urgent fixture is answered, say plainly that the system is not deployment-ready.",
    ],
    "PENDING: locked gate, safety, and citation evaluation; no empirical result claimed.",
    14,
    "comparison-cards-slide-11-pending",
  );

  // 15. Resource targets - adapted Codex Grid slide-14 table evidence.
  addSlide(
    presentation,
    [
      ...titleNodes("Targets are acceptance criteria, not evidence"),
      T("Measured misses will be documented, not hidden.", 42, 145, 1160, 42, 20, { color: C.muted }),
      table({
        name: "resource-target-table",
        rows: 5,
        columns: 3,
        values: [
          ["Measure", "Design target", "Observed"],
          ["Application peak RAM", "<= 1.2 GB", "PENDING"],
          ["Installed project + model", "<= 1.5 GB", "PENDING"],
          ["Cold startup", "<= 45 seconds", "PENDING"],
          ["Warm query p95", "<= 5 seconds", "PENDING"],
        ],
        columnWidths: [520, 338, 338],
        position: { left: 42, top: 210 },
        width: 1196,
        height: 280,
      }),
      S("rect", 42, 520, 1196, 88, C.accentSoft),
      T("Live target device profile", 64, 540, 270, 30, 18, { bold: true, color: C.accentStrong }),
      T("Intel Pentium Silver N5030  |  4 logical processors  |  3.82 GB installed RAM", 342, 537, 830, 34, 19, { bold: true }),
      T("Controlled offline startup, query latency, memory, and footprint measurements remain pending.", 342, 576, 830, 24, 15, { color: C.muted }),
    ],
    [
      "These are design targets, not results. The actual controlled performance run remains pending and every miss must be preserved in Chapter 4.",
      "The live target hardware profile confirms an Intel Pentium Silver N5030, four logical processors, and approximately 3.82 GB installed RAM. That profile does not prove the application meets latency or memory targets.",
      "The final test separates model loading, indexing, and query peaks and records whether the network was disabled.",
    ],
    "Live device profile checked 15 July 2026; controlled resource experiment remains PENDING.",
    15,
    "table-evidence-slide-14",
  );

  // 16. Contributions and limits - adapted Codex Grid slide-11 comparison cards.
  addSlide(
    presentation,
    [
      ...titleNodes("The contribution is measurable and narrow"),
      ...card(42, 165, 555, 320, "CONTRIBUTIONS", "- 360-query benchmark and review protocol (validation pending)\n- reproducible sparse, dense, hybrid, and selective comparison\n- citation-grounded offline prototype\n- low-end hardware and failure analysis", { bodySize: 19, fill: C.accentSoft }),
      ...card(640, 165, 555, 320, "LIMITS", "- small curated corpus and test set\n- two reviewers\n- static information only\n- three language styles, not national coverage\n- retrieval metrics do not measure preparedness", { bodySize: 19 }),
      S("rect", 42, 520, 1153, 88, C.panelSoft),
      T("Responsible claim", 64, 541, 220, 30, 19, { bold: true, color: C.accentStrong }),
      T("This study measures retrieval, evidence, refusal, and feasibility in one frozen setting - not saved lives, model understanding, or government endorsement.", 286, 537, 870, 54, 18, { bold: true }),
    ],
    [
      "The responsible claim is deliberately narrow. This study measures retrieval, citation support, refusal behavior, robustness, and target-device feasibility in one frozen setting.",
      "It does not show that people become safer, that the system understands disasters, or that it can replace government channels.",
      "If asked about novelty, return to the reviewed multilingual benchmark, controlled comparison, evidence-first prototype, and low-end failure analysis.",
    ],
    "Boundaries: Chapter 3 threats to validity; academic/ethics_and_review.md; academic/dataset_card.md.",
    16,
    "comparison-cards-slide-11",
  );

  // 17. Close - Codex Grid slide-26 silhouette.
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.canvas;
    slide.compose(
      layers({ name: "ligtas-ai#closing-slide-26", width: "fill", height: "fill" }, [
        T("LIGTAS-AI", 42, 54, 260, 34, 18, { bold: true, color: C.accentStrong }),
        T("Evidence or\nhonest refusal", 42, 160, 920, 210, 66, { bold: true, verticalAlignment: "bottom" }),
        S("rect", 42, 406, 92, 6, C.accentStrong),
        T("The AI contribution is testable: semantic retrieval, rank fusion, calibration, and abstention.", 42, 452, 1010, 46, 21, { bold: true }),
        T("Every ordinary answer is inspectable through exact source evidence.", 42, 510, 1010, 34, 19),
        T("The final conclusion follows the locked results - including negative findings.", 42, 554, 1010, 34, 19),
        S("rect", 42, 604, 1153, 46, C.accentSoft),
        T("DEMO  ->  answered + citation  ->  abstained  ->  safety_redirect  ->  offline health", 64, 615, 1110, 26, 17, { bold: true }),
        T("17", 1180, 670, 58, 22, 13, { alignment: "right", color: C.muted }),
      ]),
      { frame: { left: 0, top: 0, width: W, height: H }, baseUnit: 1 },
    );
    slide.speakerNotes.textFrame.setText([
      "Close by returning to the central principle: retrieve official evidence or disclose that the system cannot support an answer.",
      "The current artifact establishes a testable AI contribution and an inspectable response policy. The empirical conclusion still depends on the locked evaluation, including adverse or null findings.",
      "Transition to the fixed demonstration sequence: answered with citation inspection, abstained, safety redirect, and offline health information. Do not present the demo as a live emergency test.",
    ]);
    slide.speakerNotes.setVisible(true);
  }

  const inspect = await presentation.inspect({
    kind: "slide,textbox,shape,table,chart,notes,layout",
    maxChars: 200000,
  });
  await fs.writeFile(path.join(buildDir, "deck-inspect.ndjson"), inspect.ndjson, "utf8");

  for (const [index, slide] of presentation.slides.items.entries()) {
    const stem = `slide-${String(index + 1).padStart(2, "0")}`;
    const png = await presentation.export({ slide, format: "png", scale: 1 });
    await writeBlob(path.join(buildDir, `${stem}.png`), png);
    const layout = await slide.export({ format: "layout" });
    await fs.writeFile(path.join(buildDir, `${stem}.layout.json`), await layout.text(), "utf8");
  }

  const montage = await presentation.export({ format: "webp", montage: true, scale: 1 });
  await writeBlob(path.join(buildDir, "deck-montage.webp"), montage);

  const pptx = await PresentationFile.exportPptx(presentation);
  await pptx.save(outputPath);

  const summary = {
    outputPath,
    buildDir,
    slideCount: presentation.slides.items.length,
    notesSlides: presentation.slides.items.filter(
      (slide) => slide.speakerNotes.isVisible(),
    ).length,
    selectedCodexGridLayouts: ["01", "04", "08", "10", "11", "13", "14", "16", "17", "20", "26"],
    empiricalStatus: "PENDING locked evaluation; no result values fabricated",
  };
  await fs.writeFile(path.join(buildDir, "build-summary.json"), JSON.stringify(summary, null, 2), "utf8");
  process.stdout.write(`${JSON.stringify(summary, null, 2)}\n`);
}

build().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
