const $ = (id) => document.getElementById(id);

const FORM_FIELDS = [
  "platform",
  "target_bin",
  "timeline_name",
  "pacing",
  "script_text",
  "fusion_template",
  "subtitle_language",
  "subtitle_style",
  "title_text",
  "font",
  "color_hex",
  "dialogue_audio",
  "music_path",
  "sfx_path",
  "target_lufs",
  "music_bed_db",
  "cue_mode",
  "drx_grade",
  "render_preset",
  "render_name",
  "revision_notes",
];

const CHECK_FIELDS = ["snap_to_beat", "rebuild", "use_existing_transcript"];

let CLIENTS_MAP = {};
let CURRENT_SHOTS = [];

function log(msg) {
  $("output-log").textContent = typeof msg === "string" ? msg : JSON.stringify(msg, null, 2);
}

function setJobPill(status, text) {
  const pill = $("job-pill");
  if (!pill) return;
  pill.className = `job-pill ${status || ""}`;
  pill.textContent = text;
}

function renderShotsStrip() {
  const strip = $("shots-strip");
  if (!strip) return;
  strip.textContent = "";
  if (CURRENT_SHOTS.length === 0) {
    const empty = document.createElement("span");
    empty.style.fontSize = "11px";
    empty.style.color = "#9aa4b8";
    empty.textContent = "No manual shots added (will auto-assemble video clips from Target Bin).";
    strip.appendChild(empty);
    return;
  }
  CURRENT_SHOTS.forEach((s, idx) => {
    const pill = document.createElement("span");
    pill.className = "shot-pill";
    const lbl = document.createElement("span");
    lbl.textContent = `${idx + 1}. ${s.clip_name || s.name || "Clip"}`;
    const rm = document.createElement("button");
    rm.textContent = "×";
    rm.title = "Remove shot";
    rm.addEventListener("click", () => {
      CURRENT_SHOTS.splice(idx, 1);
      renderShotsStrip();
      updateJsonPreview();
    });
    pill.appendChild(lbl);
    pill.appendChild(rm);
    strip.appendChild(pill);
  });
}

function collectConfig() {
  const cfg = {
    name: $("project-select").value || "default-session",
    client_id: $("client-select").value || "",
    shots: CURRENT_SHOTS,
  };
  for (const id of FORM_FIELDS) {
    const el = $(id);
    if (!el) continue;
    if (id === "target_lufs" || id === "music_bed_db") {
      cfg[id] = el.value === "" ? -14 : Number(el.value);
    } else {
      cfg[id] = el.value;
    }
  }
  for (const id of CHECK_FIELDS) {
    if ($(id)) cfg[id] = Boolean($(id).checked);
  }
  return cfg;
}

function applyConfig(cfg) {
  if (cfg.client_id !== undefined && CLIENTS_MAP[cfg.client_id]) {
    $("client-select").value = cfg.client_id;
    renderClientSummary(CLIENTS_MAP[cfg.client_id]);
  }
  for (const id of FORM_FIELDS) {
    if (cfg[id] !== undefined && $(id)) {
      $(id).value = cfg[id];
    }
  }
  for (const id of CHECK_FIELDS) {
    if (cfg[id] !== undefined && $(id)) {
      $(id).checked = Boolean(cfg[id]);
    }
  }
  if (Array.isArray(cfg.shots)) {
    CURRENT_SHOTS = [...cfg.shots];
    renderShotsStrip();
  }
  updateJsonPreview();
}

function updateJsonPreview() {
  $("json_preview").value = JSON.stringify(collectConfig(), null, 2);
}

function fillSelect(selectEl, items, valueKey, labelKey, emptyLabel) {
  selectEl.innerHTML = "";
  if (emptyLabel) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = emptyLabel;
    selectEl.appendChild(opt);
  }
  for (const item of items) {
    const opt = document.createElement("option");
    opt.value = typeof item === "string" ? item : item[valueKey];
    opt.textContent = typeof item === "string" ? item : item[labelKey];
    selectEl.appendChild(opt);
  }
}

