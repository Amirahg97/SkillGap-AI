"use strict";
const byId = (id) => document.getElementById(id);
const setText = (id, value) => { byId(id).textContent = String(value); };
let language = "ar";
const translate = (key) => LOCALES[language][key] ?? LOCALES.en[key] ?? key;
const format = (key, values) => translate(key).replace(/\{(\w+)\}/g, (_, name) => String(values[name]));
const addOptions = (select, values, prefix) => {
  const selected = select.value;
  select.replaceChildren();
  values.forEach((item) => {
    const option = document.createElement("option");
    option.value = item.id;
    option.textContent = translate(prefix + item.id);
    select.append(option);
  });
  if (values.some(item => item.id === selected)) select.value = selected;
};

function renderChips(id, items, variant = "") {
  const parent = byId(id);
  parent.replaceChildren();
  if (items.length === 0) {
    const empty = document.createElement("span");
    empty.className = "empty";
    empty.textContent = translate("none");
    parent.append(empty);
    return;
  }
  for (const item of items) {
    const chip = document.createElement("span");
    chip.className = "chip " + variant;
    chip.dir = "auto";
    chip.textContent = item;
    parent.append(chip);
  }
}

function renderTrace(result) {
  const body = byId("trace-body");
  body.replaceChildren();
  for (const item of result.match_trace) {
    const row = document.createElement("tr");
    const requirement = document.createElement("th");
    requirement.scope = "row";
    const label = document.createElement("bdi");
    label.textContent = item.requirement;
    const category = document.createElement("small");
    category.textContent = translate("category_" + item.category);
    requirement.append(label, category);
    const candidate = document.createElement("td");
    const candidateLabel = document.createElement("bdi");
    candidateLabel.textContent = item.candidate_skill ?? "—";
    candidate.append(candidateLabel);
    const method = document.createElement("td");
    method.textContent = translate("match_" + item.match_type);
    const status = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = "trace-status " + item.status;
    badge.textContent = translate("status_" + item.status);
    status.append(badge);
    row.append(requirement, candidate, method, status);
    body.append(row);
  }
}

function renderEvaluation() {
  const report = SKILLGAP_DEMO.evaluation;
  const baseline = Math.round(report.surface_baseline.recall * 100);
  const taxonomy = Math.round(report.taxonomy.recall * 100);
  setText("benchmark-baseline", baseline + "%");
  setText("benchmark-recall", taxonomy + "%");
  setText("benchmark-false-positive", report.taxonomy.fp);
  setText("benchmark-summary", format("benchmark_summary", {
    total: report.case_count, positive: report.positive_count, negative: report.negative_count
  }));
  setText("benchmark-negative", format("negative_cases", {count: report.negative_count}));
  byId("baseline-bar").style.width = baseline + "%";
  byId("taxonomy-bar").style.width = taxonomy + "%";
  const errors = byId("benchmark-errors");
  errors.replaceChildren();
  for (const error of report.taxonomy_errors) {
    const item = document.createElement("li");
    const candidate = document.createElement("bdi");
    const requirement = document.createElement("bdi");
    candidate.textContent = error.candidate;
    requirement.textContent = error.requirement;
    item.append(candidate, " ↔ ", requirement);
    errors.append(item);
  }
}

