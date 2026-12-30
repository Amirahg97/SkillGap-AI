"use strict";
const byId = (id) => document.getElementById(id);
const setText = (id, value) => { byId(id).textContent = String(value); };
const addOptions = (select, values) => {
  values.forEach((item) => {
    const option = document.createElement("option");
    option.value = item.id;
    option.textContent = item.name;
    select.append(option);
  });
};

function renderChips(id, items, variant = "") {
  const parent = byId(id);
  parent.replaceChildren();
  if (items.length === 0) {
    const empty = document.createElement("span");
    empty.className = "empty";
    empty.textContent = "None";
    parent.append(empty);
    return;
  }
  for (const item of items) {
    const chip = document.createElement("span");
    chip.className = "chip " + variant;
    chip.textContent = item;
    parent.append(chip);
  }
}

function render() {
  const profile = SKILLGAP_DEMO.profiles.find((item) => item.id === byId("profile").value);
  const role = SKILLGAP_DEMO.roles.find((item) => item.id === byId("role").value);
  const result = SKILLGAP_DEMO.results[profile.id][role.id];
  setText("profile-desc", profile.description);
  renderChips("candidate-skills", profile.skills);
  renderChips("role-skills", role.required_skills);
  setText("result-heading", profile.name + " → " + role.name);
  const coverage = result.skill_coverage;
  setText("score", coverage + "%");
  byId("ring").style.background = `conic-gradient(var(--accent) ${coverage}%, #e3eae8 ${coverage}%)`;
  byId("bar-match").style.width = coverage + "%";
  setText("count", `${result.coverage_details.matched_required} of ${result.coverage_details.total_required} required skills listed`);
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
    li.textContent = "No priority gaps identified in this sample.";
    list.append(li);
  }
  for (const gap of result.priority_gaps) {
    const li = document.createElement("li");
    const priority = document.createElement("span");
    priority.className = "priority " + gap.priority.toLowerCase();
    priority.textContent = gap.priority;
    const description = document.createElement("div");
    const heading = document.createElement("strong");
    heading.textContent = gap.skill;
    const reason = document.createElement("p");
    reason.textContent = gap.reason;
    description.append(heading, reason);
    li.append(priority, description);
    list.append(li);
  }
}

addOptions(byId("profile"), SKILLGAP_DEMO.profiles);
addOptions(byId("role"), SKILLGAP_DEMO.roles);
byId("profile").addEventListener("change", render);
byId("role").addEventListener("change", render);
render();
