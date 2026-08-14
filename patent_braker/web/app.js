"use strict";

const CSRF = document.querySelector('meta[name="csrf-token"]').content;
const APP_VERSION = document.querySelector('meta[name="application-version"]').content;
const app = document.getElementById("app");
const toastRoot = document.getElementById("toast-root");
const modalRoot = document.getElementById("modal-root");

const ui = {
  status: null,
  settings: null,
  recent: [],
  caseId: "",
  caseData: null,
  view: "map",
  homeMode: "patent",
  mapLevel: "granular",
  leverSearch: { granular: "", broad: "" },
  selectedLeverIds: new Set(),
  selectedAssemblyCandidateIds: new Set(),
  jobs: new Map(),
  jobCallbacks: new Map(),
  pollingJobIds: new Set(),
  jobsOpen: false,
  lastModalFocus: null,
  rendering: false,
};

function node(tag, attrs = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class" || key === "className") element.className = value;
    else if (key === "text") element.textContent = String(value);
    else if (key === "checked") element.checked = Boolean(value);
    else if (key === "selected") element.selected = Boolean(value);
    else if (key === "value") element.value = String(value);
    else if (key === "disabled") element.disabled = Boolean(value);
    else if (key === "dataset") Object.assign(element.dataset, value);
    else if (key === "style" && typeof value === "object") Object.assign(element.style, value);
    else if (key.startsWith("on") && typeof value === "function") element.addEventListener(key.slice(2).toLowerCase(), value);
    else element.setAttribute(key, String(value));
  }
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    element.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return element;
}

function button(label, className = "button", onClick = null, attrs = {}) {
  // Button callbacks are application commands, not raw DOM event handlers.
  // Deliberately do not forward the PointerEvent/MouseEvent: passing it through
  // can be mistaken for an optional data record (for example, a workstream),
  // which previously produced routes such as /workstreams/undefined/update.
  const command = typeof onClick === "function" ? () => onClick() : null;
  return node("button", { type: "button", class: className, onClick: command, ...attrs }, label);
}

function isPlainRecord(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const prototype = Object.getPrototypeOf(value);
  return prototype === Object.prototype || prototype === null;
}

function externalLink(label, href, className = "text-link") {
  return node("a", { href, class: className, target: "_blank", rel: "noopener noreferrer" }, label);
}

function icon(name) {
  const glyphs = {
    sparkle: "✦", arrow: "→", plus: "+", check: "✓", clock: "◷", close: "×",
    menu: "☰", search: "⌕", history: "↺", layers: "◇", evidence: "◎", draft: "▤",
    info: "i", warning: "!", settings: "⚙", activity: "◌", back: "←", chevron: "›",
  };
  return node("span", { class: "icon", "aria-hidden": "true" }, glyphs[name] || "•");
}

function values(mapping) {
  return mapping && typeof mapping === "object" ? Object.values(mapping) : [];
}

function asArray(value) {
  return Array.isArray(value) ? value : [];
}

function formatDate(value) {
  if (!value) return "";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return String(value);
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(parsed);
}

function formatDuration(seconds) {
  const value = Math.max(0, Math.round(Number(seconds) || 0));
  if (value < 60) return `${value}s`;
  const minutes = Math.floor(value / 60);
  const remainder = value % 60;
  if (minutes < 60) return remainder ? `${minutes}m ${remainder}s` : `${minutes}m`;
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  return mins ? `${hours}h ${mins}m` : `${hours}h`;
}

function truncate(text, length = 180) {
  const value = String(text || "");
  return value.length > length ? `${value.slice(0, length).trim()}…` : value;
}

function slugLabel(value) {
  return String(value || "").replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

async function api(path, options = {}) {
  const method = options.method || "GET";
  const headers = { Accept: "application/json" };
  if (method !== "GET" && method !== "HEAD") {
    headers["Content-Type"] = "application/json";
    headers["X-Patent-Braker-CSRF"] = CSRF;
  }
  const controller = new AbortController();
  const timeoutMs = Math.max(3000, Math.min(90000, Number(options.timeoutMs) || 25000));
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      credentials: "same-origin",
      cache: "no-store",
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: controller.signal,
    });
  } catch (error) {
    if (error && error.name === "AbortError") {
      throw new Error(`The private local service did not answer within ${Math.round(timeoutMs / 1000)} seconds. Check the launching Terminal, then retry.`);
    }
    throw new Error("The private local service could not be reached. Confirm the launching Terminal is still open, then reload this page.");
  } finally {
    window.clearTimeout(timer);
  }
  let payload = {};
  try { payload = await response.json(); } catch (_) { payload = {}; }
  if (!response.ok) throw new Error(payload.error || `Request failed with HTTP ${response.status}.`);
  return payload;
}

function toast(message, kind = "") {
  const item = node("div", { class: `toast ${kind}`.trim(), role: "status" },
    node("span", { class: "toast-mark" }, kind === "error" ? "!" : kind === "success" ? "✓" : "i"),
    node("span", {}, message),
  );
  toastRoot.append(item);
  window.setTimeout(() => item.remove(), 7000);
}

async function guard(action) {
  try { return await action(); }
  catch (error) { toast(error instanceof Error ? error.message : String(error), "error"); return null; }
}

function closeModal() {
  modalRoot.replaceChildren();
  document.body.classList.remove("modal-open");
  if (ui.lastModalFocus && document.contains(ui.lastModalFocus) && typeof ui.lastModalFocus.focus === "function") {
    ui.lastModalFocus.focus();
  }
  ui.lastModalFocus = null;
}

function modalFocusables(dialog) {
  return [...dialog.querySelectorAll('button:not([disabled]), a[href], input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])')]
    .filter((item) => item.getClientRects().length > 0);
}

