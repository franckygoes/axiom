"use strict";

const token = document.querySelector('meta[name="axiom-session-token"]').content;
const modelSelect = document.getElementById("model-select");
const missionText = document.getElementById("mission-text");
const missionBox = document.getElementById("mission-json");
const caseBox = document.getElementById("case-json");
const intakeStatus = document.getElementById("intake-status");
const startButton = document.getElementById("start-run");
const runList = document.getElementById("run-list");
const detail = document.getElementById("run-detail");
const notice = document.getElementById("notice");
let selectedRun = null;
let analyzedInput = null;

function showNotice(message, isError = false) {
  notice.textContent = message;
  notice.className = `notice visible${isError ? " error" : ""}`;
  window.setTimeout(() => { notice.className = "notice"; }, 5000);
}

async function api(path, options = {}) {
  const headers = { Accept: "application/json", ...(options.headers || {}) };
  if (options.method === "POST") {
    headers["Content-Type"] = "application/json";
    headers["X-AXIOM-Token"] = token;
  }
  const response = await fetch(path, { ...options, headers });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error?.message || `Erreur ${response.status}`);
  return body;
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function badge(text, kind = "") { return el("span", `badge ${kind}`, text); }

function shortDigest(value) {
  if (!value || typeof value !== "string") return "—";
  return value.length > 28 ? `${value.slice(0, 15)}…${value.slice(-10)}` : value;
}

function proofValue(value) {
  const code = el("code", "proof-value", shortDigest(value));
  code.title = value || "";
  return code;
}

function metric(label, value) {
  const box = el("div", "metric");
  box.append(el("span", "", label), el("strong", "", String(value ?? "—")));
  return box;
}

function section(title, rows, className = "") {
  const box = el("section", `section ${className}`.trim());
  box.append(el("h3", "", title));
  rows.forEach(([label, value]) => {
    const row = el("div", "detail-row");
    row.append(el("span", "row-label", label));
    if (value instanceof Node) row.append(value);
    else row.append(el("span", "row-value", String(value ?? "—")));
    box.append(row);
  });
  return box;
}

function groupTitle(kicker, title) {
  const heading = el("div", "group-heading");
  heading.append(el("p", "step", kicker), el("h3", "", title));
  return heading;
}

function invalidateIntake() {
  analyzedInput = null;
  startButton.disabled = true;
  intakeStatus.textContent = "La mission doit d’abord être normalisée et inspectée.";
}

async function loadModels() {
  const data = await api("/api/models");
  modelSelect.replaceChildren();
  data.models.forEach((model) => {
    const option = el("option", "", `${model.label} · ${model.version}`);
    option.value = model.model_id;
    modelSelect.append(option);
  });
  if (!data.models.length) {
    const option = el("option", "", "Aucun modèle dédié disponible");
    option.value = "";
    modelSelect.append(option);
    modelSelect.disabled = true;
  }
}