function renderClientSummary(profile) {
  const container = $("client-summary");
  container.textContent = "";
  if (!profile) {
    container.textContent = "Select a client brand to auto-load defaults.";
    return;
  }

  const rawColor = String(profile.brand_colors?.primary || "#FF8A16");
  const safeColor = /^#[0-9a-fA-F]{6}$/.test(rawColor) ? rawColor : "#FF8A16";
  const pr = profile.pacing_rules || {};
  const stats = profile.learned_stats || {};
  const prefs = profile.learned_preferences || [];

  const row1 = document.createElement("div");
  const swatch = document.createElement("span");
  swatch.className = "swatch";
  swatch.style.backgroundColor = safeColor;
  const nameEl = document.createElement("strong");
  nameEl.textContent = profile.client_name || profile.client_id || "Client";
  row1.appendChild(swatch);
  row1.appendChild(nameEl);

  const makeRow = (pairs) => {
    const div = document.createElement("div");
    pairs.forEach(([label, val], idx) => {
      if (idx > 0) div.appendChild(document.createTextNode(" · "));
      div.appendChild(document.createTextNode(`${label}: `));
      const strong = document.createElement("strong");
      strong.textContent = String(val ?? "—");
      div.appendChild(strong);
    });
    return div;
  };

  container.appendChild(row1);
  container.appendChild(makeRow([["Font", profile.primary_font], ["Aspect", profile.target_aspect_ratio]]));
  container.appendChild(makeRow([["DRX", profile.default_drx || "None"]]));
  container.appendChild(
    makeRow([
      ["Pacing", `${pr.avg_cut_sec || "—"}s (${pr.cuts_per_minute || "—"} cuts/m)`],
      ["SFX", pr.sfx_intensity || "—"],
    ])
  );
  container.appendChild(makeRow([["Learned runs", stats.samples_analyzed || 0], ["Rules", prefs.length]]));
}

function applyClientProfileDefaults(clientId) {
  const profile = CLIENTS_MAP[clientId];
  renderClientSummary(profile);
  if (!profile) return;

  if (profile.platform) $("platform").value = profile.platform;
  if (profile.render_preset) $("render_preset").value = profile.render_preset;
  if (profile.primary_font) $("font").value = profile.primary_font;
  if (profile.brand_colors?.primary) $("color_hex").value = profile.brand_colors.primary;
  if (profile.default_drx !== undefined) $("drx_grade").value = profile.default_drx || "";
  if (profile.default_comp_templates?.intro !== undefined) {
    $("fusion_template").value = profile.default_comp_templates.intro || "";
  }
  if (profile.default_comp_templates?.subtitle_style) {
    $("subtitle_style").value = profile.default_comp_templates.subtitle_style;
  }
  if (profile.subtitle_language) $("subtitle_language").value = profile.subtitle_language;
  if (profile.pacing_rules?.preset) $("pacing").value = profile.pacing_rules.preset;

  updateJsonPreview();
  log(`Loaded client brand defaults: ${profile.client_name}`);
}