function openModal({ title, subtitle = "", body, footer = null, wide = false, className = "" }) {
  ui.lastModalFocus = document.activeElement;
  const titleId = `modal-title-${Date.now().toString(36)}`;
  const close = button("Close", "button button-ghost button-small", closeModal, { "aria-label": "Close dialog" });
  const header = node("header", { class: "modal-header" },
    node("div", {}, node("h2", { id: titleId }, title), subtitle ? node("p", { class: "muted" }, subtitle) : null), close,
  );
  const dialog = node("section", {
    class: `modal ${wide ? "modal-wide" : ""} ${className}`.trim(), role: "dialog", "aria-modal": "true", "aria-labelledby": titleId, tabindex: "-1",
  }, header, node("div", { class: "modal-content" }, body), footer ? node("footer", { class: "modal-footer" }, footer) : null);
  dialog.addEventListener("keydown", (event) => {
    if (event.key === "Escape") { event.preventDefault(); closeModal(); return; }
    if (event.key !== "Tab") return;
    const items = modalFocusables(dialog);
    if (!items.length) { event.preventDefault(); dialog.focus(); return; }
    const first = items[0];
    const last = items[items.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  });
  const backdrop = node("div", { class: "modal-backdrop", onClick: (event) => { if (event.target === backdrop) closeModal(); } }, dialog);
  modalRoot.replaceChildren(backdrop);
  document.body.classList.add("modal-open");
  dialog.focus({ preventScroll: true });
  return { dialog, close };
}

function field(label, control, help = "") {
  return node("label", { class: "field" }, node("span", { class: "field-label" }, label), control, help ? node("span", { class: "field-help" }, help) : null);
}

function textInput(placeholder = "", attrs = {}) {
  return node("input", { type: "text", class: "input", placeholder, ...attrs });
}

function textArea(placeholder = "", attrs = {}) {
  return node("textarea", { class: "textarea", placeholder, rows: attrs.rows || 5, ...attrs });
}

function selectInput(options, value = "", attrs = {}) {
  return node("select", { class: "select", value, ...attrs }, ...options.map(([optionValue, label]) => node("option", { value: optionValue, selected: optionValue === value }, label)));
}

function emptyState(title, text, action = null) {
  return node("div", { class: "empty-state" },
    node("div", { class: "empty-icon", "aria-hidden": "true" }, "✦"),
    node("h3", {}, title), node("p", { class: "muted" }, text), action,
  );
}

function bulletList(items, className = "clean-list") {
  const list = asArray(items).filter(Boolean);
  return list.length ? node("ul", { class: className }, ...list.map((item) => node("li", {}, item))) : node("p", { class: "muted" }, "None recorded.");
}

function definitionRows(rows) {
  return node("dl", { class: "definition-grid" }, ...rows.filter((item) => item[1]).flatMap(([term, detail]) => [node("dt", {}, term), node("dd", {}, detail)]));
}

function statusBadge(status) {
  const label = slugLabel(status || "review");
  return node("span", { class: `status-badge status-${String(status || "review").replaceAll("_", "-")}` }, label);
}

function brand({ compact = false } = {}) {
  return node("button", { type: "button", class: `brand ${compact ? "brand-compact" : ""}`, onClick: () => goHome(), "aria-label": "Patent Braker home" },
    node("span", { class: "brand-mark", "aria-hidden": "true" }, node("span", {}, "P")),
    node("span", { class: "brand-word" }, "Patent Braker"),
  );
}

function topHeader({ project = false } = {}) {
  const apiReady = ui.status && ui.status.api_key_ready;
  return node("header", { class: `topbar ${project ? "topbar-project" : ""}` },
    brand({ compact: project }),
    node("div", { class: "topbar-actions" },
      ui.caseId ? button(`${activeJobCount() ? `${activeJobCount()} ` : ""}Activity`, "button button-ghost button-small", () => { ui.jobsOpen = !ui.jobsOpen; render(); }, { "aria-label": "Open activity and progress" }) : null,
      node("span", { class: `api-pill ${apiReady ? "ready" : ""}`, title: ui.status ? ui.status.api_key_message : "Checking API key" },
        node("span", { class: "api-dot", "aria-hidden": "true" }), apiReady ? "AI ready" : "API key needed",
      ),
      button("Settings", "button button-ghost button-small", openSettings),
    ),
  );
}

function activeJobCount() {
  return [...ui.jobs.values()].filter((job) => ["queued", "running"].includes(job.status)).length;
}

function progressCard(job) {
  const running = ["queued", "running"].includes(job.status);
  const classes = ["job-card", `job-${job.status}`];
  if (job.longer_than_typical) classes.push("job-long");
  const timing = [
    `Elapsed ${formatDuration(job.elapsed_seconds)}`,
    `Typical ${formatDuration(job.typical_min_seconds)}–${formatDuration(job.typical_max_seconds)}`,
  ];
  if (job.estimated_remaining_seconds !== null && job.estimated_remaining_seconds !== undefined) timing.push(`Estimated remaining ~${formatDuration(job.estimated_remaining_seconds)}`);
  if (job.estimated_finish_clock) timing.push(`Estimated finish ~${job.estimated_finish_clock}`);
  if (job.hard_remaining_seconds !== null && job.hard_remaining_seconds !== undefined) timing.push(`Safety window ${formatDuration(job.hard_remaining_seconds)} remaining`);
  if (job.longer_than_typical) timing.push("Longer than typical — still reporting progress");
  return node("article", { class: classes.join(" "), role: "status" },
    node("div", { class: "job-card-head" },
      node("div", {}, node("span", { class: "eyebrow" }, slugLabel(job.kind)), node("h3", {}, job.title)),
      statusBadge(job.status),
    ),
    node("div", { class: "job-stage" }, job.stage || "Working"),
    node("p", { class: "muted" }, job.error || job.message || "Waiting for an update."),
    node("div", { class: "progress-track", "aria-label": `${job.progress || 0}% complete` }, node("span", { style: { width: `${Math.max(2, Math.min(100, Number(job.progress) || 0))}%` } })),
    node("div", { class: "timing-row" }, ...timing.map((item) => node("span", {}, item))),
    asArray(job.details).length ? node("details", { class: "technical-details" },
      node("summary", {}, "Technical progress details"), bulletList(job.details, "detail-list"),
    ) : null,
    running ? button("Cancel and discard result", "button button-ghost button-small", () => cancelJob(job.id)) : null,
  );
}

function renderJobsDrawer() {
  if (!ui.jobsOpen) return null;
  const ordered = [...ui.jobs.values()].sort((a, b) => String(b.id).localeCompare(String(a.id)));
  return node("aside", { class: "jobs-drawer", "aria-label": "Activity and progress" },
    node("div", { class: "drawer-header" },
      node("div", {}, node("span", { class: "eyebrow" }, "Live progress"), node("h2", {}, "Activity")),
      button("Close", "button button-ghost button-small", () => { ui.jobsOpen = false; render(); }),
    ),
    ordered.length ? node("div", { class: "job-list" }, ...ordered.map(progressCard)) : emptyState("Nothing running", "Long operations will appear here with elapsed time, typical duration, estimated finish, and technical detail."),
  );
}

async function cancelJob(jobId) {
  await guard(async () => {
    await api(`/api/jobs/${encodeURIComponent(jobId)}/cancel`, { method: "POST", body: {} });
    toast("Cancellation requested. Any late result will be discarded.");
  });
}

function trackJob(jobId, callbacks = {}) {
  if (!jobId) return;
  if (callbacks.onComplete || callbacks.onFailure) ui.jobCallbacks.set(jobId, callbacks);
  ui.jobsOpen = true;
  // A reused server job (for example after a rapid repeat click) must have only
  // one browser polling loop. Multiple loops previously produced duplicate
  // completion toasts and redundant refreshes even though the backend correctly
  // generated only one candidate.
  if (ui.pollingJobIds.has(jobId)) {
    render();
    return;
  }
  ui.pollingJobIds.add(jobId);
  pollJob(jobId);
}

async function pollJob(jobId) {
  let job;
  try { job = await api(`/api/jobs/${encodeURIComponent(jobId)}`, { timeoutMs: 15000 }); }
  catch (error) {
    ui.pollingJobIds.delete(jobId);
    toast(error.message, "error");
    return;
  }
  ui.jobs.set(jobId, job);
  render();
  if (["queued", "running"].includes(job.status)) {
    window.setTimeout(() => pollJob(jobId), 1200);
    return;
  }
  ui.pollingJobIds.delete(jobId);
  const callbacks = ui.jobCallbacks.get(jobId) || {};
  ui.jobCallbacks.delete(jobId);
  if (job.status === "completed") {
    toast(`${job.title} completed.`, "success");
    if (callbacks.onComplete) await guard(() => callbacks.onComplete(job.result || {}));
    else if (ui.caseId) await refreshCase(false);
  } else {
    toast(job.error || job.message || `${job.title} stopped.`, "error");
    if (callbacks.onFailure) await guard(() => callbacks.onFailure(job));
  }
  // Keep progress visible while work is active, then return control to the
  // workspace after the final successful job. Failed/canceled jobs stay open
  // so the user can read their recovery details. Completed details remain
  // available from Activity without covering the user's next action.
  if (job.status === "completed" && activeJobCount() === 0) ui.jobsOpen = false;
  render();
}

function goHome() {
  ui.caseId = "";
  ui.caseData = null;
  ui.view = "map";
  ui.selectedLeverIds.clear();
  ui.selectedAssemblyCandidateIds.clear();
  ui.leverSearch = { granular: "", broad: "" };
  history.replaceState({}, "", "/");
  render();
}

async function refreshCase(renderAfter = true) {
  if (!ui.caseId) return;
  const data = await api(`/api/cases/${encodeURIComponent(ui.caseId)}`);
  ui.caseData = data;
  const valid = new Set(allComponents(data).map((item) => item.id));
  ui.selectedLeverIds = new Set([...ui.selectedLeverIds].filter((item) => valid.has(item)));
  for (const jobId of asArray(data.active_job_ids)) {
    if (!ui.jobs.has(jobId)) trackJob(jobId);
  }
  if (renderAfter) render();
}

async function openCase(caseId, view = "map") {
  ui.caseId = caseId;
  ui.view = view;
  ui.selectedLeverIds.clear();
  ui.selectedAssemblyCandidateIds.clear();
  ui.leverSearch = { granular: "", broad: "" };
  history.replaceState({}, "", `/workbench/${encodeURIComponent(caseId)}`);
  await refreshCase(false);
  render();
}

function allComponents(data = ui.caseData) {
  const analysis = data && data.analysis;
  return analysis ? [...asArray(analysis.components), ...asArray(analysis.broad_components)] : [];
}

function componentById(id) {
  return allComponents().find((item) => item.id === Number(id)) || null;
}

function render() {
  if (ui.rendering) return;
  ui.rendering = true;
  try {
    app.replaceChildren(ui.caseId && ui.caseData ? renderProject() : renderHome());
    const drawer = renderJobsDrawer();
    if (drawer) app.append(drawer);
  } finally { ui.rendering = false; }
}

function renderHome() {
  return node("div", { class: "page home-page" },
    topHeader(),
    node("main", { id: "main-content", class: "home-main", tabindex: "-1" },
      node("section", { class: "hero" },
        node("div", { class: "hero-aura", "aria-hidden": "true" }),
        node("span", { class: "hero-kicker" }, icon("sparkle"), " Patent strategy, made workable"),
        node("h1", {}, "What would you like to accomplish?"),
        node("p", { class: "hero-copy" }, "Open a patent, map the claim, coordinate multiple design changes, and keep every decision in one clear project."),
        renderHomeModes(),
        renderHomeComposer(),
        node("p", { class: "privacy-line" }, "Runs privately on this computer. Patent text and your API key never enter browser storage."),
      ),
      renderWorkflow(),
      renderRecentProjects(),
      node("section", { class: "professional-note" },
        node("div", {}, node("h2", {}, "Built for engineering decisions — not false certainty"), node("p", { class: "muted" }, "Patent Braker organizes technical alternatives, evidence, and draft work product. It does not promise non-infringement or patent issuance; counsel and engineering validation remain essential.")),
        node("span", { class: "version-chip" }, `Version ${APP_VERSION}`),
      ),
    ),
  );
}

function renderHomeModes() {
  const modes = [
    ["patent", "Review a patent"],
    ["strategic", "Strategic review"],
    ["manual", "Paste claim text instead"],
    ["demo", "Try the offline demo"],
  ];
  return node("div", { class: "mode-switch", role: "tablist", "aria-label": "Choose how to begin" },
    ...modes.map(([value, label]) => button(label, `mode-button ${ui.homeMode === value ? "active" : ""}`, () => { ui.homeMode = value; render(); }, { role: "tab", "aria-selected": ui.homeMode === value })),
  );
}

function renderHomeComposer() {
  if (ui.homeMode === "strategic") return renderStrategicComposer();
  if (ui.homeMode === "manual") return renderManualComposer();
  if (ui.homeMode === "demo") return node("section", { class: "composer composer-demo" },
    node("div", { class: "composer-copy" }, node("h2", {}, "See the complete workflow without a network call"), node("p", { class: "muted" }, "Open a synthetic claim with mixed levers, workstreams, candidate history, assembly, evidence, and filing-readiness examples.")),
    button("Try the offline demo", "button button-primary button-large", () => startDemo(), { id: "demo-start" }),
  );
  const input = textInput("Paste patent URL", { id: "patent-url", autocomplete: "url", inputmode: "url", "aria-label": "Patent URL" });
  input.addEventListener("keydown", (event) => { if (event.key === "Enter") startPatent(input.value); });
  return node("section", { class: "composer" },
    node("div", { class: "composer-input-row" }, input, button("Open patent", "button button-primary button-large", () => startPatent(input.value))),
    node("div", { class: "composer-hint" }, node("span", {}, "Supported: patents.google.com and patent pages on Justia"), button("Use claim text instead", "inline-button", () => { ui.homeMode = "manual"; render(); })),
  );
}

function renderManualComposer() {
  const textarea = textArea("Paste one complete numbered patent claim here…", { id: "manual-claim", rows: 8, maxlength: "120000", "aria-label": "Complete patent claim" });
  const source = textInput("Optional source URL", { id: "manual-source", autocomplete: "url" });
  return node("section", { class: "composer composer-stacked" },
    field("Complete claim text", textarea, "Include every paragraph belonging to the claim."),
    field("Source (optional)", source),
    node("div", { class: "composer-actions" }, button("Map this claim", "button button-primary button-large", () => startManual(textarea.value, source.value))),
  );
}

function renderStrategicComposer() {
  const urls = textArea("One Google Patents or Justia URL per line (up to 8)", { rows: 4, id: "strategic-urls" });
  const goal = textArea("Describe the product, process, research program, or portfolio result you need to achieve.", { rows: 4, id: "strategic-goal" });
  const concern = textArea("What claim language, competitor approach, launch risk, or freedom-to-operate concern should the team focus on?", { rows: 4, id: "strategic-concern" });
  const preserve = textArea("What functionality or performance must not be lost?", { rows: 3, id: "strategic-preserve" });
  const constraints = textArea("Known engineering, cost, timing, regulatory, or manufacturing constraints", { rows: 3, id: "strategic-constraints" });
  const jurisdictions = textInput("e.g., United States, EPO, Japan", { id: "strategic-jurisdictions" });
  const timing = textInput("e.g., design freeze in 90 days; filing before public demo", { id: "strategic-timing" });
  return node("section", { class: "composer composer-stacked strategic-composer" },
    node("div", { class: "strategic-intro" }, node("h2", {}, "Create a counsel + R&D decision brief"), node("p", { class: "muted" }, "Patent Braker compares the patent set against your real product goal, surfaces design-space openings, proposes workstreams, and records unanswered legal and technical questions.")),
    field("Patent URLs", urls),
    node("div", { class: "two-column" }, field("What are you trying to build or accomplish?", goal), field("What are you worried about?", concern)),
    node("details", { class: "optional-details" }, node("summary", {}, "Add requirements for a better report"),
      node("div", { class: "details-fields" }, field("Must preserve", preserve), field("Constraints", constraints), node("div", { class: "two-column" }, field("Jurisdictions", jurisdictions), field("Timing", timing))),
    ),
    node("div", { class: "composer-actions" }, button("Build strategic brief", "button button-primary button-large", () => startStrategic({ urls: urls.value, goal: goal.value, concern: concern.value, preserve: preserve.value, constraints: constraints.value, jurisdictions: jurisdictions.value, timing: timing.value }))),
  );
}

function renderWorkflow() {
  const steps = [
    ["01", "Open", "Bring in a patent, a complete claim, or a multi-patent concern."],
    ["02", "Choose", "Select any mix of atomic details and broad architectural levers."],
    ["03", "Compare", "Generate, review, combine, research, and document alternatives."],
  ];
  return node("section", { class: "workflow-strip", "aria-label": "Three-step workflow" }, ...steps.map(([number, title, copy]) => node("article", { class: "workflow-step" }, node("span", { class: "workflow-number" }, number), node("div", {}, node("h3", {}, title), node("p", {}, copy)))));
}

function recentCard(item) {
  return node("button", { type: "button", class: "recent-card", onClick: () => openRecent(item.filename) },
    node("div", { class: "recent-card-head" }, node("strong", {}, item.claim_number || "Claim project"), node("span", { class: "mini-count" }, `${item.workstream_count || 0} plans`)),
    node("p", {}, truncate(item.preview, 150)),
    node("span", { class: "muted small" }, formatDate(item.modified_at)),
  );
}

function renderRecentProjects() {
  if (!ui.recent.length) return null;
  return node("section", { class: "recent-section" },
    node("div", { class: "section-heading" },
      node("div", {}, node("span", { class: "eyebrow" }, "Continue"), node("h2", {}, "Recent projects")),
      button("Clear recent projects", "button button-ghost button-small", openClearRecentProjects),
    ),
    node("div", { class: "recent-grid" }, ...ui.recent.map(recentCard)),
  );
}

function openClearRecentProjects() {
  const count = ui.recent.length;
  const currentNote = ui.caseId
    ? "The project currently open in this browser remains available in memory and may be saved again after another edit. For a completely fresh launch, exit Patent Braker and run the bundled cleanup command before restarting."
    : "This gives the next launch a clean Recent projects list.";
  const body = node("div", { class: "form-stack" },
    node("div", { class: "cleanup-summary" },
      node("span", { class: "cleanup-count", "aria-hidden": "true" }, String(count)),
      node("div", {}, node("strong", {}, count === 1 ? "1 saved recent project" : `${count} saved recent projects`), node("p", { class: "muted" }, "Only owner-local saved project JSON files are removed.")),
    ),
    node("div", { class: "notice warning" }, currentNote),
    node("p", { class: "muted small" }, "Preserved: OpenAI_API_Key, settings, logs, diagnostics, exports, application files, and the private Python environment."),
  );
  openModal({
    title: "Clear recent projects?",
    subtitle: "This cannot be undone from inside Patent Braker. Export anything you need first.",
    body,
    footer: node("div", { class: "modal-actions" },
      button("Cancel", "button button-ghost", closeModal),
      button("Clear recent projects", "button button-danger-soft", async () => {
        await guard(async () => {
          const result = await api("/api/recent-sessions/clear", { method: "POST", body: {} });
          ui.recent = [];
          closeModal();
          render();
          const removed = Number(result.removed_count) || 0;
          toast(removed ? `${removed} saved recent project${removed === 1 ? "" : "s"} cleared.` : "The recent-project list was already empty.", "success");
        });
      }),
    ),
  });
}

async function startPatent(rawUrl) {
  const url = String(rawUrl || "").trim();
  if (!url) return toast("Paste a Google Patents or Justia patent URL.", "error");
  await guard(async () => {
    const response = await api("/api/patents/load", { method: "POST", body: { url } });
    trackJob(response.job_id, { onComplete: async (result) => openCase(result.case_id, "map") });
  });
}

async function startManual(claimText, sourceUrl) {
  await guard(async () => {
    const response = await api("/api/cases/manual", { method: "POST", body: { claim_text: claimText, source_url: sourceUrl } });
    await openCase(response.case_id, "map");
    const analysis = await api(`/api/cases/${encodeURIComponent(response.case_id)}/analyze`, { method: "POST", body: {} });
    trackJob(analysis.job_id, { onComplete: () => refreshCase() });
  });
}

async function startDemo() {
  await guard(async () => {
    const response = await api("/api/cases/demo", { method: "POST", body: {} });
    await openCase(response.case_id, "map");
  });
}

async function openRecent(filename) {
  await guard(async () => {
    const response = await api("/api/cases/recent", { method: "POST", body: { filename } });
    await openCase(response.case_id, "map");
  });
}

async function startStrategic(data) {
  const patentUrls = String(data.urls || "").split(/\r?\n/).map((item) => item.trim()).filter(Boolean);
  await guard(async () => {
    const response = await api("/api/strategic/start", {
      method: "POST",
      body: {
        patent_urls: patentUrls,
        end_goal: data.goal,
        infringement_concern: data.concern,
        must_preserve: data.preserve,
        constraints: data.constraints,
        jurisdictions: data.jurisdictions,
        timing: data.timing,
      },
    });
    trackJob(response.job_id, { onComplete: async (result) => openCase(result.case_id, "intelligence") });
  });
}

function renderProject() {
  const data = ui.caseData;
  if (data.patent && !data.claim_text) return renderClaimChooser();
  const title = data.patent && data.patent.title ? data.patent.title : `Claim ${data.claim_number || "project"}`;
  return node("div", { class: "page project-page" },
    topHeader({ project: true }),
    node("div", { class: "project-heading" },
      button("Home", "back-link", goHome, { "aria-label": "Return home" }),
      node("div", { class: "project-title-wrap" }, node("span", { class: "eyebrow" }, data.patent && data.patent.publication_number ? data.patent.publication_number : "Claim project"), node("h1", {}, truncate(title, 120))),
      data.source_url ? externalLink("Open source ↗", data.source_url, "button button-ghost button-small") : null,
    ),
    renderProjectNav(),
    node("main", { id: "main-content", class: "project-main", tabindex: "-1" }, renderProjectView()),
    renderProjectFooter(),
  );
}

function projectNavItem(value, label, count) {
  return node("button", { type: "button", class: `project-nav-item ${ui.view === value ? "active" : ""}`, onClick: () => { ui.view = value; render(); }, "aria-current": ui.view === value ? "page" : null },
    node("span", {}, label), count !== "" && count !== undefined ? node("span", { class: "nav-count" }, count) : null,
  );
}

function renderProjectNav() {
  const counts = ui.caseData.counts || {};
  return node("nav", { class: "project-nav", "aria-label": "Project areas" },
    projectNavItem("map", "Claim map", ""),
    projectNavItem("workstreams", "Design plans", counts.workstreams || 0),
    projectNavItem("history", "History", counts.candidates || 0),
    projectNavItem("assemble", "Assemble", counts.assemblies || 0),
    projectNavItem("intelligence", "Intelligence", counts.strategic_reports || 0),
    projectNavItem("prior-art", "Prior art", counts.prior_art_reports || 0),
    projectNavItem("filing", "Filing readiness", counts.filing_versions || 0),
  );
}

function renderProjectView() {
  if (ui.view === "workstreams") return renderWorkstreams();
  if (ui.view === "history") return renderHistory();
  if (ui.view === "assemble") return renderAssembly();
  if (ui.view === "intelligence") return renderIntelligence();
  if (ui.view === "prior-art") return renderPriorArt();
  if (ui.view === "filing") return renderFiling();
  return renderClaimMap();
}

function renderProjectFooter() {
  return node("footer", { class: "project-footer" },
    node("p", {}, ui.status ? ui.status.legal_notice : "Engineering hypotheses require legal and technical review."),
    node("div", { class: "footer-links" },
      externalLink("Export JSON", `/api/cases/${encodeURIComponent(ui.caseId)}/export.json`),
      externalLink("Export Markdown", `/api/cases/${encodeURIComponent(ui.caseId)}/export.md`),
    ),
  );
}

function renderClaimChooser() {
  const patent = ui.caseData.patent;
  const claims = asArray(patent.claims);
  return node("div", { class: "page project-page" },
    topHeader({ project: true }),
    node("main", { id: "main-content", class: "chooser-main", tabindex: "-1" },
      button("← Back home", "back-link", goHome),
      node("section", { class: "chooser-hero" },
        node("span", { class: "eyebrow" }, patent.publication_number || "Patent"),
        node("h1", {}, patent.title || "Choose a complete claim"),
        node("p", { class: "lead" }, "Choose any numbered claim. Patent Braker reconstructed each complete claim, including its continuation paragraphs."),
        ui.caseData.source_url ? externalLink("Open original patent ↗", ui.caseData.source_url, "text-link") : null,
      ),
      patent.parser_notes && patent.parser_notes.length ? node("div", { class: "notice" }, bulletList(patent.parser_notes)) : null,
      node("div", { class: "claim-card-list" }, ...claims.map((claim) => node("article", { class: "claim-choice-card" },
        node("div", { class: "claim-choice-number" }, String(claim.number)),
        node("div", { class: "claim-choice-copy" }, node("p", {}, claim.text), claim.parent_claim_numbers && claim.parent_claim_numbers.length ? node("span", { class: "muted small" }, `Depends on claim ${claim.parent_claim_numbers.join(", ")}`) : null),
        button("Choose claim", "button button-secondary", () => selectClaim(claim.number)),
      ))),
    ),
  );
}

async function selectClaim(claimNumber) {
  await guard(async () => {
    const response = await api(`/api/cases/${encodeURIComponent(ui.caseId)}/select-claim`, { method: "POST", body: { claim_number: claimNumber } });
    await refreshCase(false);
    render();
    trackJob(response.job_id, { onComplete: () => refreshCase() });
  });
}

function sectionHeading(kicker, title, copy = "", actions = null) {
  return node("div", { class: "section-heading" },
    node("div", {}, node("span", { class: "eyebrow" }, kicker), node("h2", {}, title), copy ? node("p", { class: "muted section-copy" }, copy) : null),
    actions,
  );
}

function renderClaimMap() {
  const data = ui.caseData;
  if (!data.analysis) return node("section", { class: "content-section" },
    sectionHeading("Step 1", "Map the complete claim", "Patent Braker will separate atomic technical details from broader architectural choices."),
    emptyState("Claim map not ready", "Start or retry the first-principles mapping. Progress will remain visible in Activity.", button("Map complete claim", "button button-primary", startAnalysis)),
  );
  const analysis = data.analysis;
  const levelComponents = ui.mapLevel === "granular" ? asArray(analysis.components) : asArray(analysis.broad_components);
  return node("section", { class: "content-section map-section" },
    sectionHeading("Step 1 · Choose", "Select everything you want to change", "Mix atomic details and broad architecture in the same design plan. Your selection stays active as you switch views."),
    node("div", { class: "map-summary" },
      node("div", {}, node("span", { class: "eyebrow" }, "What the claim is trying to achieve"), node("p", { class: "summary-text" }, analysis.intended_result), node("p", { class: "muted" }, analysis.plain_language_summary)),
      node("div", { class: "quality-card" }, node("strong", {}, `${analysis.quality_score}/100`), node("span", {}, "local map quality")),
    ),
    node("div", { class: "level-switch", role: "tablist", "aria-label": "Choose claim-map detail level" },
      button("Atomic details", `level-button granular ${ui.mapLevel === "granular" ? "active" : ""}`, () => { ui.mapLevel = "granular"; render(); }, { role: "tab", "aria-selected": ui.mapLevel === "granular" }),
      button("Broad architecture", `level-button broad ${ui.mapLevel === "broad" ? "active" : ""}`, () => { ui.mapLevel = "broad"; render(); }, { role: "tab", "aria-selected": ui.mapLevel === "broad" }),
    ),
    node("div", { class: "claim-map-layout" },
      node("div", { class: "claim-pane" },
        node("div", { class: "pane-label" }, ui.mapLevel === "granular" ? "Deep blue = atomic detail" : "Light blue = broad architecture"),
        renderInteractiveClaim(ui.mapLevel),
      ),
      node("div", { class: "lever-pane" },
        renderLeverSearch(levelComponents),
        node("div", { class: "lever-list" }, ...levelComponents.map(renderLeverCard)),
      ),
    ),
    renderSelectionTray(),
    asArray(analysis.analysis_cautions).length ? node("details", { class: "caution-details" }, node("summary", {}, "Mapping cautions"), bulletList(analysis.analysis_cautions)) : null,
  );
}

function renderLeverSearch(components) {
  const level = ui.mapLevel === "broad" ? "broad" : "granular";
  const input = textInput("Search this map", { "aria-label": "Search design levers", value: ui.leverSearch[level] || "" });
  input.addEventListener("input", () => {
    const query = input.value.trim().toLowerCase();
    ui.leverSearch[level] = input.value;
    document.querySelectorAll(".lever-list .lever-card").forEach((card) => {
      card.hidden = Boolean(query && !card.textContent.toLowerCase().includes(query));
    });
  });
  return node("div", { class: "lever-search" }, icon("search"), input, node("span", { class: "muted small" }, `${components.length} levers`));
}

function renderInteractiveClaim(level) {
  const claim = ui.caseData.claim_text;
  const raw = ui.caseData.component_spans && ui.caseData.component_spans[level] ? ui.caseData.component_spans[level] : [];
  const spans = [...raw].sort((a, b) => a.start - b.start || a.end - b.end);
  const usable = [];
  let cursor = 0;
  for (const span of spans) {
    if (span.start < cursor || span.end <= span.start || span.end > claim.length) continue;
    usable.push(span); cursor = span.end;
  }
  const content = [];
  cursor = 0;
  for (const span of usable) {
    if (span.start > cursor) content.push(document.createTextNode(claim.slice(cursor, span.start)));
    const selected = ui.selectedLeverIds.has(span.component_id);
    content.push(node("button", {
      type: "button", class: `claim-phrase ${level === "granular" ? "atomic" : "broad"} ${selected ? "selected" : ""}`,
      onClick: () => toggleLever(span.component_id), "aria-pressed": selected, title: `Design lever ${span.component_id}`,
    }, claim.slice(span.start, span.end), node("sup", { class: "claim-number" }, span.component_id)));
    cursor = span.end;
  }
  if (cursor < claim.length) content.push(document.createTextNode(claim.slice(cursor)));
  return node("div", { class: "claim-text", tabindex: "0" }, ...content);
}

function renderLeverCard(component) {
  const selected = ui.selectedLeverIds.has(component.id);
  const broad = component.granularity === "broad";
  const level = broad ? "broad" : "granular";
  const query = String(ui.leverSearch[level] || "").trim().toLowerCase();
  const searchable = `${component.id} ${component.short_name} ${component.exact_text} ${component.design_lever}`.toLowerCase();
  return node("button", { type: "button", class: `lever-card ${broad ? "broad" : "atomic"} ${selected ? "selected" : ""}`, onClick: () => toggleLever(component.id), "aria-pressed": selected, hidden: Boolean(query && !searchable.includes(query)) },
    node("span", { class: "lever-number" }, component.id),
    node("span", { class: "lever-card-copy" }, node("strong", {}, component.short_name), node("span", {}, component.exact_text), node("small", {}, component.design_lever)),
    node("span", { class: "lever-check", "aria-hidden": "true" }, selected ? "✓" : "+"),
  );
}

function toggleLever(componentId) {
  const id = Number(componentId);
  if (ui.selectedLeverIds.has(id)) ui.selectedLeverIds.delete(id); else ui.selectedLeverIds.add(id);
  render();
}

function renderSelectionTray() {
  const selected = [...ui.selectedLeverIds].map(componentById).filter(Boolean);
  const atomic = selected.filter((item) => item.granularity !== "broad").length;
  const broad = selected.length - atomic;
  return node("div", { class: `selection-tray ${selected.length ? "has-selection" : ""}` },
    node("div", { class: "selection-copy" },
      node("strong", {}, selected.length ? `${selected.length} design lever${selected.length === 1 ? "" : "s"} selected` : "Choose one or more design levers"),
      node("span", { class: "muted" }, selected.length ? `${atomic} atomic · ${broad} broad` : "You can combine both kinds in one coordinated plan."),
    ),
    selected.length ? node("div", { class: "selection-chips" }, ...selected.slice(0, 8).map((item) => node("button", { type: "button", class: `selection-chip ${item.granularity === "broad" ? "broad" : "atomic"}`, onClick: () => toggleLever(item.id), title: "Remove selection" }, `#${item.id} ${item.short_name}`, node("span", { "aria-hidden": "true" }, "×"))), selected.length > 8 ? node("span", { class: "muted small" }, `+${selected.length - 8} more`) : null) : null,
    node("div", { class: "selection-actions" }, selected.length ? button("Clear", "button button-ghost", () => { ui.selectedLeverIds.clear(); render(); }) : null, button("Create design plan", "button button-primary", () => openWorkstreamModal(), { disabled: !selected.length })),
  );
}

async function startAnalysis() {
  await guard(async () => {
    const response = await api(`/api/cases/${encodeURIComponent(ui.caseId)}/analyze`, { method: "POST", body: {} });
    trackJob(response.job_id, { onComplete: () => refreshCase() });
  });
}

function openWorkstreamModal(existing = null) {
  // Only a real saved workstream may put this dialog into edit mode. This
  // defensive normalization also protects callers outside the button helper.
  const workstream = isPlainRecord(existing)
    && typeof existing.id === "string"
    && Array.isArray(existing.selected_component_ids)
    ? existing
    : null;
  const selection = new Set(workstream ? asArray(workstream.selected_component_ids) : [...ui.selectedLeverIds]);
  if (!selection.size && !workstream) return toast("Select at least one atomic or broad design lever.", "error");
  const defaultComponents = [...selection].map(componentById).filter(Boolean);
  const defaultName = workstream ? workstream.name : defaultComponents.slice(0, 3).map((item) => item.short_name).join(" + ") + (defaultComponents.length > 3 ? ` + ${defaultComponents.length - 3} more` : "");
  const name = textInput("Short name for this design plan", { value: defaultName });
  const objective = textArea("What should the alternative accomplish?", { rows: 4, value: workstream ? workstream.objective : "" });
  const constraints = textArea("What must the alternative preserve or avoid?", { rows: 4, value: workstream ? workstream.constraints : "" });
  const selectedPreview = node("div", { class: "selected-preview" });
  const selectionSummary = node("span", { class: "muted small" });
  const chooser = node("div", { class: "modal-lever-list" });
  const saveButton = button("Save plan", "button button-secondary", null);
  const generateButton = button("Save and generate", "button button-primary", null);

  const updateSelectionUI = () => {
    const components = [...selection].map(componentById).filter(Boolean);
    const atomic = components.filter((item) => item.granularity !== "broad").length;
    const broad = components.length - atomic;
    selectedPreview.replaceChildren(...(components.length
      ? components.map((item) => node("button", { type: "button", class: `selection-chip ${item.granularity === "broad" ? "broad" : "atomic"}`, onClick: () => {
          selection.delete(item.id);
          const checkbox = chooser.querySelector(`[data-lever-id="${item.id}"]`);
          if (checkbox) checkbox.checked = false;
          updateSelectionUI();
        }, title: "Remove this lever" }, `#${item.id} ${item.short_name}`, node("span", { "aria-hidden": "true" }, "×")))
      : [node("span", { class: "muted" }, "No design levers selected.")]));
    selectionSummary.textContent = `${components.length} selected · ${atomic} atomic · ${broad} broad`;
    saveButton.disabled = !components.length;
    generateButton.disabled = !components.length;
  };

  for (const component of allComponents()) {
    const checkbox = node("input", { type: "checkbox", checked: selection.has(component.id), dataset: { leverId: String(component.id) } });
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) selection.add(component.id); else selection.delete(component.id);
      updateSelectionUI();
    });
    chooser.append(node("label", { class: `modal-lever-option ${component.granularity === "broad" ? "broad" : "atomic"}` },
      checkbox,
      node("span", { class: "lever-number" }, component.id),
      node("span", { class: "modal-lever-copy" }, node("strong", {}, component.short_name), node("span", {}, component.exact_text)),
    ));
  }

  let saving = false;
  const save = async (generate) => {
    if (saving) return;
    const selectedIds = [...selection];
    if (!selectedIds.length) return toast("Select at least one atomic or broad design lever.", "error");
    saving = true;
    const originalSaveLabel = saveButton.textContent;
    const originalGenerateLabel = generateButton.textContent;
    saveButton.disabled = true;
    generateButton.disabled = true;
    if (generate) generateButton.textContent = "Saving plan…";
    else saveButton.textContent = "Saving plan…";
    const completed = await guard(async () => {
      let stream;
      if (workstream) {
        const response = await api(`/api/cases/${encodeURIComponent(ui.caseId)}/workstreams/${encodeURIComponent(workstream.id)}/update`, { method: "POST", body: { name: name.value, component_ids: selectedIds, objective: objective.value, constraints: constraints.value } });
        stream = response.workstream;
      } else {
        const response = await api(`/api/cases/${encodeURIComponent(ui.caseId)}/workstreams`, { method: "POST", body: { name: name.value, component_ids: selectedIds, objective: objective.value, constraints: constraints.value } });
        stream = response.workstream;
      }
      ui.selectedLeverIds = new Set(selectedIds);
      closeModal();
      await refreshCase(false);
      ui.view = "workstreams";
      render();
      if (generate) {
        const generation = await generateCandidate(stream.id);
        if (generation) toast(`Saved ${stream.name}. Candidate generation is running in Activity.`, "success");
      } else {
        toast(`Saved ${stream.name}.`, "success");
      }
      return true;
    });
    if (!completed && document.contains(saveButton)) {
      saving = false;
      saveButton.textContent = originalSaveLabel;
      generateButton.textContent = originalGenerateLabel;
      updateSelectionUI();
    }
  };
  saveButton.addEventListener("click", () => save(false));
  generateButton.addEventListener("click", () => save(true));
  updateSelectionUI();

  openModal({
    title: workstream ? "Update design plan" : "Create a design plan",
    subtitle: workstream ? "The saved lever set is loaded below. Any changes apply only to future candidates; older candidates retain their original immutable selection." : "Your selected claim levers are carried forward automatically. Review them below, then add or remove any atomic or broad lever before saving.",
    body: node("div", { class: "form-stack" },
      node("section", { class: "lever-editor" },
        node("div", { class: "lever-editor-head" }, node("div", {}, node("span", { class: "field-label" }, workstream ? "Design levers in this plan" : "Carried-forward design levers"), selectionSummary), button("Clear all", "button button-ghost button-small", () => { selection.clear(); chooser.querySelectorAll('input[type="checkbox"]').forEach((item) => { item.checked = false; }); updateSelectionUI(); })),
        selectedPreview,
        node("details", { class: "optional-details lever-picker", open: Boolean(workstream) }, node("summary", {}, "Add or remove claim levers"), chooser),
      ),
      field("Plan name", name), field("Desired result", objective), field("Constraints", constraints),
    ),
    footer: node("div", { class: "modal-actions" }, button("Cancel", "button button-ghost", closeModal), saveButton, generateButton),
    wide: true,
  });
}