function renderGrounding() {
  const lab = SKILLGAP_DEMO.source_demo;
  const evaluation = lab.evaluation;
  setText("grounding-correct", evaluation.status_correct + "/" + evaluation.proposal_count);
  setText("grounding-case-count", format("grounding_case_count", {count: evaluation.case_count}));
  setText("grounding-spans", evaluation.span_integrity.passed + "/" + evaluation.span_integrity.total);
  setText("grounding-false-accepts", evaluation.false_accepts);
  setText("grounding-cv-text", lab.cv_text);
  setText("grounding-job-text", lab.job_text);
  setText("grounding-coverage", lab.report.skill_coverage + "%");
  const sources = [
    ["cv", lab.profile.skill_sources, lab.profile.grounding_summary],
    ["job", lab.requirements.requirement_sources, lab.requirements.grounding_summary]
  ];
  for (const [kind, records, summary] of sources) {
    const list = byId("grounding-" + kind + "-list");
    list.replaceChildren();
    for (const [skill, record] of Object.entries(records)) {
      const item = document.createElement("li");
      const heading = document.createElement("div");
      heading.className = "grounding-item-heading";
      const name = document.createElement("strong");
      name.dir = "auto";
      name.textContent = skill;
      const badge = document.createElement("span");
      badge.className = "trace-status " + record.status;
      badge.textContent = translate("grounding_" + record.status);
      heading.append(name, badge);
      const quote = document.createElement("blockquote");
      quote.dir = "auto";
      quote.textContent = record.quote;
      item.append(heading, quote);
      if (record.category_source && record.category_source.quote !== record.quote) {
        const context = document.createElement("small");
        context.dir = "auto";
        context.textContent = record.category_source.quote;
        item.append(context);
      }
      list.append(item);
    }
    setText("grounding-" + kind + "-excluded", format("grounding_excluded", {
      excluded: summary.excluded_count, total: summary.proposed_count
    }));
  }
  const errors = byId("grounding-errors");
  errors.replaceChildren();
  for (const record of evaluation.errors) {
    const li = document.createElement("li");
    li.textContent = format("grounding_error", {skill: record.skill,
      expected: translate("grounding_" + (record.expected === "excluded" ? "excluded_status" : record.expected)),
      predicted: translate("grounding_" + (record.predicted === "excluded" ? "excluded_status" : record.predicted))});
    errors.append(li);
  }
}

function renderDevelopment(result) {
  const related = byId("related-list");
  related.replaceChildren();
  for (const entry of result.semantic_suggestions) {
    const li = document.createElement("li");
    const title = document.createElement("strong");
    title.dir = "auto";
    title.textContent = entry.requirement;
    li.append(title);
    if (!entry.suggestions.length) {
      const p = document.createElement("p");
      p.className = "subtext";
      p.textContent = translate("related_none");
      li.append(p);
    }
    for (const suggestion of entry.suggestions) {
      const row = document.createElement("p");
      row.className = "related-row";
      const skill = document.createElement("bdi");
      skill.textContent = suggestion.candidate_skill;
      const score = document.createElement("span");
      score.dir = "ltr";
      score.textContent = suggestion.similarity.toFixed(3);
      const evidence = document.createElement("small");
      evidence.textContent = translate(suggestion.evidence_present ? "status_evidence_present" : "status_listed_only");
      row.append(skill, score, evidence);
      li.append(row);
    }
    related.append(li);
  }
  if (!result.semantic_suggestions.length) {
    const li = document.createElement("li");
    li.textContent = translate("no_required_gaps");
    related.append(li);
  }
  const evaluation = SKILLGAP_DEMO.retrieval_evaluation;
  setText("retrieval-evaluation", format("retrieval_evaluation", {
    count: evaluation.query_count, recall: Math.round(evaluation.recall_at_3 * 100), mrr: evaluation.mrr
  }));
  const roadmap = byId("roadmap-list");
  roadmap.replaceChildren();
  for (const step of result.learning_roadmap) {
    const li = document.createElement("li");
    const heading = document.createElement("div");
    heading.className = "grounding-item-heading";
    const title = document.createElement("strong");
    title.dir = "auto";
    title.textContent = step.skill;
    const badge = document.createElement("span");
    badge.className = "priority " + step.priority.toLowerCase();
    badge.textContent = translate(step.priority);
    heading.append(title, badge);
    const task = document.createElement("p");
    task.textContent = step["task_" + language];
    const deliverable = document.createElement("small");
    deliverable.textContent = translate("deliverable") + ": " + step["deliverable_" + language];
    li.append(heading, task, deliverable);
    roadmap.append(li);
  }
  if (!result.learning_roadmap.length) {
    const li = document.createElement("li");
    li.textContent = translate("no_gaps");
    roadmap.append(li);
  }
}