async function analyzeMission() {
  const input = { text: missionText.value, model_id: modelSelect.value };
  const data = await api("/api/intake", { method: "POST", body: JSON.stringify(input) });
  if (data.status !== "READY") {
    analyzedInput = null;
    startButton.disabled = true;
    missionBox.value = "";
    caseBox.value = "";
    const message = (data.questions || []).join(" ") || data.error?.message || "Mission non admissible.";
    intakeStatus.textContent = `${data.status} · ${message}`;
    showNotice(message, data.status === "BLOCKED");
    return;
  }
  missionBox.value = JSON.stringify(data.mission, null, 2);
  caseBox.value = JSON.stringify(data.case_file, null, 2);
  analyzedInput = input;
  startButton.disabled = false;
  intakeStatus.textContent = `READY · ${data.model_id} · ${shortDigest(data.normalization_digest)}`;
  showNotice("Mission normalisée. Inspectez le contrat avant transmission au runtime.");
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

async function showArtifact(runId, name) {
  const data = await api(`/api/runs/${runId}/artifacts/${name}`);
  let output = detail.querySelector("pre.artifact-preview");
  if (!output) {
    output = el("pre", "artifact-preview");
    detail.append(output);
  }
  output.textContent = JSON.stringify(data, null, 2);
  output.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function dossierSection(run) {
  const dossier = run.dossier;
  const box = section("Dossier de mission", [
    ["Mission", dossier.mission_id], ["Profil fermé", dossier.mission_profile],
    ["Dossier", dossier.case_id], ["Objectif", dossier.objective],
    ["Pièces", `${dossier.signal_count} signaux · ${dossier.hypothesis_count} hypothèses`],
    ["Sources", dossier.source_ids.join(", ") || "Aucune"],
    ["Empreinte mission", proofValue(dossier.mission_digest)],
    ["Empreinte dossier", proofValue(dossier.case_digest)]
  ], "accent-section");
  if (dossier.constraints.length) {
    const constraints = el("ul", "compact-list");
    dossier.constraints.forEach((item) => constraints.append(el("li", "", `${item.id} · ${item.text}`)));
    box.append(el("h4", "", "Contraintes déclarées"), constraints);
  }
  return box;
}

function proofSection(run) {
  const box = section("Chaîne de preuve authentifiée", [
    ["État", proofValue(run.proofs.state_digest)], ["Manifeste", proofValue(run.proofs.manifest_digest)],
    ["Journal", proofValue(run.proofs.audit_digest)], ["Pointe du journal", proofValue(run.proofs.event_tip)]
  ]);
  const grid = el("div", "proof-grid");
  run.proofs.artifacts.forEach((item) => {
    const card = el("div", "proof-card");
    card.append(el("strong", "", item.name), proofValue(item.sha256));
    grid.append(card);
  });
  box.append(grid);
  return box;
}

function timelineSection(run) {
  const box = el("section", "section");
  box.append(el("h3", "", "Portes et journal authentifié"));
  const timeline = el("ol", "timeline");
  run.timeline.forEach((event) => {
    const item = el("li", "timeline-item");
    const head = el("div", "timeline-head");
    head.append(
      badge(String(event.sequence), "sequence"), el("strong", "", event.event_type),
      badge(event.status, event.status === "COMPLETED" ? "pass" : event.status === "INTERRUPTED" ? "wait" : "")
    );
    item.append(head, el("p", "", `${event.stage} · ${event.timestamp_utc}`), proofValue(event.event_digest));
    timeline.append(item);
  });
  box.append(timeline);
  return box;
}

function agentsSection(run) {
  const box = el("section", "section");
  box.append(el("h3", "", "Agents façonnés et audits"));
  const grid = el("div", "agent-grid");
  (run.agents || []).forEach((agent) => {
    const card = el("div", "agent-card");
    card.append(
      el("strong", "", agent.agent_id), badge(agent.status, agent.status === "COMPLETED" ? "pass" : "wait"),
      el("p", "", `${agent.audit_event_count} événements · chaîne ${agent.audit_chain_verified ? "vérifiée" : "non vérifiée"}`),
      proofValue(agent.blueprint_digest)
    );
    grid.append(card);
  });
  box.append(grid);
  return box;
}

function messagesSection(run) {
  const box = el("section", "section");
  box.append(el("h3", "", "Messages directs de la Ruche"));
  const list = el("div", "message-list");
  (run.messages || []).forEach((message) => {
    const card = el("div", "message-card");
    const route = el("div", "message-route");
    route.append(el("strong", "", message.sender), el("span", "arrow", "→"), el("strong", "", message.recipient));
    card.append(
      route, el("p", "", `${message.message_id} · ${message.message_type}`),
      proofValue(message.message_hash), proofValue(message.payload_digest)
    );
    list.append(card);
  });
  box.append(list);
  return box;
}

function antiReplaySection(run) {
  const proof = run.anti_replay;
  const attested = proof.final_attestation_available;
  const box = section("Preuve anti-rejeu", [
    ["Plan exécuté", `${proof.plan_event_count} fois`], ["Ruche exécutée", `${proof.hive_event_count} fois`],
    ["Reprises journalisées", proof.resume_event_count],
    ["Aucune réexécution d’étape", proof.no_completed_stage_reexecution ? "PASS" : "FAIL"],
    ["Attestation finale", attested ? "DISPONIBLE" : "EN ATTENTE"],
    ["Reprise sans réexécution d’agent", attested ? (proof.resumed_without_agent_reexecution ? "PASS" : "FAIL") : "EN ATTENTE"]
  ], "anti-replay");
  box.prepend(badge(attested ? "ATTESTÉ" : "PROVISOIRE", attested ? "pass" : "wait"));
  return box;
}

function recoveryAction(run) {
  const box = el("section", "section recovery-box");
  box.append(el("h3", "", "Checkpoint actif détecté"));
  box.append(el("p", "warning", "Utilisez cette action uniquement après avoir confirmé que le processus d’origine est terminé."));
  const label = el("label", "confirmation");
  const checkbox = el("input"); checkbox.type = "checkbox";
  label.append(checkbox, el("span", "", "Je confirme l’arrêt du processus d’origine."));
  const button = el("button", "button danger", "Adopter ce checkpoint sans rejouer les agents");
  button.type = "button"; button.disabled = true;
  checkbox.addEventListener("change", () => { button.disabled = !checkbox.checked; });
  button.addEventListener("click", async () => {
    try {
      await api(`/api/runs/${run.run_id}/recover`, {
        method: "POST",
        body: JSON.stringify({ expected_stage: run.stage, expected_event_tip: run.proofs.event_tip, termination_confirmed: checkbox.checked })
      });
      showNotice("Checkpoint adopté et interruption authentifiée. La prochaine porte reste explicite.");
      await inspectRun(run.run_id); await refreshRuns();
    } catch (error) { showNotice(error.message, true); }
  });
  box.append(label, button);
  return box;
}

function approvalAction(run) {
  const approval = el("section", "section approval-grid");
  approval.append(el("h3", "", "Porte humaine · autoriser la Ruche"));
  const reviewer = el("input"); reviewer.placeholder = "Identifiant réel du réviseur";
  const rationale = el("input"); rationale.placeholder = "Motif explicite lié au plan exact";
  const button = el("button", "button primary", "Approuver ce plan et exécuter la Ruche");
  button.type = "button";
  button.addEventListener("click", async () => {
    try {
      await api(`/api/runs/${run.run_id}/approve`, {
        method: "POST", body: JSON.stringify({ reviewer_id: reviewer.value, rationale: rationale.value })
      });
      showNotice("Plan approuvé. La Ruche a été exécutée puis arrêtée avant la gouvernance.");
      await inspectRun(run.run_id); await refreshRuns();
    } catch (error) { showNotice(error.message, true); }
  });
  approval.append(reviewer, rationale, button);
  return approval;
}

function resumeAction(run) {
  const box = el("section", "section");
  box.append(el("h3", "", "Porte finale · gouvernance"));
  const button = el("button", "button primary", "Soumettre le résultat à la gouvernance");
  button.type = "button";
  button.addEventListener("click", async () => {
    try {
      await api(`/api/runs/${run.run_id}/resume`, { method: "POST", body: "{}" });
      showNotice("Mission terminée. La décision et la preuve anti-rejeu sont persistées.");
      await inspectRun(run.run_id); await refreshRuns();
    } catch (error) { showNotice(error.message, true); }
  });
  box.append(button);
  return box;
}

function artifactSection(run) {
  const box = el("section", "section");
  const heading = el("div", "section-title-row");
  heading.append(el("h3", "", "Artefacts et paquet de preuves"));
  const exportButton = el("a", "button export", "Exporter la preuve vérifiée");
  exportButton.href = `/api/runs/${run.run_id}/export`;
  exportButton.download = `${run.run_id}-proof-bundle.json`;
  heading.append(exportButton); box.append(heading);
  const row = el("div", "artifact-row");
  run.available_artifacts.forEach((name) => {
    const button = el("button", "button secondary", name); button.type = "button";
    button.addEventListener("click", () => showArtifact(run.run_id, name).catch((error) => showNotice(error.message, true)));
    row.append(button);
  });
  box.append(row);
  return box;
}

async function inspectRun(runId) {
  selectedRun = runId;
  const run = await api(`/api/runs/${runId}`);
  detail.className = ""; detail.replaceChildren();
  const header = el("div", "run-detail-header");
  header.append(groupTitle("MISSION AUTHENTIFIÉE", run.run_id)); detail.append(header);
  const metrics = el("div", "metric-grid");
  metrics.append(
    metric("État", run.status), metric("Étape", run.stage),
    metric("Intégrité", run.integrity), metric("Événements", run.event_count)
  );
  detail.append(metrics, dossierSection(run), proofSection(run));
  if (run.intake) detail.append(section("Intention normalisée", [
    ["Modèle dédié", run.intake.model_id], ["État", run.intake.status],
    ["Demande", proofValue(run.intake.request_digest)],
    ["Normalisation", proofValue(run.intake.normalization_digest)]
  ], "accent-section"));
  if (run.planner) detail.append(section("AXIOM ELITE & Prompty", [
    ["ELITE", run.planner.elite_status], ["Planificateur", run.planner.status],
    ["Agents", run.planner.agents.join(" → ")], ["Plan", run.planner.plan_id]
  ]));
  if (run.human_approval) detail.append(section("Approbation humaine persistée", [
    ["Réviseur", run.human_approval.reviewer_id], ["Motif", run.human_approval.rationale],
    ["Plan lié", run.human_approval.plan_id]
  ], "approved"));
  if (run.hive) {
    detail.append(section("Ruche", [
      ["État", run.hive.status], ["Décision", run.hive.decision],
      ["Messages", run.hive.message_count], ["Chaîne vérifiée", run.hive.message_chain_verified ? "PASS" : "FAIL"]
    ]));
    detail.append(agentsSection(run), messagesSection(run));
  }
  detail.append(timelineSection(run), antiReplaySection(run));
  if (run.final) detail.append(section("Gouvernance finale", [
    ["Plateforme", run.final.platform_status], ["Décision", run.final.governance_decision],
    ["Plan lié", run.final.hive_plan_bound ? "PASS" : "FAIL"]
  ], "final-decision"));
  if (run.actions.can_recover) detail.append(recoveryAction(run));
  if (run.actions.can_approve) detail.append(approvalAction(run));
  if (run.actions.can_resume) detail.append(resumeAction(run));
  detail.append(artifactSection(run));
  await refreshRuns();
}

document.getElementById("refresh-runs").addEventListener("click", () => refreshRuns().catch((e) => showNotice(e.message, true)));
document.getElementById("analyze-mission").addEventListener("click", () => analyzeMission().catch((e) => showNotice(e.message, true)));
missionText.addEventListener("input", invalidateIntake);
modelSelect.addEventListener("change", invalidateIntake);
startButton.addEventListener("click", async () => {
  try {
    if (!analyzedInput) throw new Error("Analysez de nouveau la mission avant transmission.");
    const run = await api("/api/runs/from-text", { method: "POST", body: JSON.stringify(analyzedInput) });
    showNotice("Mission transmise au runtime AXIOM et interrompue devant la porte humaine.");
    await inspectRun(run.run_id);
  } catch (error) { showNotice(error.message, true); }
});

Promise.all([loadModels(), refreshRuns()]).catch((error) => showNotice(error.message, true));