async function refreshState() {
  const res = await fetch("/api/state");
  const data = await res.json();

  const r = data.resolve || {};
  $("resolve-dot").classList.toggle("online", Boolean(r.connected));
  $("resolve-status").textContent = r.connected ? `Connected (${r.page || "edit"})` : "Resolve Offline";
  $("live-project").textContent = r.project || "—";
  if (r.timeline) {
    $("live-timeline").textContent = r.timeline.name;
    $("live-format").textContent = `${r.timeline.width}x${r.timeline.height} @ ${r.timeline.fps}fps (${r.timeline.duration_seconds}s)`;
  } else {
    $("live-timeline").textContent = "—";
    $("live-format").textContent = "—";
  }

  const bins = (r.bins && r.bins.length ? r.bins : [{ name: "Master", clip_count: 0 }]).map((b) => ({
    value: b.name,
    label: `${b.name} (${b.clip_count} clips)`,
  }));
  fillSelect($("target_bin"), bins, "value", "label");

  const plats = Object.entries(data.presets.platforms).map(([k, v]) => ({ value: k, label: v.label }));
  fillSelect($("platform"), plats, "value", "label");

  const pacings = Object.entries(data.presets.pacing).map(([k, v]) => ({ value: k, label: v.label }));
  fillSelect($("pacing"), pacings, "value", "label");

  const renders = Object.entries(data.presets.renders).map(([k, v]) => ({ value: k, label: v.label }));
  fillSelect($("render_preset"), renders, "value", "label");

  fillSelect($("fusion_template"), data.comp_templates, "name", "name", "-- None --");
  fillSelect($("drx_grade"), data.drx_grades, "name", "name", "-- None --");
  fillSelect($("modal-client-drx"), data.drx_grades, "name", "name", "-- None --");

  CLIENTS_MAP = {};
  const clientOpts = (data.clients || []).map((c) => {
    CLIENTS_MAP[c.client_id] = c.profile;
    return { value: c.client_id, label: c.client_name };
  });
  const prevClient = $("client-select").value;
  fillSelect($("client-select"), clientOpts, "value", "label", "-- Select Client Brand --");
  if (prevClient && CLIENTS_MAP[prevClient]) {
    $("client-select").value = prevClient;
    renderClientSummary(CLIENTS_MAP[prevClient]);
  }

  const prevProj = $("project-select").value;
  fillSelect($("project-select"), data.projects, null, null, "-- Select Workspace --");
  if (prevProj && data.projects.includes(prevProj)) {
    $("project-select").value = prevProj;
  }
  updateJsonPreview();
}

async function createProject() {
  const name = $("new-project-name").value.trim();
  if (!name) return log("Enter a workspace name first.");
  const res = await fetch("/api/projects", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, client_id: $("client-select").value || null }),
  });
  const data = await res.json();
  if (!res.ok) return log(data);
  $("new-project-name").value = "";
  await refreshState();
  $("project-select").value = data.name;
  applyConfig(data.config);
  log(`Workspace ready: projects/${data.name}/edit-plan.json`);
}

async function loadSelectedProject() {
  const name = $("project-select").value;
  if (!name) return;
  const res = await fetch(`/api/projects/${encodeURIComponent(name)}`);
  const data = await res.json();
  if (res.ok) {
    applyConfig(data.config);
    await loadInspiration();
    log(`Loaded workspace: ${name}`);
  }
}

