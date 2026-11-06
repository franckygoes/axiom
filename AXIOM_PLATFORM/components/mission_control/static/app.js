"use strict";

const token = document.querySelector('meta[name="axiom-session-token"]').content;
const missionBox = document.getElementById("mission-json");
const caseBox = document.getElementById("case-json");
const runList = document.getElementById("run-list");
const detail = document.getElementById("run-detail");
const notice = document.getElementById("notice");
let selectedRun = null;

function showNotice(message, isError = false) {
  notice.textContent = message;
  notice.className = `notice visible${isError ? " error" : ""}`;
  window.setTimeout(() => { notice.className = "notice"; }, 4500);
}

async function api(path, options = {}) {
  const headers = { Accept: "application/json", ...(options.headers || {}) };
  if (options.method === "POST") {
    headers["Content-Type"] = "application/json";
    headers["X-AXIOM-Token"] = token;
  }
  const response = await fetch(path, { ...options, headers });
  const body = await response.json();
  if (!response.ok) {
    throw new Error(body.error?.message || `Erreur ${response.status}`);
  }
  return body;
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function badge(text, kind = "") {
  return el("span", `badge ${kind}`, text);
}

async function loadExample() {
  const data = await api("/api/example");
  missionBox.value = JSON.stringify(data.mission, null, 2);
  caseBox.value = JSON.stringify(data.case_file, null, 2);
  showNotice("Exemple local chargé.");
}

async function refreshRuns() {
  const data = await api("/api/runs");
  runList.replaceChildren();
  if (!data.runs.length) {
    runList.append(el("p", "hint", "Aucune mission persistée."));
    return;
  }
  data.runs.forEach((run) => {
    const card = el("button", `run-card${run.run_id === selectedRun ? " selected" : ""}`);
    card.type = "button";
    card.append(el("div", "run-id", run.run_id));
    const badges = el("div", "badges");
    badges.append(
      badge(run.status, run.status === "COMPLETED" ? "pass" : run.status === "INVALID" ? "error" : "wait"),
      badge(run.stage),
      badge(run.integrity || "FAIL", run.integrity === "PASS" ? "pass" : "error")
    );
    card.append(badges);
    card.addEventListener("click", () => inspectRun(run.run_id));
    runList.append(card);
  });
}

function metric(label, value) {
  const box = el("div", "metric");
  box.append(el("span", "", label), el("strong", "", String(value ?? "—")));
  return box;
}

function section(title, rows) {
  const box = el("div", "section");
  box.append(el("h3", "", title));
  rows.forEach(([label, value]) => box.append(el("p", "", `${label} : ${value ?? "—"}`)));
  return box;
}

async function showArtifact(runId, name) {
  const data = await api(`/api/runs/${runId}/artifacts/${name}`);
  let output = detail.querySelector("pre");
  if (!output) {
    output = el("pre");
    detail.append(output);
  }
  output.textContent = JSON.stringify(data, null, 2);
}

async function inspectRun(runId) {
  selectedRun = runId;
  const run = await api(`/api/runs/${runId}`);
  detail.className = "";
  detail.replaceChildren();
  const metrics = el("div", "metric-grid");
  metrics.append(
    metric("État", run.status),
    metric("Étape", run.stage),
    metric("Intégrité", run.integrity),
    metric("Événements", run.event_count)
  );
  detail.append(metrics);
  if (run.planner) {
    detail.append(section("AXIOM ELITE & Prompty", [
      ["ELITE", run.planner.elite_status],
      ["Planificateur", run.planner.status],
      ["Agents", run.planner.agents.join(" → ")],
      ["Plan", run.planner.plan_id]
    ]));
  }
  if (run.human_approval) {
    detail.append(section("Approbation humaine", [
      ["Réviseur", run.human_approval.reviewer_id],
      ["Motif", run.human_approval.rationale],
      ["Plan lié", run.human_approval.plan_id]
    ]));
  }
  if (run.hive) {
    detail.append(section("Ruche", [
      ["État", run.hive.status],
      ["Décision", run.hive.decision],
      ["Messages", run.hive.message_count],
      ["Chaîne vérifiée", run.hive.message_chain_verified]
    ]));
  }
  if (run.final) {
    detail.append(section("Gouvernance finale", [
      ["Plateforme", run.final.platform_status],
      ["Décision", run.final.governance_decision],
      ["Plan lié", run.final.hive_plan_bound]
    ]));
  }
  if (run.actions.can_approve) {
    const approval = el("div", "section approval-grid");
    approval.append(el("h3", "", "Porte humaine"));
    const reviewer = el("input");
    reviewer.placeholder = "Identifiant du réviseur";
    const rationale = el("input");
    rationale.placeholder = "Motif explicite de l’approbation";
    const button = el("button", "button primary", "Approuver le plan et exécuter la Ruche");
    button.type = "button";
    button.addEventListener("click", async () => {
      try {
        await api(`/api/runs/${runId}/approve`, {
          method: "POST",
          body: JSON.stringify({ reviewer_id: reviewer.value, rationale: rationale.value })
        });
        showNotice("Plan approuvé. La Ruche a été exécutée puis interrompue avant la décision finale.");
        await inspectRun(runId); await refreshRuns();
      } catch (error) { showNotice(error.message, true); }
    });
    approval.append(reviewer, rationale, button);
    detail.append(approval);
  }
  if (run.actions.can_resume) {
    const finalBox = el("div", "section");
    finalBox.append(el("h3", "", "Décision finale"));
    const button = el("button", "button primary", "Soumettre le résultat à la gouvernance");
    button.type = "button";
    button.addEventListener("click", async () => {
      try {
        await api(`/api/runs/${runId}/resume`, { method: "POST", body: "{}" });
        showNotice("Mission terminée et décision finale persistée.");
        await inspectRun(runId); await refreshRuns();
      } catch (error) { showNotice(error.message, true); }
    });
    finalBox.append(button);
    detail.append(finalBox);
  }
  const artifacts = el("div", "section");
  artifacts.append(el("h3", "", "Artefacts vérifiés"));
  const row = el("div", "artifact-row");
  run.available_artifacts.forEach((name) => {
    const button = el("button", "button secondary", name);
    button.type = "button";
    button.addEventListener("click", () => showArtifact(runId, name).catch((error) => showNotice(error.message, true)));
    row.append(button);
  });
  artifacts.append(row);
  detail.append(artifacts);
  await refreshRuns();
}

document.getElementById("load-example").addEventListener("click", () => loadExample().catch((e) => showNotice(e.message, true)));
document.getElementById("refresh-runs").addEventListener("click", () => refreshRuns().catch((e) => showNotice(e.message, true)));
document.getElementById("start-run").addEventListener("click", async () => {
  try {
    const mission = JSON.parse(missionBox.value);
    const caseFile = JSON.parse(caseBox.value);
    const run = await api("/api/runs", {
      method: "POST",
      body: JSON.stringify({ mission, case_file: caseFile })
    });
    showNotice("Mission évaluée et interrompue avant la Ruche.");
    await inspectRun(run.run_id);
  } catch (error) { showNotice(error.message, true); }
});

Promise.all([loadExample(), refreshRuns()]).catch((error) => showNotice(error.message, true));