function render() {
  const profile = SKILLGAP_DEMO.profiles.find((item) => item.id === byId("profile").value);
  const role = SKILLGAP_DEMO.roles.find((item) => item.id === byId("role").value);
  const result = SKILLGAP_DEMO.results[profile.id][role.id];
  setText("profile-desc", translate("description_" + profile.id));
  renderChips("candidate-skills", profile.skills);
  renderChips("role-skills", role.required_skills);
  setText("result-heading", format("result", {profile: translate("profile_" + profile.id), role: translate("role_" + role.id)}));
  setText("evidence-score", result.evidence_coverage + "%");
  byId("evidence-bar").style.width = result.evidence_coverage + "%";
  setText("evidence-count", format("evidence_count", {
    supported: result.evidence_coverage_details.supported_required,
    total: result.evidence_coverage_details.total_required
  }));
  renderTrace(result);
  renderDevelopment(result);
  renderEvaluation();
  renderGrounding();
  const coverage = result.skill_coverage;
  setText("score", coverage + "%");
  byId("ring").style.background = `conic-gradient(var(--accent) ${coverage}%, #e3eae8 ${coverage}%)`;
  byId("bar-match").style.width = coverage + "%";
  setText("count", format("count", {matched: result.coverage_details.matched_required, total: result.coverage_details.total_required}));
  setText("matched-num", result.matching_required_skills.length);
  setText("missing-num", result.missing_required_skills.length);
  setText("evidence-num", result.unsupported_required_skills.length);
  renderChips("matched-list", result.matching_required_skills, "match");
  renderChips("missing-list", result.missing_required_skills, "missing");
  renderChips("evidence-list", result.unsupported_required_skills, "evidence");
  setText("preferred-matched-num", result.matching_preferred_skills.length);
  setText("preferred-missing-num", result.missing_preferred_skills.length);
  renderChips("preferred-matched", result.matching_preferred_skills, "match");
  renderChips("preferred-missing", result.missing_preferred_skills, "missing");
  const list = byId("priority-list");
  list.replaceChildren();
  if (!result.priority_gaps.length) {
    const li = document.createElement("li");
    li.textContent = translate("no_gaps");
    li.className = "no-gaps";
    list.append(li);
  }
  for (const gap of result.priority_gaps) {
    const li = document.createElement("li");
    const priority = document.createElement("span");
    priority.className = "priority " + gap.priority.toLowerCase();
    priority.textContent = translate(gap.priority);
    const description = document.createElement("div");
    const heading = document.createElement("strong");
    heading.dir = "auto";
    heading.textContent = gap.skill;
    const reason = document.createElement("p");
    reason.textContent = language === "ar" ? translate("reason_" + gap.priority) : gap.reason;
    description.append(heading, reason);
    li.append(priority, description);
    list.append(li);
  }
}

function applyLanguage(nextLanguage, remember = true) {
  language = nextLanguage === "en" ? "en" : "ar";
  document.documentElement.lang = language;
  document.documentElement.dir = language === "ar" ? "rtl" : "ltr";
  document.title = translate("title");
  document.querySelector('meta[name="description"]').content = translate("meta");
  document.querySelector(".language-switch").setAttribute("aria-label", translate("language_label"));
  document.querySelectorAll("[data-i18n]").forEach(node => {
    node.textContent = translate(node.dataset.i18n);
  });
  byId("language-ar").setAttribute("aria-pressed", String(language === "ar"));
  byId("language-en").setAttribute("aria-pressed", String(language === "en"));
  addOptions(byId("profile"), SKILLGAP_DEMO.profiles, "profile_");
  addOptions(byId("role"), SKILLGAP_DEMO.roles, "role_");
  if (remember) {
    try { localStorage.setItem("skillgap-language", language); } catch (error) { /* Optional preference only. */ }
  }
  render();
}

byId("language-ar").addEventListener("click", () => applyLanguage("ar"));
byId("language-en").addEventListener("click", () => applyLanguage("en"));
byId("profile").addEventListener("change", render);
byId("role").addEventListener("change", render);
let initialLanguage = "ar";
try {
  const saved = localStorage.getItem("skillgap-language");
  if (saved === "ar" || saved === "en") initialLanguage = saved;
} catch (error) { /* If storage is unavailable, Arabic remains the default. */ }
applyLanguage(initialLanguage, false);