async function savePlan() {
  const name = $("project-select").value || "default-session";
  const cfg = collectConfig();
  const res = await fetch(`/api/projects/${encodeURIComponent(name)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cfg),
  });
  const data = await res.json();
  log(data);
}

async function createClientBrand() {
  const name = $("modal-client-name").value.trim();
  if (!name) return log("Client name is required.");
  const res = await fetch("/api/clients", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      client_name: name,
      primary_font: $("modal-client-font").value.trim() || "Inter",
      primary_color: $("modal-client-color").value,
      platform: $("modal-client-platform").value,
      subtitle_language: $("modal-client-lang").value,
      default_drx: $("modal-client-drx").value,
    }),
  });
  const data = await res.json();
  if (!res.ok) return log(data);
  $("client-modal").hidden = true;
  $("modal-client-name").value = "";
  await refreshState();
  $("client-select").value = data.profile.client_id;
  applyClientProfileDefaults(data.profile.client_id);
}

async function learnFromActiveTimeline() {
  const clientId = $("client-select").value;
  if (!clientId) return log("Select a Client Brand first before learning style.");
  log(`Analyzing active Resolve timeline for '${clientId}'...`);
  const res = await fetch(`/api/clients/${encodeURIComponent(clientId)}/learn`, { method: "POST" });
  const data = await res.json();
  if (!res.ok) return log(data);
  CLIENTS_MAP[clientId] = data.profile;
  renderClientSummary(data.profile);
  log(data);
}

async function backupTimeline() {
  log("Backing up active timeline...");
  const res = await fetch("/api/resolve/backup", { method: "POST" });
  const data = await res.json();
  log(data);
}

async function executeDirect() {
  log("Queueing Resolve job...");
  setJobPill("running", "Queueing...");
  const payload = {
    project_name: $("project-select").value || "default-session",
    run_assembly: $("chk-assembly").checked,
    run_fusion: $("chk-fusion").checked,
    run_grade: $("chk-grade").checked,
    run_render: $("chk-render").checked,
    start_render: $("chk-start-render").checked,
    backup_first: true,
    config: collectConfig(),
  };
  const res = await fetch("/api/resolve/execute", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const queued = await res.json();
  if (!res.ok) {
    log(queued);
    return;
  }
  if (!queued.job_id) {
    log(queued);
    await refreshState();
    return;
  }
  log(`Job ${queued.job_id} queued...`);
  for (let i = 0; i < 120; i++) {
    await new Promise((r) => setTimeout(r, 750));
    const jr = await fetch(`/api/jobs/${encodeURIComponent(queued.job_id)}`);
    const job = await jr.json();
    if (job.status === "completed" || job.status === "failed") {
      log(job);
      setJobPill(job.status, `${job.status.toUpperCase()} (${queued.job_id})`);
      await refreshState();
      return;
    }
    setJobPill("running", `${job.status}...`);
    log(`Job ${queued.job_id}: ${job.status}...`);
  }
}

async function copyLeanPrompt() {
  const cfg = collectConfig();
  const profile = CLIENTS_MAP[cfg.client_id];
  const lines = [
    `Use core/ modules (no one-off scripts).`,
    `Workspace: projects/${cfg.name}/edit-plan.json`,
  ];

  if (profile) {
    const pr = profile.pacing_rules || {};
    const topRules = (profile.learned_preferences || []).slice(0, 3).map((r) => `- ${r}`).join("\n");
    lines.push(
      `Client: ${profile.client_name} (${profile.client_id}) | Accent: ${profile.brand_colors?.primary || cfg.color_hex} | Font: ${profile.primary_font} | DRX: ${profile.default_drx || "none"}`,
      `Style DNA: ${pr.avg_cut_sec || 2.0}s avg cut (${pr.cuts_per_minute || 30} cuts/m), SFX=${pr.sfx_intensity || "medium"}, Hook=${pr.hook_style || "direct"}`
    );
    if (topRules) lines.push(`Client Rules:\n${topRules}`);
  }

  lines.push(
    `Brief: ${cfg.platform} | Bin=${cfg.target_bin} | Pacing=${cfg.pacing} | Lang=${cfg.subtitle_language} (${cfg.subtitle_style})`,
    cfg.fusion_template ? `Template: ${cfg.fusion_template} | Title="${cfg.title_text}"` : null,
    cfg.script_text ? `Script:\n${cfg.script_text.slice(0, 500)}` : null,
    cfg.revision_notes ? `Revisions:\n${cfg.revision_notes}` : null
  );

  const prompt = lines.filter(Boolean).join("\n");
  await navigator.clipboard.writeText(prompt);
  log("Copied lean client-aware prompt to clipboard:\n\n" + prompt);
}

function renderInspiration(data) {
  $("insp-notes").value = data.notes || "";
  $("insp-script-draft").value = data.script_draft || "";

  const gallery = $("insp-gallery");
  gallery.textContent = "";
  const projName = $("project-select").value || "default-session";
  for (const ref of data.refs || []) {
    const card = document.createElement("div");
    card.className = "insp-card";

    const img = document.createElement("img");
    img.src = `/api/projects/${encodeURIComponent(projName)}/inspiration/refs/${encodeURIComponent(ref.filename)}`;
    img.alt = ref.filename;

    const meta = document.createElement("div");
    meta.className = "insp-card-meta";
    const sw = document.createElement("span");
    sw.className = "swatch";
    const safeHex = /^#[0-9a-fA-F]{6}$/.test(String(ref.accent_hex || "")) ? ref.accent_hex : "#FF8A16";
    sw.style.backgroundColor = safeHex;
    const btn = document.createElement("button");
    btn.className = "btn btn-secondary";
    btn.style.padding = "2px 6px";
    btn.style.fontSize = "11px";
    btn.textContent = `Use ${safeHex}`;
    btn.addEventListener("click", () => {
      $("color_hex").value = safeHex;
      updateJsonPreview();
      log(`Applied reference color ${safeHex}`);
    });

    meta.appendChild(sw);
    meta.appendChild(btn);
    card.appendChild(img);
    card.appendChild(meta);
    gallery.appendChild(card);
  }

  const chatLog = $("director-chat-log");
  chatLog.textContent = "";
  const msgs = data.chat || [];
  if (msgs.length === 0) {
    const empty = document.createElement("div");
    empty.className = "chat-msg assistant";
    empty.textContent = "Drop reference pictures or paste a script idea, then tell me what vibe, pacing, or hook you want.";
    chatLog.appendChild(empty);
  }
  for (const m of msgs) {
    const div = document.createElement("div");
    div.className = `chat-msg ${m.role === "user" ? "user" : "assistant"}`;
    const txt = document.createElement("div");
    txt.textContent = m.text || "";
    div.appendChild(txt);
    if (m.role === "assistant" && m.suggested_config) {
      const applyBtn = document.createElement("button");
      applyBtn.className = "btn btn-primary chat-apply-btn";
      applyBtn.textContent = "Apply Suggestions to Project";
      applyBtn.addEventListener("click", () => {
        applyConfig(m.suggested_config);
        log("Applied Director suggestions into project fields.");
      });
      div.appendChild(applyBtn);
    }
    chatLog.appendChild(div);
  }
  chatLog.scrollTop = chatLog.scrollHeight;
}

async function loadInspiration() {
  const projName = $("project-select").value || "default-session";
  const res = await fetch(`/api/projects/${encodeURIComponent(projName)}/inspiration`);
  if (res.ok) renderInspiration(await res.json());
}

async function saveInspiration() {
  const projName = $("project-select").value || "default-session";
  const res = await fetch(`/api/projects/${encodeURIComponent(projName)}/inspiration`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      notes: $("insp-notes").value,
      script_draft: $("insp-script-draft").value,
    }),
  });
  if (res.ok) {
    renderInspiration(await res.json());
    log("Saved inspiration notes & picture script.");
  }
}

async function uploadInspirationFiles(files) {
  const projName = $("project-select").value || "default-session";
  for (const file of files) {
    const fd = new FormData();
    fd.append("file", file);
    const res = await fetch(`/api/projects/${encodeURIComponent(projName)}/inspiration/refs`, {
      method: "POST",
      body: fd,
    });
    if (!res.ok) {
      log(await res.json());
      return;
    }
  }
  await loadInspiration();
  log(`Uploaded ${files.length} reference image(s).`);
}

async function sendDirectorChat() {
  const input = $("director-chat-input");
  const msg = input.value.trim();
  if (!msg) return;
  input.value = "";
  const projName = $("project-select").value || "default-session";
  const res = await fetch(`/api/projects/${encodeURIComponent(projName)}/agent/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message: msg,
      client_id: $("client-select").value || null,
      current_config: collectConfig(),
    }),
  });
  const data = await res.json();
  if (!res.ok) {
    log(data);
    return;
  }
  await loadInspiration();
}