function renderWorkstreams() {
  const streams = values(ui.caseData.workstreams).sort((a, b) => String(b.updated_at).localeCompare(String(a.updated_at)));
  return node("section", { class: "content-section" },
    sectionHeading("Step 2 · Generate", "Design plans", "Each plan holds a mixed atomic/broad lever set and its own complete candidate history. Generate in several plans at once; Activity tracks them independently.", button("New plan", "button button-primary", () => { ui.view = "map"; render(); })),
    streams.length ? node("div", { class: "workstream-list" }, ...streams.map(renderWorkstreamCard)) : emptyState("No design plans yet", "Return to the claim map, select any combination of design levers, and save the selection as a plan.", button("Choose design levers", "button button-primary", () => { ui.view = "map"; render(); })),
  );
}

function renderWorkstreamCard(stream) {
  const candidateRecords = asArray(stream.candidate_ids).map((id) => ui.caseData.candidates[id]).filter(Boolean).sort((a, b) => b.generation_number - a.generation_number);
  const components = asArray(stream.selected_component_ids).map(componentById).filter(Boolean);
  const atomic = components.filter((item) => item.granularity !== "broad").length;
  const broad = components.length - atomic;
  return node("article", { class: "workstream-card" },
    node("header", { class: "workstream-head" },
      node("div", {}, node("div", { class: "workstream-meta" }, statusBadge(stream.status), node("span", {}, `${atomic} atomic · ${broad} broad`), node("span", {}, `${candidateRecords.length} candidate${candidateRecords.length === 1 ? "" : "s"}`)), node("h3", {}, stream.name), stream.objective ? node("p", { class: "muted" }, stream.objective) : null),
      node("div", { class: "workstream-actions" }, button("Edit", "button button-ghost button-small", () => { ui.selectedLeverIds = new Set(stream.selected_component_ids); openWorkstreamModal(stream); }), button("Generate candidate", "button button-primary", () => generateCandidate(stream.id))),
    ),
    node("div", { class: "workstream-levers" }, ...components.map((item) => node("span", { class: `selection-chip ${item.granularity === "broad" ? "broad" : "atomic"}` }, `#${item.id} ${item.short_name}`))),
    stream.constraints ? node("details", { class: "compact-details" }, node("summary", {}, "Constraints"), node("p", {}, stream.constraints)) : null,
    candidateRecords.length ? node("div", { class: "candidate-row" }, ...candidateRecords.slice(0, 8).map(renderCandidateMiniCard), candidateRecords.length > 8 ? node("div", { class: "more-card" }, `+${candidateRecords.length - 8} older candidates in History`) : null) : node("div", { class: "workstream-empty" }, "No candidates yet. Generate the first alternative without blocking other plans."),
  );
}