async function copyAntigravityHandoff() {
  const cfg = collectConfig();
  const inspRes = await fetch(`/api/projects/${encodeURIComponent(cfg.name)}/inspiration`);
  const insp = inspRes.ok ? await inspRes.json() : { refs: [], chat: [] };
  const refPaths = (insp.refs || []).map((r) => `- ${r.path || r.filename} (accent ${r.accent_hex})`).join("\n");
  const lastUser = [...(insp.chat || [])].reverse().find((m) => m.role === "user")?.text || "";
  const handoff = [
    `Antigravity Handoff | Workspace: projects/${cfg.name}/edit-plan.json`,
    cfg.client_id ? `Client: ${cfg.client_id}` : null,
    refPaths ? `Reference Pictures:\n${refPaths}` : null,
    $("insp-notes").value ? `Inspiration Notes: ${$("insp-notes").value}` : null,
    $("insp-script-draft").value ? `Picture Script:\n${$("insp-script-draft").value}` : null,
    lastUser ? `Latest Director Request: ${lastUser}` : null,
  ].filter(Boolean).join("\n\n");
  await navigator.clipboard.writeText(handoff);
  log("Copied Antigravity handoff (workspace + pictures + script) to clipboard:\n\n" + handoff);
}

async function loadBinClips() {
  const binName = $("target_bin").value || "Master";
  const res = await fetch(`/api/resolve/bin-clips?bin_name=${encodeURIComponent(binName)}`);
  const data = await res.json();
  const bar = $("bin-clips-bar");
  bar.textContent = "";
  if (!data.connected || !data.clips || data.clips.length === 0) {
    const note = document.createElement("span");
    note.style.fontSize = "11px";
    note.style.color = "#9aa4b8";
    note.textContent = data.connected ? `No clips in bin '${binName}'.` : "Resolve offline — open Resolve to pick bin clips.";
    bar.appendChild(note);
    return;
  }
  for (const c of data.clips) {
    const chip = document.createElement("button");
    chip.className = "clip-chip";
    chip.textContent = `+ ${c.name} (${c.fps || "?"}fps)`;
    chip.addEventListener("click", () => {
      CURRENT_SHOTS.push({ clip_name: c.name, source_start_sec: 0.0, source_end_sec: 2.0 });
      renderShotsStrip();
      updateJsonPreview();
    });
    bar.appendChild(chip);
  }
}