function renderCandidateMiniCard(candidate) {
  return node("button", { type: "button", class: `candidate-mini status-${candidate.status}`, onClick: () => openCandidate(candidate.id) },
    node("span", { class: "candidate-generation" }, `#${candidate.generation_number}`),
    node("strong", {}, candidate.proposal.title),
    node("span", { class: "muted" }, `${candidate.proposal.realism_score}/100 realism · ${candidate.proposal.feasibility}`),
    statusBadge(candidate.status),
  );
}

async function generateCandidate(workstreamId) {
  return guard(async () => {
    const response = await api(`/api/cases/${encodeURIComponent(ui.caseId)}/workstreams/${encodeURIComponent(workstreamId)}/generate`, { method: "POST", body: {} });
    trackJob(response.job_id, { onComplete: () => refreshCase() });
    return response;
  });
}

function openCandidate(candidateId) {
  const candidate = ui.caseData.candidates[candidateId];
  if (!candidate) return toast("That candidate is no longer available.", "error");
  let tab = "compare";
  const bodyHost = node("div");
  const renderBody = () => {
    bodyHost.replaceChildren(renderCandidateTab(candidate, tab));
    const tabButtons = [...bodyHost.querySelectorAll("[data-candidate-tab]")];
    tabButtons.forEach((item, index) => {
      item.addEventListener("click", () => {
        tab = item.dataset.candidateTab;
        renderBody();
        bodyHost.querySelector(`[data-candidate-tab="${tab}"]`)?.focus({ preventScroll: true });
      });
      item.addEventListener("keydown", (event) => {
        if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
        event.preventDefault();
        let nextIndex = index;
        if (event.key === "ArrowLeft") nextIndex = (index - 1 + tabButtons.length) % tabButtons.length;
        if (event.key === "ArrowRight") nextIndex = (index + 1) % tabButtons.length;
        if (event.key === "Home") nextIndex = 0;
        if (event.key === "End") nextIndex = tabButtons.length - 1;
        const target = tabButtons[nextIndex];
        tab = target.dataset.candidateTab;
        renderBody();
        bodyHost.querySelector(`[data-candidate-tab="${tab}"]`)?.focus({ preventScroll: true });
      });
    });
  };
  const notes = textArea("Add review notes for counsel or engineering…", { rows: 3, value: candidate.review_notes || "" });
  const footer = node("div", { class: "candidate-modal-footer" },
    node("div", { class: "candidate-review-group" },
      button("Reject", "button button-danger-soft", () => updateCandidate(candidate.id, "rejected", notes.value)),
      button("Keep in review", "button button-secondary", () => updateCandidate(candidate.id, "review", notes.value)),
      button("Accept candidate", "button button-primary", () => updateCandidate(candidate.id, "accepted", notes.value)),
    ),
  );
  openModal({ title: `Candidate ${candidate.generation_number}: ${candidate.proposal.title}`, subtitle: `Design plan: ${ui.caseData.workstreams[candidate.workstream_id]?.name || "Saved workstream"}`, body: node("div", {}, bodyHost, field("Review notes", notes)), footer, wide: true, className: "candidate-modal" });
  renderBody();
}

function candidateTabs(active) {
  const tabs = [["compare", "Compare"], ["engineering", "Engineering"], ["risk", "Risk & uncertainty"], ["claim", "Clean claim"]];
  return node("div", { class: "tab-row", role: "tablist" }, ...tabs.map(([value, label]) => node("button", { type: "button", class: `tab-button ${active === value ? "active" : ""}`, dataset: { candidateTab: value }, role: "tab", "aria-selected": active === value }, label)));
}

function renderCandidateTab(candidate, tab) {
  const proposal = candidate.proposal;
  const header = node("div", { class: "candidate-status-row" }, statusBadge(candidate.status), node("span", {}, `${proposal.realism_score}/100 AI-estimated realism`), node("span", {}, `${candidate.selected_component_ids.length} levers addressed`), button("Explain better / worse", "button button-ghost button-small", () => explainCandidate(candidate.id)));
  let content;
  if (tab === "engineering") {
    content = node("div", { class: "analysis-grid" },
      analysisCard("Mechanism", proposal.technical_mechanism),
      analysisCard("Result equivalence", proposal.result_equivalence),
      analysisCard("Implementation steps", bulletList(proposal.implementation_steps)),
      analysisCard("Benefits", bulletList(proposal.benefits)),
      analysisCard("Drawbacks", bulletList(proposal.drawbacks)),
      analysisCard("Failure modes", bulletList(proposal.failure_modes)),
      analysisCard("Verification tests", bulletList(proposal.verification_tests)),
      analysisCard("Assumptions", bulletList(proposal.assumptions)),
      analysisCard("Bottom line", proposal.bottom_line, "full"),
    );
  } else if (tab === "risk") {
    content = node("div", { class: "analysis-grid" },
      analysisCard("Literal language distinction", proposal.claim_distinction_analysis, "full"),
      analysisCard("Doctrine of equivalents", proposal.doctrine_of_equivalents_risk),
      analysisCard("Related claims", proposal.related_claims_risk),
      analysisCard("Feasibility", `${slugLabel(proposal.feasibility)} · ${proposal.realism_score}/100 AI-estimated realism`),
      analysisCard("Coverage by selected lever", bulletList(proposal.coverage_explanation), "full"),
    );
  } else if (tab === "claim") {
    content = node("div", { class: "clean-claim-card" }, node("div", { class: "copy-row" }, node("span", { class: "eyebrow" }, "Candidate claim"), button("Copy", "button button-ghost button-small", () => copyText(candidate.candidate_claim))), node("p", { class: "claim-text clean" }, candidate.candidate_claim));
  } else {
    content = renderCandidateCompare(candidate);
  }
  return node("div", { class: "candidate-tab-content" }, header, candidateTabs(tab), content, asArray(candidate.alignment_warnings).length ? node("div", { class: "notice warning" }, bulletList(candidate.alignment_warnings)) : null);
}

function analysisCard(title, content, extra = "") {
  return node("article", { class: `analysis-card ${extra}`.trim() }, node("h4", {}, title), content instanceof Node ? content : node("p", {}, content));
}

function renderCandidateCompare(candidate) {
  const original = ui.caseData.claim_text;
  const editPlan = alignEdits(original, candidate.proposal.edits);
  const originalNodes = [];
  const editedNodes = [];
  let cursor = 0;
  for (const edit of editPlan) {
    const prefix = original.slice(cursor, edit.start);
    originalNodes.push(document.createTextNode(prefix));
    editedNodes.push(document.createTextNode(prefix));
    originalNodes.push(node("mark", { class: "removed-mark" }, original.slice(edit.start, edit.end)));
    editedNodes.push(node("del", { class: "removed-text" }, original.slice(edit.start, edit.end)), node("ins", { class: "inserted-text" }, edit.replacement_text));
    cursor = edit.end;
  }
  originalNodes.push(document.createTextNode(original.slice(cursor)));
  editedNodes.push(document.createTextNode(original.slice(cursor)));
  return node("div", { class: "compare-grid" },
    node("article", { class: "compare-card" }, node("div", { class: "compare-label" }, "Original claim"), node("div", { class: "claim-text compare-text" }, ...originalNodes)),
    node("article", { class: "compare-card emphasized" }, node("div", { class: "compare-label" }, "Candidate changes"), node("div", { class: "claim-text compare-text" }, ...editedNodes)),
  );
}

function alignEdits(original, edits) {
  const results = [];
  let floor = 0;
  for (const edit of asArray(edits)) {
    const text = String(edit.removed_text || "");
    let start = original.indexOf(text, floor);
    if (start < 0) start = original.indexOf(text);
    if (start < 0) continue;
    results.push({ start, end: start + text.length, replacement_text: edit.replacement_text });
    floor = start + text.length;
  }
  return results.sort((a, b) => a.start - b.start).filter((item, index, array) => !index || item.start >= array[index - 1].end);
}

async function updateCandidate(candidateId, status, notes) {
  await guard(async () => {
    await api(`/api/cases/${encodeURIComponent(ui.caseId)}/candidates/${encodeURIComponent(candidateId)}/review`, { method: "POST", body: { status, notes } });
    closeModal();
    await refreshCase();
  });
}

async function explainCandidate(candidateId) {
  await guard(async () => {
    const response = await api(`/api/cases/${encodeURIComponent(ui.caseId)}/candidates/${encodeURIComponent(candidateId)}/explain`, { method: "POST", body: { subject: "combined" } });
    if (response.cached) return openExplanation(response.explanation);
    trackJob(response.job_id, { onComplete: (result) => openExplanation(result.explanation) });
  });
}

function openExplanation(explanation) {
  const body = node("div", { class: "analysis-grid" },
    analysisCard("Concise comparison", explanation.concise_comparison, "full"),
    analysisCard("First-principles reasoning", explanation.first_principles_reasoning, "full"),
    analysisCard("Implementation", explanation.implementation_detail),
    analysisCard("Performance", explanation.performance_impact),
    analysisCard("Cost & manufacturing", explanation.cost_and_manufacturability),
    analysisCard("Reliability & failure modes", explanation.reliability_and_failure_modes),
    analysisCard("Reasons it may be better", bulletList(explanation.reasons_it_may_be_better)),
    analysisCard("Reasons it may be worse", bulletList(explanation.reasons_it_may_be_worse)),
    analysisCard("Validation plan", bulletList(explanation.validation_plan)),
    analysisCard("Uncertainty & legal caution", explanation.uncertainty_and_legal_caution, "full"),
    analysisCard("Bottom line", explanation.bottom_line, "full"),
  );
  openModal({ title: "Methodical better / worse comparison", subtitle: "AI-generated engineering analysis; verify material assumptions and legal conclusions independently.", body, wide: true });
}

async function copyText(text) {
  try { await navigator.clipboard.writeText(String(text)); toast("Copied to clipboard.", "success"); }
  catch (_) { toast("Clipboard access was unavailable. Select the text and copy it manually.", "error"); }
}