async function loadTranscript() {
  const projName = $("project-select").value || "default-session";
  const res = await fetch(`/api/projects/${encodeURIComponent(projName)}/transcript`);
  const data = await res.json();
  $("transcript_editor").value = JSON.stringify(data, null, 2);
  log(data.exists ? "Loaded transcript.json" : "No transcript.json yet — run ASR first.");
}

async function saveTranscript() {
  const projName = $("project-select").value || "default-session";
  try {
    const parsed = JSON.parse($("transcript_editor").value || "{}");
    const res = await fetch(`/api/projects/${encodeURIComponent(projName)}/transcript`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed),
    });
    log(await res.json());
  } catch (err) {
    log(`Invalid transcript JSON: ${err}`);
  }
}

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach((c) => c.classList.remove("active"));
    btn.classList.add("active");
    $(btn.dataset.tab).classList.add("active");
  });
});

for (const id of FORM_FIELDS) {
  if ($(id)) {
    $(id).addEventListener("input", updateJsonPreview);
    $(id).addEventListener("change", updateJsonPreview);
  }
}
for (const id of CHECK_FIELDS) {
  if ($(id)) $(id).addEventListener("change", updateJsonPreview);
}

$("client-select").addEventListener("change", (e) => applyClientProfileDefaults(e.target.value));
$("btn-new-client").addEventListener("click", () => { $("client-modal").hidden = false; });
$("btn-modal-cancel").addEventListener("click", () => { $("client-modal").hidden = true; });
$("btn-modal-save").addEventListener("click", createClientBrand);
$("btn-learn-style").addEventListener("click", learnFromActiveTimeline);
$("btn-refresh").addEventListener("click", refreshState);
$("btn-backup").addEventListener("click", backupTimeline);
$("btn-create-project").addEventListener("click", createProject);
$("project-select").addEventListener("change", loadSelectedProject);
$("btn-save-plan").addEventListener("click", savePlan);
$("btn-execute").addEventListener("click", executeDirect);
$("btn-execute-sidebar").addEventListener("click", executeDirect);
$("btn-load-bin-clips").addEventListener("click", loadBinClips);
$("btn-clear-shots").addEventListener("click", () => {
  CURRENT_SHOTS = [];
  renderShotsStrip();
  updateJsonPreview();
});
$("btn-load-transcript").addEventListener("click", loadTranscript);
$("btn-save-transcript").addEventListener("click", saveTranscript);
$("btn-copy-prompt").addEventListener("click", copyLeanPrompt);
$("btn-save-insp").addEventListener("click", saveInspiration);
$("btn-handoff-agent").addEventListener("click", copyAntigravityHandoff);
$("insp-file").addEventListener("change", (e) => {
  if (e.target.files && e.target.files.length) uploadInspirationFiles(e.target.files);
});
$("btn-director-send").addEventListener("click", sendDirectorChat);
$("director-chat-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") sendDirectorChat();
});

refreshState().then(loadInspiration);