function renderHistory() {
  const candidates = values(ui.caseData.candidates).sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
  const activity = [...asArray(ui.caseData.activity)].reverse();
  const statusFilter = selectInput([["all", "All statuses"], ["review", "In review"], ["accepted", "Accepted"], ["rejected", "Rejected"]], "all");
  const workstreamFilter = selectInput([["all", "All design plans"], ...values(ui.caseData.workstreams).map((item) => [item.id, item.name])], "all");
  const listHost = node("div", { class: "history-list" });
  const update = () => {
    const filtered = candidates.filter((item) => (statusFilter.value === "all" || item.status === statusFilter.value) && (workstreamFilter.value === "all" || item.workstream_id === workstreamFilter.value));
    listHost.replaceChildren(...(filtered.length ? filtered.map(renderHistoryCandidate) : [emptyState("No candidates match", "Change the filters to see another part of the immutable history.")]));
  };
  statusFilter.addEventListener("change", update); workstreamFilter.addEventListener("change", update); update();
  return node("section", { class: "content-section" },
    sectionHeading("Complete record", "Candidate history", "Every generation keeps its original lever set, objective, constraints, edits, status, notes, and timestamp."),
    node("div", { class: "filter-row" }, statusFilter, workstreamFilter),
    listHost,
    node("details", { class: "activity-log" }, node("summary", {}, `Project activity · ${activity.length} events`), activity.length ? node("ol", { class: "timeline" }, ...activity.map((event) => node("li", {}, node("span", { class: "timeline-dot" }), node("div", {}, node("strong", {}, event.title), event.detail ? node("p", {}, event.detail) : null, node("small", { class: "muted" }, formatDate(event.created_at)))))) : node("p", { class: "muted" }, "No activity recorded.")),
  );
}

function renderHistoryCandidate(candidate) {
  const stream = ui.caseData.workstreams[candidate.workstream_id];
  return node("article", { class: "history-card" },
    node("div", { class: "history-index" }, candidate.generation_number),
    node("div", { class: "history-copy" }, node("div", { class: "history-meta" }, statusBadge(candidate.status), node("span", {}, stream ? stream.name : "Saved workstream"), node("span", {}, formatDate(candidate.created_at))), node("h3", {}, candidate.proposal.title), node("p", { class: "muted" }, truncate(candidate.proposal.bottom_line, 260)), candidate.review_notes ? node("blockquote", {}, candidate.review_notes) : null),
    button("Review", "button button-secondary button-small", () => openCandidate(candidate.id)),
  );
}

function renderAssembly() {
  const accepted = values(ui.caseData.candidates).filter((item) => item.status === "accepted");
  const assemblies = values(ui.caseData.assemblies).sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
  return node("section", { class: "content-section" },
    sectionHeading("Step 3 · Combine", "Assemble accepted alternatives", "Select accepted candidates from separate design plans. Non-overlapping edits combine automatically; overlapping edits become explicit choices."),
    node("div", { class: "assembly-builder" },
      node("div", { class: "builder-head" }, node("div", {}, node("h3", {}, "Choose candidates"), node("p", { class: "muted" }, `${ui.selectedAssemblyCandidateIds.size} selected`)), button("Create assembly", "button button-primary", openAssemblyModal, { disabled: !ui.selectedAssemblyCandidateIds.size })),
      accepted.length ? node("div", { class: "candidate-select-grid" }, ...accepted.map(renderAssemblyCandidateChoice)) : emptyState("No accepted candidates", "Review candidates in Design plans or History and accept the alternatives you want to combine."),
    ),
    node("div", { class: "subsection-heading" }, node("h3", {}, "Saved assemblies")),
    assemblies.length ? node("div", { class: "assembly-list" }, ...assemblies.map(renderAssemblyCard)) : emptyState("No assemblies yet", "Accept at least one candidate, select it above, and create an assembled claim."),
  );
}

function renderAssemblyCandidateChoice(candidate) {
  const selected = ui.selectedAssemblyCandidateIds.has(candidate.id);
  const stream = ui.caseData.workstreams[candidate.workstream_id];
  return node("button", { type: "button", class: `candidate-choice ${selected ? "selected" : ""}`, onClick: () => { if (selected) ui.selectedAssemblyCandidateIds.delete(candidate.id); else ui.selectedAssemblyCandidateIds.add(candidate.id); render(); }, "aria-pressed": selected },
    node("span", { class: "choice-check" }, selected ? "✓" : "+"), node("div", {}, node("strong", {}, candidate.proposal.title), node("span", {}, `${stream ? stream.name : "Workstream"} · generation ${candidate.generation_number}`)),
  );
}

function openAssemblyModal() {
  const ids = [...ui.selectedAssemblyCandidateIds];
  if (!ids.length) return;
  const name = textInput("Name this assembled claim", { value: `Combined claim · ${ids.length} candidate${ids.length === 1 ? "" : "s"}` });
  openModal({ title: "Create assembled claim", subtitle: "Patent Braker will preserve all candidate provenance and stop for any overlapping edit conflict.", body: field("Assembly name", name), footer: node("div", { class: "modal-actions" }, button("Cancel", "button button-ghost", closeModal), button("Create assembly", "button button-primary", async () => {
    await guard(async () => {
      await api(`/api/cases/${encodeURIComponent(ui.caseId)}/assemblies`, { method: "POST", body: { name: name.value, candidate_ids: ids } });
      closeModal(); ui.selectedAssemblyCandidateIds.clear(); await refreshCase();
    });
  })) });
}

function renderAssemblyCard(assembly) {
  const unresolved = asArray(assembly.conflicts).filter((item) => item.resolution === "unresolved").length;
  return node("article", { class: `assembly-card ${assembly.accepted ? "accepted" : ""}` },
    node("header", { class: "assembly-head" }, node("div", {}, node("div", { class: "history-meta" }, statusBadge(assembly.status), node("span", {}, `${assembly.candidate_ids.length} candidates`), node("span", {}, `${assembly.conflicts.length} conflicts`)), node("h3", {}, assembly.name)),
      node("div", { class: "assembly-actions" }, unresolved ? button(`Resolve ${unresolved} conflict${unresolved === 1 ? "" : "s"}`, "button button-secondary", () => openAssemblyConflicts(assembly.id)) : null, !assembly.accepted ? button("Accept assembly", "button button-primary", () => acceptAssembly(assembly.id), { disabled: Boolean(unresolved) }) : node("span", { class: "accepted-mark" }, "✓ Accepted"))),
    node("div", { class: "clean-claim-card compact" }, node("p", { class: "claim-text clean" }, assembly.assembled_claim)),
    asArray(assembly.warnings).length ? node("div", { class: "notice warning" }, bulletList(assembly.warnings)) : null,
  );
}

function openAssemblyConflicts(assemblyId) {
  const assembly = ui.caseData.assemblies[assemblyId];
  const unresolved = asArray(assembly.conflicts).filter((item) => item.resolution === "unresolved");
  if (!unresolved.length) return;
  const body = node("div", { class: "conflict-list" }, ...unresolved.map((conflict, index) => node("article", { class: "conflict-card" },
    node("span", { class: "eyebrow" }, `Conflict ${index + 1}`), node("h3", {}, "Overlapping claim language"), node("blockquote", {}, conflict.original_text),
    node("div", { class: "conflict-options" },
      ...asArray(conflict.options).map((option) => node("button", { type: "button", class: "conflict-option", onClick: () => resolveConflict(assemblyId, conflict.id, "candidate", option.candidate_id) }, node("strong", {}, option.label), node("span", {}, option.replacement_text))),
      node("button", { type: "button", class: "conflict-option", onClick: () => resolveConflict(assemblyId, conflict.id, "original") }, node("strong", {}, "Keep original wording"), node("span", {}, conflict.original_text)),
      button("Write a custom resolution", "button button-secondary", () => openCustomConflict(assemblyId, conflict)),
    ),
  )));
  openModal({ title: "Resolve overlapping edits", subtitle: "Patent Braker never silently chooses between conflicting candidates. Select the exact wording to carry into the assembly.", body, wide: true });
}

function openCustomConflict(assemblyId, conflict) {
  const textarea = textArea("Enter the exact replacement claim wording", { rows: 6 });
  openModal({ title: "Custom conflict resolution", subtitle: `Original: ${truncate(conflict.original_text, 220)}`, body: field("Replacement wording", textarea), footer: node("div", { class: "modal-actions" }, button("Cancel", "button button-ghost", closeModal), button("Use custom wording", "button button-primary", () => resolveConflict(assemblyId, conflict.id, "custom", "", textarea.value))) });
}

async function resolveConflict(assemblyId, conflictId, resolution, candidateId = "", customText = "") {
  await guard(async () => {
    await api(`/api/cases/${encodeURIComponent(ui.caseId)}/assemblies/${encodeURIComponent(assemblyId)}/resolve`, { method: "POST", body: { conflict_id: conflictId, resolution, candidate_id: candidateId, custom_text: customText } });
    closeModal(); await refreshCase();
    const updated = ui.caseData.assemblies[assemblyId];
    if (updated && updated.conflicts.some((item) => item.resolution === "unresolved")) openAssemblyConflicts(assemblyId);
  });
}

async function acceptAssembly(assemblyId) {
  await guard(async () => {
    await api(`/api/cases/${encodeURIComponent(ui.caseId)}/assemblies/${encodeURIComponent(assemblyId)}/accept`, { method: "POST", body: {} });
    await refreshCase(); toast("Assembly accepted and available to evidence and filing-readiness workflows.", "success");
  });
}

function renderIntelligence() {
  const records = values(ui.caseData.strategic_reports).sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
  return node("section", { class: "content-section" },
    sectionHeading("Counsel + R&D", "Strategic Patent Intelligence", "Turn a multi-patent concern into claim-focus assessments, design-space openings, workstreams, experiments, evidence gaps, and review questions.", button("New strategic review", "button button-primary", openStrategicModal)),
    records.length ? node("div", { class: "report-list" }, ...records.map(renderStrategicReport)) : emptyState("No strategic brief yet", "Start with one to eight patent URLs and describe the real end goal and concern. The result is organized for both attorneys and technical teams.", button("Build strategic brief", "button button-primary", openStrategicModal)),
  );
}

function openStrategicModal() {
  const urls = textArea("One patent URL per line", { rows: 5, value: ui.caseData.source_url || "" });
  const goal = textArea("What must the product, process, or R&D program achieve?", { rows: 4 });
  const concern = textArea("What are you worried may be covered, blocked, or too close?", { rows: 4 });
  const preserve = textArea("Functions and performance that must be preserved", { rows: 3 });
  const constraints = textArea("Engineering, business, regulatory, cost, and timing constraints", { rows: 3 });
  const jurisdictions = textInput("Relevant jurisdictions");
  const timing = textInput("Decision or filing timing");
  openModal({ title: "Strategic Patent Intelligence", subtitle: "This opens a new comparison project anchored to the first patent and preserves a patent-by-patent report for the complete set.", body: node("div", { class: "form-stack" }, field("Patent URLs", urls), node("div", { class: "two-column" }, field("End goal", goal), field("Primary concern", concern)), field("Must preserve", preserve), field("Constraints", constraints), node("div", { class: "two-column" }, field("Jurisdictions", jurisdictions), field("Timing", timing))), footer: node("div", { class: "modal-actions" }, button("Cancel", "button button-ghost", closeModal), button("Build strategic brief", "button button-primary", () => { closeModal(); startStrategic({ urls: urls.value, goal: goal.value, concern: concern.value, preserve: preserve.value, constraints: constraints.value, jurisdictions: jurisdictions.value, timing: timing.value }); })), wide: true });
}

function renderStrategicReport(record) {
  const report = record.report;
  const recommendations = asArray(report.recommended_workstreams).map((item, index) => node(
    "article", { class: "recommendation-card" },
    node("span", { class: "recommendation-index" }, index + 1),
    node("h4", {}, item.name),
    node("p", {}, item.objective),
    node("p", { class: "muted" }, item.technical_direction),
    bulletList(item.validation_plan),
    button("Create plan from this", "button button-secondary button-small", () => openStrategyWorkstream(record.id, index, item)),
  ));
  const assessments = asArray(report.patent_assessments).map((item) => node(
    "article", { class: "assessment-card" },
    node("span", { class: "eyebrow" }, item.publication_number),
    node("h4", {}, item.title),
    node("p", {}, item.claim_focus),
    definitionRows([["Concern alignment", item.concern_alignment]]),
    node("div", { class: "three-column" },
      analysisCard("High-attention limitations", bulletList(item.high_attention_limitations)),
      analysisCard("Design-space openings", bulletList(item.design_space_openings)),
      analysisCard("Evidence gaps", bulletList(item.evidence_gaps)),
    ),
  ));
  const patternLines = asArray(report.cross_patent_patterns).map((item) => `${item.pattern} — ${item.engineering_implication}`);
  return node("article", { class: "report-card" },
    node("header", { class: "report-head" },
      node("div", {},
        node("span", { class: "eyebrow" }, `${record.patent_urls.length} patent${record.patent_urls.length === 1 ? "" : "s"} · ${formatDate(record.created_at)}`),
        node("h3", {}, "Strategic decision brief"),
      ),
      statusBadge("complete"),
    ),
    node("p", { class: "report-summary" }, report.executive_summary),
    node("div", { class: "report-columns" },
      analysisCard("Product goal interpretation", report.product_goal_interpretation),
      analysisCard("Next actions", bulletList(report.next_actions)),
    ),
    node("details", { class: "report-details", open: true },
      node("summary", {}, "Recommended design workstreams"),
      node("div", { class: "recommendation-grid" }, ...recommendations),
    ),
    node("details", { class: "report-details" },
      node("summary", {}, "Patent-by-patent assessments"),
      node("div", { class: "assessment-list" }, ...assessments),
    ),
    node("details", { class: "report-details" },
      node("summary", {}, "Cross-patent patterns and team questions"),
      node("div", { class: "analysis-grid" },
        analysisCard("Patterns", bulletList(patternLines), "full"),
        analysisCard("R&D experiments", bulletList(report.r_and_d_experiments)),
        analysisCard("Prior-art directions", bulletList(report.prior_art_search_directions)),
        analysisCard("Inventor questions", bulletList(report.inventor_questions)),
        analysisCard("Attorney questions", bulletList(report.attorney_questions)),
        analysisCard("Evidence gaps", bulletList(report.evidence_gaps)),
        analysisCard("Legal caution", report.legal_caution, "full"),
      ),
    ),
  );
}

function openStrategyWorkstream(reportId, recommendationIndex, recommendation) {
  if (!ui.caseData.analysis) return toast("Map the anchor claim first, then return here to connect the recommendation to exact design levers.", "error");
  const selected = new Set();
  const list = node("div", { class: "lever-modal-list" }, ...allComponents().map((item) => node("label", { class: `lever-checkbox ${item.granularity === "broad" ? "broad" : "atomic"}` }, node("input", { type: "checkbox", onChange: (event) => { if (event.target.checked) selected.add(item.id); else selected.delete(item.id); } }), node("span", { class: "lever-number" }, item.id), node("span", {}, item.short_name))));
  openModal({ title: recommendation.name, subtitle: "Connect the strategic recommendation to exact atomic and broad levers in the mapped anchor claim.", body: node("div", { class: "form-stack" }, node("p", {}, recommendation.objective), list), footer: node("div", { class: "modal-actions" }, button("Cancel", "button button-ghost", closeModal), button("Create design plan", "button button-primary", async () => {
    await guard(async () => {
      const response = await api(`/api/cases/${encodeURIComponent(ui.caseId)}/strategic/${encodeURIComponent(reportId)}/workstream`, { method: "POST", body: { recommendation_index: recommendationIndex, component_ids: [...selected] } });
      closeModal(); await refreshCase(false); ui.view = "workstreams"; render(); toast(`Created ${response.workstream.name}.`, "success");
    });
  })), wide: true });
}

function renderPriorArt() {
  const reports = values(ui.caseData.prior_art_reports).sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
  return node("section", { class: "content-section" },
    sectionHeading("Evidence workspace", "Prior-art discovery", "Plan and preserve patent and non-patent-literature leads, feature mappings, combinations, evidence gaps, and follow-up searches. Automated discovery is intentionally labeled non-exhaustive.", button("New evidence search", "button button-primary", openPriorArtModal)),
    reports.length ? node("div", { class: "report-list" }, ...reports.map(renderPriorArtReport)) : emptyState("No prior-art report yet", "Search the original claim, an accepted assembled claim, or custom invention language. Verify every source before relying on it.", button("Start evidence search", "button button-primary", openPriorArtModal)),
  );
}

function openPriorArtModal(prefill = {}) {
  const options = isPlainRecord(prefill) ? prefill : {};
  const assemblies = values(ui.caseData.assemblies).filter((item) => item.accepted);
  const basis = selectInput([["original_claim", "Original claim"], ["assembly", "Accepted assembled claim"], ["custom", "Custom language"]], options.basis || (assemblies.length ? "assembly" : "original_claim"));
  const assembly = selectInput([["", "Choose accepted assembly"], ...assemblies.map((item) => [item.id, item.name])], options.assembly_id || (assemblies[0]?.id || ""));
  const customClaim = textArea("Paste custom invention or claim language", { rows: 5, value: options.custom_claim || "" });
  const depth = selectInput([["quick", "Quick orientation"], ["standard", "Standard evidence search"], ["deep", "Deep search plan + evidence"]], options.depth || "standard");
  const focus = textArea("Optional focus: features, dates, assignees, classifications, industries, or known references", { rows: 4, value: options.focus || "" });
  const dynamic = node("div");
  const update = () => {
    dynamic.replaceChildren(basis.value === "assembly" ? field("Assembled claim", assembly) : basis.value === "custom" ? field("Custom language", customClaim) : node("p", { class: "notice" }, "The search will use the complete original claim."));
  };
  basis.addEventListener("change", update); update();
  openModal({ title: "Start prior-art discovery", subtitle: "Patent Braker uses live web search where the configured OpenAI model supports it. Results are leads—not a complete professional search.", body: node("div", { class: "form-stack" }, field("Search basis", basis), dynamic, field("Search depth", depth), field("What should the search emphasize?", focus)), footer: node("div", { class: "modal-actions" }, button("Cancel", "button button-ghost", closeModal), button("Search and organize evidence", "button button-primary", () => { const payload = { basis: basis.value, assembly_id: assembly.value, custom_claim: customClaim.value, depth: depth.value, custom_focus: focus.value }; closeModal(); startPriorArt(payload); })), wide: true });
}

async function startPriorArt(payload) {
  await guard(async () => {
    const response = await api(`/api/cases/${encodeURIComponent(ui.caseId)}/prior-art/discover`, { method: "POST", body: payload });
    trackJob(response.job_id, { onComplete: () => refreshCase() });
  });
}

function renderPriorArtReport(record) {
  const report = record.report;
  return node("article", { class: "report-card evidence-report" },
    node("header", { class: "report-head" }, node("div", {}, node("span", { class: "eyebrow" }, `${record.depth} · ${record.basis.replaceAll("_", " ")} · ${formatDate(record.created_at)}`), node("h3", {}, `${report.references.length} organized evidence lead${report.references.length === 1 ? "" : "s"}`)), node("div", { class: "report-actions" }, button("Add known reference", "button button-ghost button-small", () => openManualReference(record.id)), button("Find more", "button button-secondary button-small", () => openPriorArtModal({ basis: record.basis, assembly_id: record.assembly_id, depth: "deep", focus: asArray(report.follow_up_searches).join("\n") })) )),
    node("p", { class: "report-summary" }, report.search_scope),
    node("div", { class: "evidence-grid" }, ...asArray(report.references).map(renderReferenceCard)),
    node("details", { class: "report-details" }, node("summary", {}, "Search strategy and evidence gaps"), node("div", { class: "analysis-grid" }, analysisCard("Queries run", bulletList(report.queries_run)), analysisCard("Feature-to-reference analysis", bulletList(report.feature_to_reference_analysis)), analysisCard("Possible combinations", bulletList(report.possible_reference_combinations)), analysisCard("Missing evidence", bulletList(report.missing_evidence)), analysisCard("Follow-up searches", bulletList(report.follow_up_searches)), analysisCard("Search limitations", report.search_limitations, "full"))),
  );
}

function renderReferenceCard(reference) {
  return node("article", { class: `reference-card relevance-${reference.relevance}` },
    node("div", { class: "reference-meta" }, statusBadge(reference.relevance), node("span", {}, slugLabel(reference.source_type)), reference.identifier ? node("span", {}, reference.identifier) : null),
    node("h4", {}, reference.title),
    node("p", {}, reference.summary),
    definitionRows([["Publication", reference.publication_date], ["Priority", reference.priority_date], ["Author / applicant", reference.applicant_or_author], ["Novelty concern", reference.novelty_concern], ["Verification", reference.verification_notes]]),
    asArray(reference.mapped_features).length ? node("div", { class: "tag-row" }, ...reference.mapped_features.map((item) => node("span", { class: "tag" }, item))) : null,
    externalLink("Open source ↗", reference.url, "text-link"),
  );
}

function openManualReference(reportId) {
  const title = textInput("Reference title");
  const type = selectInput([["patent", "Patent"], ["patent_application", "Patent application"], ["paper", "Paper"], ["standard", "Standard"], ["product", "Product / public use"], ["web", "Web source"], ["other", "Other"]], "patent");
  const url = textInput("Direct source URL", { inputmode: "url" });
  const identifier = textInput("Publication, DOI, standard, or product identifier");
  const date = textInput("Publication date");
  const author = textInput("Applicant, assignee, author, or organization");
  const summary = textArea("What this source discloses", { rows: 4 });
  const features = textArea("Mapped claim features — one per line", { rows: 3 });
  const relevance = selectInput([["high", "High"], ["medium", "Medium"], ["low", "Low"], ["uncertain", "Uncertain"]], "uncertain");
  const concern = textArea("Why this source may matter to novelty or obviousness", { rows: 4 });
  const verify = textArea("What still needs to be verified", { rows: 3 });
  openModal({ title: "Add known evidence", subtitle: "Use this for examiner references, professional-search results, inventor disclosures, standards, papers, products, archived pages, or other known material.", body: node("div", { class: "form-stack" }, node("div", { class: "two-column" }, field("Title", title), field("Source type", type)), field("Direct URL", url), node("div", { class: "three-column" }, field("Identifier", identifier), field("Publication date", date), field("Author / applicant", author)), field("Summary", summary), field("Mapped features", features), field("Relevance", relevance), field("Novelty / obviousness concern", concern), field("Verification notes", verify)), footer: node("div", { class: "modal-actions" }, button("Cancel", "button button-ghost", closeModal), button("Add evidence", "button button-primary", async () => {
    await guard(async () => {
      await api(`/api/cases/${encodeURIComponent(ui.caseId)}/prior-art/${encodeURIComponent(reportId)}/references`, { method: "POST", body: { reference: { title: title.value, source_type: type.value, url: url.value, identifier: identifier.value, publication_date: date.value, priority_date: "", applicant_or_author: author.value, summary: summary.value, mapped_features: features.value.split(/\r?\n/).map((item) => item.trim()).filter(Boolean), relevance: relevance.value, novelty_concern: concern.value, verification_notes: verify.value } } });
      closeModal(); await refreshCase();
    });
  })), wide: true });
}

function renderFiling() {
  const packages = values(ui.caseData.filing_packages).sort((a, b) => b.version - a.version);
  const acceptedAssemblies = values(ui.caseData.assemblies).filter((item) => item.accepted);
  return node("section", { class: "content-section" },
    sectionHeading("Draft work product", "Patentability & Filing-Readiness", "Create a versioned counsel/inventor review package from an accepted assembled claim and selected evidence. The workflow measures unresolved support and evidence gaps—it never predicts or guarantees allowance.", acceptedAssemblies.length ? button("Build package", "button button-primary", openFilingBuildModal) : null),
    !acceptedAssemblies.length ? node("div", { class: "notice warning" }, "Accept an assembled claim before building a filing-readiness package.") : null,
    packages.length ? node("div", { class: "filing-list" }, ...packages.map(renderFilingPackage)) : emptyState("No filing-readiness package yet", "Accept an assembled claim, gather evidence, and build a structured draft package for inventor and attorney review.", acceptedAssemblies.length ? button("Build first package", "button button-primary", openFilingBuildModal) : null),
  );
}

function openFilingBuildModal(parentId = "", suggestedRequest = "") {
  const safeParentId = typeof parentId === "string" ? parentId : "";
  const safeRequest = typeof suggestedRequest === "string" ? suggestedRequest : "";
  const parent = safeParentId ? ui.caseData.filing_packages[safeParentId] : null;
  const assemblies = values(ui.caseData.assemblies).filter((item) => item.accepted);
  const assembly = selectInput(assemblies.map((item) => [item.id, item.name]), parent ? parent.assembly_id : (assemblies[0]?.id || ""));
  const reports = values(ui.caseData.prior_art_reports);
  const selectedReports = new Set(parent ? parent.prior_art_report_ids : reports.map((item) => item.id));
  const evidenceChoices = node("div", { class: "checkbox-list" }, ...(reports.length ? reports.map((item) => node("label", { class: "check-row" }, node("input", { type: "checkbox", checked: selectedReports.has(item.id), onChange: (event) => { if (event.target.checked) selectedReports.add(item.id); else selectedReports.delete(item.id); } }), node("span", {}, `${item.depth} search · ${item.report.references.length} references · ${formatDate(item.created_at)}`))) : [node("p", { class: "muted" }, "No prior-art report selected. The package will explicitly flag the evidence gap.")]));
  const context = textArea("Optional invention context, inventor facts, embodiments, test results, business objectives, or drafting preferences", { rows: 5 });
  const revision = textArea("Describe exactly what is wrong or what must improve", { rows: 5, value: safeRequest });
  openModal({ title: parent ? `Revise filing-readiness package v${parent.version}` : "Build Patentability & Filing-Readiness Package", subtitle: parent ? "A new version will be created. The prior version remains immutable." : "Creates draft claims, specification support, prior-art positions, and explicit unresolved review gates.", body: node("div", { class: "form-stack" }, field("Accepted assembled claim", assembly), field("Evidence reports", evidenceChoices), field("Additional invention context", context), parent ? field("Required revision", revision) : null), footer: node("div", { class: "modal-actions" }, button("Cancel", "button button-ghost", closeModal), button(parent ? "Create revised version" : "Build package", "button button-primary", () => { const path = parent ? `/api/cases/${encodeURIComponent(ui.caseId)}/filing/${encodeURIComponent(parent.id)}/revise` : `/api/cases/${encodeURIComponent(ui.caseId)}/filing/build`; const payload = { assembly_id: assembly.value, prior_art_report_ids: [...selectedReports], user_context: context.value, revision_request: revision.value }; closeModal(); startFiling(path, payload); })), wide: true });
}

async function startFiling(path, payload) {
  await guard(async () => {
    const response = await api(path, { method: "POST", body: payload });
    trackJob(response.job_id, { onComplete: () => refreshCase() });
  });
}

function renderFilingPackage(record) {
  const pkg = record.package;
  return node("article", { class: "filing-card" },
    node("header", { class: "filing-head" }, node("div", {}, node("span", { class: "eyebrow" }, `Version ${record.version} · ${formatDate(record.created_at)}`), node("h3", {}, pkg.invention_title), node("p", { class: "muted" }, pkg.invention_strategy)), node("div", { class: "filing-actions" }, button("Revise", "button button-primary", () => openFilingBuildModal(record.id)), button("Copy abstract", "button button-ghost button-small", () => copyText(pkg.abstract)))),
    node("div", { class: "readiness-row" }, ...asArray(pkg.readiness_dimensions).map((item) => node("div", { class: `readiness-item direction-${item.direction}` }, node("strong", {}, item.dimension), node("span", {}, item.detail)))),
    node("details", { class: "report-details", open: record.version === Math.max(...values(ui.caseData.filing_packages).map((item) => item.version)) }, node("summary", {}, "Claims and specification"),
      node("div", { class: "analysis-grid" },
        analysisCard("Independent claims", node("div", { class: "draft-list" }, ...asArray(pkg.independent_claims).map(renderDraftClaim)), "full"),
        analysisCard("Dependent claims", node("div", { class: "draft-list" }, ...asArray(pkg.dependent_claims).map(renderDraftClaim)), "full"),
        analysisCard("Abstract", pkg.abstract, "full"),
        analysisCard("Field", pkg.field), analysisCard("Background", pkg.background), analysisCard("Summary", pkg.summary, "full"),
        analysisCard("Detailed description outline", bulletList(pkg.detailed_description_outline)), analysisCard("Embodiments", bulletList(pkg.embodiments)), analysisCard("Alternative implementations", bulletList(pkg.alternative_implementations)), analysisCard("Drawing recommendations", bulletList(pkg.drawing_recommendations)),
      )),
    node("details", { class: "report-details" }, node("summary", {}, "Patentability positions and review gates"), node("div", { class: "analysis-grid" }, analysisCard("Technical differentiators", bulletList(pkg.technical_differentiators)), analysisCard("Prior-art dossier", bulletList(pkg.prior_art_dossier)), analysisCard("Novelty positions", bulletList(pkg.novelty_positions)), analysisCard("Nonobviousness positions", bulletList(pkg.nonobviousness_positions)), analysisCard("Enablement review", bulletList(pkg.enablement_review)), analysisCard("Written-description review", bulletList(pkg.written_description_review)), analysisCard("Unresolved blockers", bulletList(pkg.unresolved_blockers), "full"), analysisCard("Inventor questions", bulletList(pkg.inventor_questions)), analysisCard("Attorney questions", bulletList(pkg.attorney_questions)), analysisCard("Legal caution", pkg.legal_caution, "full"))),
    node("details", { class: "report-details" }, node("summary", {}, `Claim support matrix · ${pkg.support_matrix.length} rows`), node("div", { class: "support-table-wrap" }, renderSupportTable(pkg.support_matrix))),
    node("div", { class: "revision-actions" },
      node("span", { class: "muted small" }, "Improve this version:"),
      ...[
        "Expand prior-art coverage and identify the most important evidence gaps.",
        "Strengthen novelty distinctions against the closest references.",
        "Strengthen nonobviousness positions with technical motivations and counterarguments.",
        "Add enablement detail, prototype examples, parameter ranges, and failure handling.",
        "Improve written-description support and the claim-to-specification matrix.",
        "Expand the dependent-claim ladder with commercially useful fallback positions.",
        "Add alternative embodiments and implementation-neutral support.",
        "Resolve the listed blockers and clearly flag anything that still requires inventor or attorney input.",
      ].map((request, index) => button(["More prior art", "Stronger novelty", "Stronger nonobviousness", "More enablement", "Better support", "More dependent claims", "More embodiments", "Resolve blockers"][index], "button button-ghost button-small", () => openFilingBuildModal(record.id, request))),
      button("Describe another change", "button button-secondary button-small", () => openFilingBuildModal(record.id)),
    ),
  );
}

function renderDraftClaim(item) {
  return node("article", { class: "draft-claim" }, node("div", { class: "copy-row" }, node("strong", {}, item.label), button("Copy", "button button-ghost button-small", () => copyText(item.claim_text))), node("p", { class: "claim-text clean" }, item.claim_text), node("p", { class: "muted" }, item.strategic_purpose), node("small", {}, item.support_notes));
}

function renderSupportTable(rows) {
  return node("table", { class: "support-table" }, node("thead", {}, node("tr", {}, node("th", {}, "Claim element"), node("th", {}, "Specification support"), node("th", {}, "Figure support"), node("th", {}, "Gap / action"))), node("tbody", {}, ...asArray(rows).map((item) => node("tr", {}, node("td", {}, item.claim_element), node("td", {}, item.specification_support), node("td", {}, item.figure_support), node("td", {}, item.gap_or_action)))));
}

function openSettings() {
  const settings = ui.settings || {};
  const model = textInput("OpenAI model", { value: settings.model || "gpt-5.5" });
  const timeout = node("input", { type: "number", class: "input", min: "30", max: "600", value: settings.timeout_seconds || 180 });
  const tokens = node("input", { type: "number", class: "input", min: "1000", max: "32000", step: "1000", value: settings.max_output_tokens || 16000 });
  const patentTimeout = node("input", { type: "number", class: "input", min: "20", max: "180", value: settings.patent_timeout_seconds || 90 });
  const autosave = node("input", { type: "checkbox", checked: settings.autosave_sessions !== false });
  openModal({ title: "Settings", subtitle: "Changes are stored privately for this Ubuntu account. The API key remains in OpenAI_API_Key and is never shown here.", body: node("div", { class: "form-stack" }, field("OpenAI model", model), node("div", { class: "three-column" }, field("API timeout (seconds)", timeout), field("Maximum output tokens", tokens), field("Patent-page timeout", patentTimeout)), node("label", { class: "check-row" }, autosave, node("span", {}, "Autosave private project sessions")), node("div", { class: "notice" }, ui.status ? ui.status.api_key_message : "Checking API key…"), node("section", { class: "settings-cleanup" }, node("div", {}, node("strong", {}, "Local project history"), node("p", { class: "muted small" }, `${ui.recent.length} saved recent project${ui.recent.length === 1 ? "" : "s"}. Clearing this list does not remove the API key, settings, or exports.`)), button("Clear recent projects…", "button button-ghost button-small", () => { closeModal(); openClearRecentProjects(); }))), footer: node("div", { class: "modal-actions" }, button("Test AI connection", "button button-secondary", testConnection), button("Cancel", "button button-ghost", closeModal), button("Save settings", "button button-primary", async () => {
    await guard(async () => {
      const response = await api("/api/settings", { method: "POST", body: { model: model.value, timeout_seconds: Number(timeout.value), max_output_tokens: Number(tokens.value), patent_timeout_seconds: Number(patentTimeout.value), autosave_sessions: autosave.checked } });
      ui.settings = response.settings; closeModal(); toast("Settings saved.", "success"); render();
    });
  })) });
}

async function testConnection() {
  await guard(async () => {
    closeModal();
    const response = await api("/api/connection-test", { method: "POST", body: {} });
    trackJob(response.job_id, { onComplete: (result) => toast(result.message || "OpenAI connection succeeded.", "success") });
  });
}

async function boot() {
  await guard(async () => {
    const [status, settings, recent] = await Promise.all([api("/api/status"), api("/api/settings"), api("/api/recent-sessions")]);
    ui.status = status;
    ui.settings = settings;
    ui.recent = asArray(recent.sessions);
    const pathMatch = location.pathname.match(/^\/workbench\/([^/]+)/);
    if (pathMatch) {
      ui.caseId = decodeURIComponent(pathMatch[1]);
      try { await refreshCase(false); }
      catch (_) { ui.caseId = ""; ui.caseData = null; history.replaceState({}, "", "/"); }
    }
    render();
  });
}

window.addEventListener("popstate", () => {
  if (location.pathname === "/") goHome();
});

boot();
