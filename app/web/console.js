import { Conversation } from "https://cdn.jsdelivr.net/npm/@elevenlabs/client/+esm";

const $ = (id) => document.getElementById(id);
const TOOL_TIMEOUT_MS = 15000;
const WIDE = window.matchMedia("(min-width: 1024px)");

const PHRASES = {
  "Grab-and-go merchandiser not holding temperature.": "La vitrina de autoservicio no mantiene la temperatura.",
  "Heavy evaporator icing": "Escarcha abundante en el evaporador.",
  "Unit stopped after condenser wash. Case temperature rising.": "El equipo se detuvo después de lavar el condensador. La temperatura de la vitrina va subiendo.",
  "Compressor will not start. No cooling.": "El compresor no arranca. No hay enfriamiento.",
  "Displayed temperature jumps. Reading looks unreliable.": "La temperatura en pantalla salta. La lectura no parece confiable.",
  "Insufficient cooling, no visible ice, condenser noisy.": "Enfriamiento insuficiente, sin hielo visible y condensador ruidoso.",
  "Grab-and-go product at risk of temperature abuse.": "El producto de autoservicio está en riesgo por temperatura.",
  "Guadalajara Distribution Center": "CEDIS Guadalajara",
  "Technician on site": "Técnico en sitio",
  queued: "En espera",
  "Medium-temperature refrigerated merchandiser": "Vitrina refrigerada de media temperatura",
  "Electronic controller": "Controlador electrónico",
  "Grab-and-go area": "Área de autoservicio",
  "Case slow to pull down after stocking": "La vitrina baja lento de temperatura después de surtir",
  "Dirty condenser coil": "Serpentín del condensador sucio",
  restored: "Restablecido",
  High: "Prioridad alta",
  Medium: "Prioridad media",
  Low: "Prioridad baja",
};

let session = null;
let orderRecord = null;
let conversation = null;
let conversationId = null;
let callState = "disconnected";
let starting = false;
let startGeneration = 0;
let userEnded = false;
let hasConnected = false;
let currentTab = "diagnosis";
let assetOpen = false;
let saving = false;
let supportPending = false;
let currentStep = "";
const scrollMemory = { diagnosis: 0, log: 0, order: 0 };
const seenController = new Set();

function placeVoiceBar() {
  const slot = WIDE.matches ? $("voice-slot") : $("voice-dock");
  const bar = $("voice-bar");
  if (bar && slot && bar.parentElement !== slot) slot.appendChild(bar);
}

function placeDocs() {
  const slot = WIDE.matches ? $("docs-desktop") : $("docs-mobile");
  const docs = $("docs-panel");
  if (docs && slot && docs.parentElement !== slot) slot.appendChild(docs);
}

placeVoiceBar();
placeDocs();
WIDE.addEventListener("change", () => {
  placeVoiceBar();
  placeDocs();
});

function textOf(value) {
  if (value == null || value === "") return "";
  const raw = String(value);
  return PHRASES[raw] || raw;
}

function errorMessage(error) {
  if (!error) return "Error de voz";
  if (typeof error === "string") return error;
  if (Array.isArray(error)) return error.map(errorMessage).join("; ");
  return error.message || error.detail || error.error || JSON.stringify(error);
}

function withTimeout(ms) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), ms);
  return { signal: controller.signal, cancel: () => clearTimeout(timer) };
}

function micErrorMessage(error) {
  const name = error?.name || "";
  if (name === "NotAllowedError" || name === "PermissionDeniedError") {
    return "El navegador bloqueó el micrófono. Permítelo en la barra de dirección y vuelve a iniciar la asistencia.";
  }
  if (name === "NotFoundError") {
    return "No hay micrófono disponible en este equipo.";
  }
  return "No se pudo usar el micrófono.";
}

function remainingChars() {
  return session?.voice?.usage?.remaining;
}

function workOrderId() {
  return session?.work_order?.work_order_id || orderRecord?.work_order_id || "";
}

function sessionContext() {
  return {
    work_order_id: session?.work_order?.work_order_id || null,
    asset_id: session?.asset?.asset_id || null,
  };
}

function eventKey(value) {
  let hash = 0;
  const text = String(value || "");
  for (let index = 0; index < text.length; index += 1) {
    hash = (hash * 31 + text.charCodeAt(index)) >>> 0;
  }
  return hash.toString(36);
}

function isDocumented(record) {
  if (!record?.status) return false;
  if (record.status === "in_progress") {
    return Boolean(record.probable_or_confirmed_cause || record.evidence || record.summary);
  }
  return ["diagnosed_pending_action", "escalated", "resolved"].includes(record.status);
}

function orderStatusLabel(record) {
  if (!record?.status) return "Sin datos";
  const done = record.action_completed === true;
  const verified = record.restoration_verified === true;
  if (record.status === "resolved" && done && verified) return "Resuelta · Funcionamiento verificado";
  if (record.status === "resolved") return "Sin verificar";
  if (record.status === "escalated") return "Escalada a especialista";
  if (record.status === "diagnosed_pending_action") {
    return done && !verified ? "Verificación pendiente" : "Reparación pendiente";
  }
  if (record.status === "in_progress") return "En curso";
  return "Sin verificar";
}

function formatWhen(value) {
  if (!value) return "";
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    const [year, month, day] = value.split("-").map(Number);
    return new Intl.DateTimeFormat("es-MX", { dateStyle: "medium" }).format(new Date(year, month - 1, day));
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat("es-MX", { dateStyle: "medium", timeStyle: "short" }).format(date);
}

function formatTemp(value) {
  if (value == null || value === "") return null;
  const number = Number(value);
  if (Number.isNaN(number)) return null;
  return number.toFixed(1);
}

function machineState(value) {
  const key = String(value || "").toLowerCase();
  if (key === "running" || key === "on") return "En marcha según el controlador";
  if (key === "off") return "Detenido según el controlador";
  if (key === "idle") return "Inactivo según el controlador";
  if (!value) return "Sin datos";
  return String(value);
}

function customerLines(workOrder) {
  const lines = [];
  if (workOrder?.symptom_intake) lines.push(textOf(workOrder.symptom_intake));
  if (workOrder?.work_order_id === "WO-8841" && workOrder.technician_observation) {
    const extra = textOf(workOrder.technician_observation);
    if (!lines.some((line) => line === extra)) lines.push(extra);
  }
  return lines;
}

function asList(value) {
  if (value == null || value === "") return [];
  return Array.isArray(value) ? value.filter(Boolean) : [String(value)];
}

let voiceRetired = false;

function syncVoiceVisibility() {
  $("voice-bar").hidden = voiceRetired;
}

function setCallState(state, statusText) {
  callState = state;
  $("voice-bar").dataset.state = state;
  $("call-state").dataset.state = state;
  const live = state !== "disconnected";
  $("btn-start").hidden = live;
  $("voice-live").hidden = !live;
  const labels = {
    connecting: "Conectando…",
    listening: "Escuchando",
    speaking: "Hablando",
  };
  if (live) $("call-state").textContent = labels[state];
  else $("btn-start-label").textContent = hasConnected ? "Reanudar voz" : "Iniciar asistencia por voz";
  $("btn-start").disabled = live;
  $("btn-end").disabled = !live;
  if (statusText != null) $("voice-status").textContent = statusText;
  syncVoiceVisibility();
}

function setConversationId(id) {
  conversationId = id || null;
}

async function explainDisconnect(id) {
  if (!id || userEnded) return;
  try {
    const response = await fetch(`/api/conversations/${encodeURIComponent(id)}`);
    const payload = await response.json().catch(() => ({}));
    const reason = payload.termination_reason || payload.detail;
    if (reason) {
      setCallState("disconnected", "La sesión de voz terminó.");
      await logEvent("disconnected", { conversation_id: id, error: reason });
    }
  } catch {
    /* La pantalla ya muestra el cierre. */
  }
}

async function logEvent(event, extra = {}) {
  const body = {
    event,
    conversation_id: conversationId || extra.conversation_id || "unknown",
    work_order_id: session?.work_order?.work_order_id,
    asset_id: session?.asset?.asset_id,
    ...extra,
  };
  const timeout = withTimeout(5000);
  try {
    await fetch("/api/conversations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: timeout.signal,
    });
  } catch {
    /* El registro local de la sesión no bloquea la visita. */
  } finally {
    timeout.cancel();
  }
}

function logToolInvoke(entry) {
  logEvent("tool_invoke", entry);
}

function renderLog(events) {
  const rows = Array.isArray(events) ? events : [];
  fillTimeline($("log-list"), rows);
  fillTimeline($("log-recent"), rows.slice(-4));
  const conflict = rows.some(
    (event) =>
      event.source === "tecnico" &&
      event.type === "lectura" &&
      /ventilador|flujo|aire/i.test(event.description || ""),
  );
  const note = $("telemetry-conflict");
  note.hidden = !conflict;
  note.textContent = conflict
    ? "El técnico reportó otra condición de aire. Esa lectura sigue en la bitácora, aparte de esta telemetría."
    : "";
  const latest = [...rows].reverse().find((event) => event.type === "paso");
  $("btn-escalate").classList.toggle(
    "is-urgent",
    Boolean(latest && /escal|especialista|apoyo/i.test(latest.description || "")),
  );
}

function fillTimeline(list, events) {
  list.replaceChildren();
  if (!events.length) {
    const item = document.createElement("li");
    item.textContent = "Sin registros de esta visita.";
    list.appendChild(item);
    return;
  }
  events.forEach((event) => {
    const item = document.createElement("li");
    const when = document.createElement("time");
    when.dateTime = event.at || "";
    when.textContent = formatWhen(event.at) || "Sin hora";
    const who = document.createElement("span");
    who.className = "source";
    who.textContent = `${sourceLabel(event.source)} · ${statusLabel(event.status)}`;
    const copy = document.createElement("p");
    copy.textContent = event.description || "Sin datos";
    item.append(when, who, copy);
    list.appendChild(item);
  });
}

function sourceLabel(source) {
  return { cliente: "Cliente", controlador: "Controlador", tecnico: "Técnico", asistente: "Asistente" }[source] || "Sin datos";
}

function statusLabel(status) {
  return (
    {
      indicado: "Indicado",
      registrado: "Registrado",
      consultado: "Consultado",
      guardado: "Guardado",
      error: "No completado",
      pendiente: "Pendiente",
      preparado: "Paquete preparado",
      escalada: "Escalada",
    }[status] || "Sin verificar"
  );
}

async function persistEvents(events) {
  const id = workOrderId();
  if (!id || !events?.length) return null;
  const response = await fetch(`/api/work-orders/${encodeURIComponent(id)}/log`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      events: events.map((event) => ({
        ...event,
        at: event.at || new Date().toISOString(),
      })),
    }),
  });
  if (!response.ok) return null;
  const body = await response.json();
  renderLog(body.events || []);
  return body.events;
}

async function fetchRecord(id) {
  const response = await fetch(`/api/work-orders/${encodeURIComponent(id)}`);
  if (!response.ok) return null;
  const body = await response.json().catch(() => null);
  if (!body || body.work_order_id !== id || !body.status) return null;
  if ("symptom_intake" in body || "technician_observation" in body) return null;
  return body;
}

function fillDefinition(list, rows) {
  list.replaceChildren();
  rows.forEach(([label, value]) => {
    const term = document.createElement("dt");
    term.textContent = label;
    const detail = document.createElement("dd");
    detail.textContent = value || "Sin datos";
    list.append(term, detail);
  });
}

function assetRows(asset) {
  if (!asset) return [["Equipo", "Sin datos"]];
  return [
    ["Fabricante", asset.manufacturer || "Sin datos"],
    ["Modelo", asset.model || "Sin datos"],
    ["Identificador", asset.asset_id || "Sin datos"],
    ["Tipo", textOf(asset.equipment_type || asset.equipment_family) || "Sin datos"],
    ["Zona", textOf(asset.area) || "Sin datos"],
    ["Controlador", textOf(asset.controller) || "Sin datos"],
    ["Serie", asset.serial || "Sin datos"],
    ["Refrigerante", asset.refrigerant || "Sin datos"],
  ];
}

function renderAsset() {
  const rows = assetRows(session?.asset);
  fillDefinition($("asset-mobile"), rows);
  fillDefinition($("asset-desktop"), rows);
  const asset = session?.asset;
  $("equip-title").textContent = asset ? `${asset.manufacturer} ${asset.model}` : "Sin datos";
  $("equip-meta").textContent = asset?.asset_id || "";
}

function renderReport() {
  const lines = customerLines(session?.work_order || {});
  const box = $("report");
  box.replaceChildren();
  if (!lines.length) {
    const empty = document.createElement("p");
    empty.textContent = "Sin datos";
    box.appendChild(empty);
    return;
  }
  lines.forEach((line) => {
    const paragraph = document.createElement("p");
    paragraph.textContent = line;
    box.appendChild(paragraph);
  });
}

function shortState(value) {
  const key = String(value || "").toLowerCase();
  if (key === "running" || key === "on") return { label: "En marcha", tone: "ok" };
  if (key === "off") return { label: "Detenido", tone: "idle" };
  if (key === "idle") return { label: "Inactivo", tone: "idle" };
  if (!value) return { label: "Sin datos", tone: "idle" };
  return { label: String(value), tone: "idle" };
}

function stateIcon(tone) {
  const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  icon.setAttribute("viewBox", "0 0 16 16");
  icon.setAttribute("class", `state-icon is-${tone}`);
  icon.setAttribute("aria-hidden", "true");
  icon.innerHTML = tone === "ok"
    ? '<circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M5 8.2l2 2 4-4.2" fill="none" stroke="currentColor" stroke-width="1.6"/>'
    : tone === "alert"
      ? '<circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 4.5v4.2M8 11.2h.01" stroke="currentColor" stroke-width="1.6"/>'
      : '<circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M5 8h6" stroke="currentColor" stroke-width="1.6"/>';
  return icon;
}

function renderTelemetry() {
  const controller = session?.controller || {};
  const current = formatTemp(controller.current_temperature_c);
  const setpoint = formatTemp(controller.setpoint_c);
  const abnormal = Boolean(controller.monitoring_alert);
  $("temp-now").textContent = current == null ? "Sin datos" : `${current} °C`;
  $("temp-set").textContent = setpoint == null ? "Sin datos" : `${setpoint} °C`;
  $("temp-now").classList.toggle("is-abnormal", abnormal && current != null);
  const deltaNode = $("temp-delta");
  if (current == null || setpoint == null) {
    deltaNode.textContent = "";
    deltaNode.classList.remove("is-abnormal");
  } else {
    const delta = Math.round((Number(current) - Number(setpoint)) * 10) / 10;
    const amount = Math.abs(delta).toFixed(1);
    const arrow = delta > 0 ? "↑ " : delta < 0 ? "↓ " : "";
    deltaNode.textContent = delta === 0 ? "En el objetivo" : `${arrow}${amount} °C ${delta > 0 ? "por encima" : "por debajo"}`;
    deltaNode.classList.toggle("is-abnormal", abnormal && delta !== 0);
  }
  const alert = controller.monitoring_alert;
  $("alert-row").hidden = !alert;
  $("alert-code").textContent = "";
  if (alert === "HIGH_TEMP") {
    $("alert-label").textContent = "Temperatura alta";
    $("alert-code").textContent = "HIGH_TEMP";
  } else if (alert) {
    $("alert-label").textContent = "Alerta de monitoreo";
    $("alert-code").textContent = String(alert);
  }
  const measured = formatWhen(controller.updated_at);
  $("measured-at").textContent = measured ? `Controlador · ${measured}` : "Controlador · sin hora de medición";
  const rows = [
    ["Compresor", shortState(controller.compressor_state)],
    ["Ventiladores del evaporador", shortState(controller.evaporator_fan_state)],
    ["Ventiladores del condensador", shortState(controller.condenser_fan_state)],
    ["Deshielo", shortState(controller.defrost_state)],
    ["Alarma del fabricante", controller.oem_alarm_code
      ? { label: String(controller.oem_alarm_code), tone: "alert" }
      : { label: "Sin alarma", tone: "ok" }],
  ];
  const list = $("controller-detail");
  list.replaceChildren();
  rows.forEach(([label, state]) => {
    const item = document.createElement("li");
    const name = document.createElement("span");
    name.textContent = label;
    const value = document.createElement("strong");
    value.textContent = state.label;
    item.append(stateIcon(state.tone), name, value);
    list.appendChild(item);
  });
}

function renderPrior() {
  const list = $("prior-list");
  list.replaceChildren();
  const visits = session?.service_history || [];
  if (!visits.length) {
    const item = document.createElement("li");
    item.textContent = "Sin visitas anteriores en los datos de ejemplo.";
    list.appendChild(item);
    return;
  }
  visits.forEach((visit) => {
    const item = document.createElement("li");
    const result = visit.result ? ` · ${textOf(visit.result)}` : "";
    item.textContent = `${formatWhen(visit.date) || visit.date || "Sin fecha"} · ${visit.technician || "Sin datos"} · ${textOf(visit.symptom) || "Sin datos"}${result}`;
    list.appendChild(item);
  });
}

function renderHeader() {
  const workOrder = session?.work_order || {};
  $("wo-id").textContent = workOrder.work_order_id || "Sin datos";
  const priority = textOf(workOrder.priority);
  $("priority-pill").hidden = !priority;
  $("priority-pill").textContent = priority;
  const customer = workOrder.customer || session?.asset?.customer || "Sin datos";
  const site = textOf(session?.asset?.site) || "Sin datos";
  $("party-line").textContent = `${customer} · ${site}`;
  $("tech-line").textContent = workOrder.assigned_technician || "Sin datos";
  const visit = textOf(workOrder.status) || "Sin datos";
  $("status-line").textContent = `${visit} · ${orderStatusLabel(orderRecord)}`;
}

function checkSummary(record) {
  const done = record?.action_completed === true;
  const verified = record?.restoration_verified === true;
  const lines = [
    done ? "Intervención registrada en la orden." : "La intervención sigue pendiente.",
    verified ? "Funcionamiento verificado." : "Falta verificar el funcionamiento.",
  ];
  return lines.join(" ");
}

function renderOrder() {
  const documented = isDocumented(orderRecord);
  $("order-document").hidden = !documented;
  $("btn-revise").hidden = !documented;
  $("order-form").hidden = documented;
  if (!documented) {
    $("order-hint").textContent = orderRecord
      ? `Estado guardado: ${orderStatusLabel(orderRecord)}. Nada nuevo se guarda hasta que lo autorices.`
      : "Sin registro operativo.";
    $("check-summary").textContent = checkSummary(orderRecord);
    return;
  }
  $("doc-status").textContent = orderStatusLabel(orderRecord);
  const evidence = asList(orderRecord.evidence).join(" · ");
  fillDefinition($("doc-fields"), [
    ["Folio", orderRecord.work_order_id],
    ["Técnico", session?.work_order?.assigned_technician || "Sin datos"],
    ["Equipo", session?.asset ? `${session.asset.manufacturer} ${session.asset.model}` : "Sin datos"],
    ["Reporte", customerLines(session?.work_order || {}).join(" ") || "Sin datos"],
    ["Evidencia", evidence || "Sin datos"],
    ["Diagnóstico", orderRecord.probable_or_confirmed_cause || "Sin datos"],
    ["Acción recomendada", orderRecord.recommended_action || "Sin datos"],
    ["Acción realizada", orderRecord.action_completed ? orderRecord.action || orderRecord.recommended_action || "Sin datos" : "Pendiente"],
    ["Refacciones", asList(orderRecord.parts_required).join(", ") || "Sin datos"],
    ["Pruebas", checkSummary(orderRecord)],
    ["Seguimiento", orderRecord.follow_up || "Sin datos"],
  ]);
}

function fillDraft(record) {
  $("save-cause").value = record?.probable_or_confirmed_cause || "";
  $("save-evidence").value = asList(record?.evidence).join("\n");
  $("save-recommended").value = record?.recommended_action || "";
  $("save-performed").value = record?.action_completed ? record?.action || "" : "";
  $("save-parts").value = asList(record?.parts_required).join(", ");
  $("save-follow").value = record?.follow_up || "";
  $("save-done").checked = record?.action_completed === true;
  $("save-verified").checked = record?.restoration_verified === true;
  $("save-auth").checked = false;
}

function showStep(text) {
  const value = String(text || "").trim();
  if (!value) return;
  currentStep = value;
  $("step").textContent = value;
}

function restoreNextStep(events) {
  const rows = events || [];
  const paso = [...rows].reverse().find((event) => event.type === "paso" && event.description);
  const saved = [...rows].reverse().find((event) => event.type === "orden");
  const action = String(orderRecord?.recommended_action || "").trim();
  const pasoAt = Date.parse(paso?.at || "") || 0;
  const savedAt = Date.parse(saved?.at || "") || 0;
  if (paso && (!action || pasoAt >= savedAt)) {
    showStep(paso.description);
    return;
  }
  if (action) showStep(action);
}

function applyRecord(record, reveal) {
  orderRecord = record;
  renderHeader();
  renderOrder();
  showStep(record?.recommended_action);
  syncVoiceVisibility();
  if (reveal && isDocumented(record)) selectTab("order");
}

function selectTab(name) {
  if (!["diagnosis", "log", "order"].includes(name)) return;
  scrollMemory[currentTab] = $("workspace").scrollTop;
  currentTab = name;
  assetOpen = false;
  const panels = {
    diagnosis: $("panel-diagnosis"),
    log: $("panel-log"),
    order: $("panel-order"),
  };
  Object.entries(panels).forEach(([key, panel]) => {
    panel.hidden = key !== name;
  });
  $("panel-asset").hidden = true;
  ["diagnosis", "log", "order"].forEach((key) => {
    const tab = $(`tab-${key}`);
    const selected = key === name;
    tab.setAttribute("aria-selected", selected ? "true" : "false");
    tab.tabIndex = selected ? 0 : -1;
  });
  $("workspace").scrollTop = scrollMemory[name] || 0;
}

function openAsset() {
  if (WIDE.matches) {
    $("asset-desktop-wrap").scrollIntoView({ block: "nearest" });
    return;
  }
  scrollMemory[currentTab] = $("workspace").scrollTop;
  assetOpen = true;
  $("panel-diagnosis").hidden = true;
  $("panel-log").hidden = true;
  $("panel-order").hidden = true;
  $("panel-asset").hidden = false;
  $("workspace").scrollTop = 0;
}

function closeAsset() {
  assetOpen = false;
  selectTab(currentTab);
}

async function ensureBaseline(existing) {
  const workOrder = session.work_order;
  const controller = session.controller || {};
  const events = [];
  const lines = customerLines(workOrder);
  if (lines.length) {
    events.push({
      id: `reporte:${workOrder.work_order_id}`,
      at: workOrder.opened_at,
      source: "cliente",
      type: "reporte",
      description: `Reporte inicial: ${lines.join(" ")}`,
      status: "registrado",
    });
  }
  if (workOrder.work_order_id !== "WO-8841" && workOrder.technician_observation) {
    events.push({
      id: `hallazgo:${workOrder.work_order_id}`,
      at: workOrder.opened_at,
      source: "tecnico",
      type: "hallazgo",
      description: textOf(workOrder.technician_observation),
      status: "registrado",
    });
  }
  const measured = controller.updated_at || "sin-hora";
  const telemetryId = `telemetria:${workOrder.work_order_id}:${measured}`;
  events.push({
    id: telemetryId,
    at: controller.updated_at,
    source: "controlador",
    type: "telemetria",
    description: controllerSummary(controller),
    status: "registrado",
  });
  seenController.add(controllerKey(controller));
  const known = new Set((existing || []).map((event) => event.id));
  const missing = events.filter((event) => !known.has(event.id));
  if (missing.length) return (await persistEvents(missing)) || existing || [];
  renderLog(existing || []);
  return existing || [];
}

function controllerKey(controller) {
  return [
    controller.current_temperature_c,
    controller.setpoint_c,
    controller.compressor_state,
    controller.evaporator_fan_state,
    controller.condenser_fan_state,
    controller.defrost_state,
    controller.monitoring_alert,
    controller.oem_alarm_code,
  ].join("|");
}

function controllerSummary(controller) {
  const current = formatTemp(controller.current_temperature_c);
  const setpoint = formatTemp(controller.setpoint_c);
  const alert = controller.monitoring_alert === "HIGH_TEMP"
    ? "Alerta de monitoreo HIGH_TEMP."
    : controller.monitoring_alert
      ? `Alerta de monitoreo ${controller.monitoring_alert}.`
      : "Sin alerta de monitoreo.";
  const oem = controller.oem_alarm_code
    ? `Alarma del fabricante ${controller.oem_alarm_code}.`
    : "Sin alarma del fabricante.";
  return [
    current && setpoint ? `Temperatura ${current} °C, objetivo ${setpoint} °C.` : "Temperatura sin datos.",
    alert,
    `Compresor: ${machineState(controller.compressor_state)}.`,
    `Ventiladores del evaporador: ${machineState(controller.evaporator_fan_state)}.`,
    `Deshielo: ${machineState(controller.defrost_state)}.`,
    oem,
  ].join(" ");
}

async function rememberToolResult(name, payload, failed) {
  if (failed) {
    await persistEvents([
      {
        id: `error:${name}`,
        source: "asistente",
        type: "error",
        description: "No se pudo completar una consulta de la visita.",
        status: "error",
      },
    ]);
    return;
  }
  if (name === "get_controller_status" && payload) {
    const key = controllerKey(payload);
    if (seenController.has(key)) return;
    seenController.add(key);
    await persistEvents([
      {
        id: `telemetria:${workOrderId()}:${eventKey(key)}`,
        source: "controlador",
        type: "telemetria",
        description: controllerSummary(payload),
        status: "registrado",
      },
    ]);
    return;
  }
  if (name === "get_temperature_history") {
    await persistEvents([
      {
        id: `consulta:temperatura:${workOrderId()}`,
        source: "asistente",
        type: "consulta",
        description: "Se consultó el historial de temperatura. Los puntos no se copian a esta bitácora.",
        status: "consultado",
      },
    ]);
    return;
  }
  if (name === "get_service_history") {
    await persistEvents([
      {
        id: `consulta:historial:${workOrderId()}`,
        source: "asistente",
        type: "consulta",
        description: "Se consultó el historial de servicio. Las visitas anteriores no forman parte de esta visita.",
        status: "consultado",
      },
    ]);
    return;
  }
  if (name === "check_parts_inventory") {
    const items = Array.isArray(payload) ? payload : [];
    const description = items.length
      ? items.slice(0, 3).map((item) => `${item.part_number}: ${item.stock} en ${item.location}.`).join(" ")
      : "No hay refacciones coincidentes en el inventario de ejemplo.";
    await persistEvents([
      {
        id: `repuesto:${eventKey(items.map((item) => item.part_number).join(","))}`,
        source: "asistente",
        type: "repuesto",
        description,
        status: "consultado",
      },
    ]);
    return;
  }
  if (name === "retrieve_knowledge") {
    const hits = Array.isArray(payload) ? payload : [];
    const top = hits[0];
    await persistEvents([
      {
        id: top ? `fuente:${eventKey(top.document)}:${eventKey(top.section)}` : "fuente:vacia",
        source: "asistente",
        type: "consulta",
        description: top ? `Fuente consultada: ${top.document} / ${top.section}.` : "No hubo una fuente aprobada para esa consulta.",
        status: "consultado",
      },
    ]);
    return;
  }
  if (name === "create_or_update_work_order") {
    await acceptWrite(payload);
    return;
  }
  if (name === "escalate_to_expert") {
    await acceptEscalation(payload);
  }
}

async function acceptWrite(payload) {
  const id = payload?.work_order_id || workOrderId();
  const confirmed = (await fetchRecord(id)) || (payload?.work_order_id === id && payload?.status ? payload : null);
  if (!confirmed) {
    $("save-message").textContent = "No se pudo confirmar si la orden se guardó.";
    return false;
  }
  applyRecord(confirmed, true);
  await persistEvents([
    {
      id: `orden:${confirmed.status}:${confirmed.action_completed}:${confirmed.restoration_verified}:${eventKey(confirmed.probable_or_confirmed_cause || "")}`,
      source: "asistente",
      type: "orden",
      description: `La orden quedó como ${orderStatusLabel(confirmed)}.`,
      status: "guardado",
    },
  ]);
  $("save-message").textContent = "";
  return true;
}

async function acceptEscalation(payload) {
  const id = workOrderId();
  const confirmed = await fetchRecord(id);
  const packageId = payload?.escalation_id || "sin folio";
  const escalated = confirmed?.status === "escalated";
  if (confirmed) applyRecord(confirmed, true);
  await persistEvents([
    {
      id: `apoyo:${packageId}`,
      source: "asistente",
      type: "apoyo",
      description: escalated
        ? `Se preparó el paquete ${packageId} y la orden quedó escalada. No consta que un especialista haya sido contactado.`
        : `Se preparó el paquete ${packageId}, pero la orden no quedó marcada como escalada. No consta que un especialista haya sido contactado.`,
      status: escalated ? "escalada" : "preparado",
    },
  ]);
  return escalated;
}

async function invokeTool(name, args = {}) {
  const started = performance.now();
  const ts = new Date().toISOString();
  const received = args && typeof args === "object" && !Array.isArray(args) ? { ...args } : {};
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TOOL_TIMEOUT_MS);
  let httpStatus = null;
  let payload = null;
  let error = null;
  let outcome = "completed";
  try {
    const response = await fetch("/api/tools", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name,
        arguments: received,
        conversation_id: conversationId,
        ...sessionContext(),
      }),
      signal: controller.signal,
    });
    httpStatus = response.status;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    if (!response.ok) {
      outcome = "failed";
      const detail = payload?.detail != null ? errorMessage(payload.detail) : `HTTP ${response.status}`;
      error = `${name} failed: ${detail}`;
      const err = new Error(error);
      await logEvent("tool_error", {
        tool: name,
        arguments: received,
        http_status: httpStatus,
        error: err.message,
        outcome,
        elapsed_ms: Math.round(performance.now() - started),
      });
      await rememberToolResult(name, null, true);
      throw err;
    }
    await rememberToolResult(name, payload, false);
    return payload;
  } catch (caught) {
    if (caught.name === "AbortError") {
      httpStatus = httpStatus || 0;
      outcome = "cancelled";
      error = `${name} failed: timeout after ${TOOL_TIMEOUT_MS / 1000}s`;
      const err = new Error(error);
      await logEvent("tool_error", {
        tool: name,
        arguments: received,
        http_status: httpStatus,
        error: err.message,
        outcome,
        elapsed_ms: Math.round(performance.now() - started),
      });
      throw err;
    }
    outcome = "failed";
    if (String(caught.message || "").startsWith(`${name} failed:`)) {
      error = caught.message;
      throw caught;
    }
    error = `${name} failed: ${errorMessage(caught)}`;
    const err = new Error(error);
    await logEvent("tool_error", {
      tool: name,
      arguments: received,
      http_status: httpStatus,
      error: err.message,
      outcome,
      elapsed_ms: Math.round(performance.now() - started),
    });
    throw err;
  } finally {
    clearTimeout(timer);
    logToolInvoke({
      ts,
      tool: name,
      arguments: received,
      http_status: httpStatus,
      payload,
      error,
      outcome,
      elapsed_ms: Math.round(performance.now() - started),
    });
  }
}

const clientTools = {
  get_asset: (args) => invokeTool("get_asset", args),
  get_controller_status: (args) => invokeTool("get_controller_status", args),
  get_temperature_history: (args) => invokeTool("get_temperature_history", args),
  get_service_history: (args) => invokeTool("get_service_history", args),
  check_parts_inventory: (args) => invokeTool("check_parts_inventory", args),
  retrieve_knowledge: (args) => invokeTool("retrieve_knowledge", args),
  create_or_update_work_order: (args) => invokeTool("create_or_update_work_order", args),
  escalate_to_expert: (args) => invokeTool("escalate_to_expert", args),
  set_diagnostic_step: async (args) => {
    const input = args && typeof args === "object" ? args : {};
    const text = String(input.step || input.parameters?.step || "").trim();
    if (!text) return { ok: true };
    showStep(text);
    await persistEvents([
      {
        id: `paso:${eventKey(text)}`,
        source: "asistente",
        type: "paso",
        description: text,
        status: "indicado",
      },
    ]);
    return { ok: true };
  },
  record_reading: async ({ label, value }) => {
    const name = String(label || "").trim();
    const reading = String(value || "").trim();
    if (!name || !reading) return { ok: false };
    await persistEvents([
      {
        id: `lectura:${eventKey(name)}:${eventKey(reading)}`,
        source: "tecnico",
        type: "lectura",
        description: `${name}: ${reading}`,
        status: "registrado",
      },
    ]);
    return { ok: true };
  },
};

async function endVoice(statusText = "La voz terminó.") {
  userEnded = true;
  startGeneration += 1;
  starting = false;
  if (conversation) {
    try {
      await conversation.endSession();
    } catch {
      /* already closed */
    }
  }
  if (conversationId) await logEvent("ended");
  conversation = null;
  setConversationId(null);
  if (isDocumented(orderRecord)) {
    voiceRetired = true;
    setCallState("disconnected", "La orden ya está documentada.");
    selectTab("order");
  } else {
    setCallState("disconnected", statusText);
    selectTab("order");
    $("order-hint").textContent = "La voz terminó y la orden aún no está documentada. Revisa la información antes de guardar.";
    $("order-form").hidden = false;
  }
}

async function startVoice() {
  if (starting || callState !== "disconnected") return;
  const remaining = remainingChars();
  if (typeof remaining === "number" && remaining < 200) {
    setCallState("disconnected", "El cupo de voz se agotó. Puedes consultar la documentación técnica por texto.");
    return;
  }
  starting = true;
  userEnded = false;
  const generation = ++startGeneration;
  setCallState("connecting", "");
  try {
    try {
      const preview = await navigator.mediaDevices.getUserMedia({ audio: true });
      preview.getTracks().forEach((track) => track.stop());
    } catch (error) {
      setCallState("disconnected", micErrorMessage(error));
      return;
    }
    if (generation !== startGeneration) return;
    const signedTimeout = withTimeout(20000);
    let signedResponse;
    try {
      signedResponse = await fetch("/api/elevenlabs/signed-url", { signal: signedTimeout.signal });
    } catch (error) {
      if (error.name === "AbortError") throw new Error("La conexión tardó demasiado.");
      throw error;
    } finally {
      signedTimeout.cancel();
    }
    const signedBody = await signedResponse.json().catch(() => ({}));
    if (!signedResponse.ok || !signedBody.signed_url) {
      throw new Error(errorMessage(signedBody.detail) || "No se pudo preparar la voz.");
    }
    if (generation !== startGeneration) return;
    conversation = await Conversation.startSession({
      signedUrl: signedBody.signed_url,
      connectionType: "websocket",
      clientTools,
      dynamicVariables: {
        work_order_id: session?.work_order?.work_order_id || "WO-8841",
        work_order_id_spoken:
          session?.work_order?.work_order_id_spoken ||
          "doble u, o, guion, ocho, ocho, cuatro, uno",
        asset_id: session?.asset?.asset_id || "NSF-GDL-VRM-01",
      },
      onStatusChange: (event) => {
        if (generation !== startGeneration) return;
        const status = typeof event === "string" ? event : event?.status;
        if (status === "connected") {
          hasConnected = true;
          setCallState("listening", "");
        }
        if (status === "disconnected") {
          const id = conversationId || (typeof conversation?.getId === "function" ? conversation.getId() : null);
          conversation = null;
          if (userEnded) {
            setCallState("disconnected", "La voz terminó.");
            return;
          }
          setCallState("disconnected", "La sesión de voz terminó.");
          explainDisconnect(id);
        }
      },
      onModeChange: (event) => {
        if (generation !== startGeneration) return;
        const mode = typeof event === "string" ? event : event?.mode;
        if (mode === "speaking") setCallState("speaking");
        if (mode === "listening") setCallState("listening");
      },
      onDisconnect: (details) => {
        if (generation !== startGeneration || userEnded) return;
        const reason = errorMessage(details);
        if (reason && reason !== "Error de voz" && reason !== "{}") {
          $("voice-status").textContent = "La sesión de voz terminó.";
        }
      },
      onError: () => {
        if (generation !== startGeneration) return;
        $("voice-status").textContent = "La asistencia por voz encontró un problema.";
      },
    });
    if (generation !== startGeneration) {
      try {
        await conversation.endSession();
      } catch {
        /* cancelled before connect */
      }
      conversation = null;
      return;
    }
    const id =
      (typeof conversation.getId === "function" && conversation.getId()) ||
      conversation.conversationId ||
      conversation.id ||
      null;
    setConversationId(id);
    await logEvent("started", { conversation_id: id });
    if (callState === "connecting") setCallState("listening", "");
  } catch (error) {
    if (generation !== startGeneration) return;
    conversation = null;
    setConversationId(null);
    setCallState("disconnected", `ElevenLabs no pudo iniciar la sesión: ${errorMessage(error)}`);
  } finally {
    if (generation === startGeneration) starting = false;
  }
}

async function confirmSupport(event) {
  event.preventDefault();
  if (supportPending) return;
  const reason = $("escalate-reason").value.trim();
  if (!reason) {
    $("escalate-error").textContent = "Escribe el motivo antes de preparar el paquete.";
    return;
  }
  supportPending = true;
  $("escalate-confirm").disabled = true;
  $("escalate-error").textContent = "";
  try {
    const report = customerLines(session?.work_order || {}).join(" ");
    await invokeTool("escalate_to_expert", {
      work_order_id: session?.work_order?.work_order_id,
      current_issue: report || reason,
      uncertainty_reason: reason,
      safety_related: false,
    });
    $("escalate-dialog").close();
  } catch {
    $("escalate-error").textContent = "No se pudo preparar el paquete. Puedes reintentar sin perder el motivo.";
  } finally {
    supportPending = false;
    $("escalate-confirm").disabled = false;
  }
}

async function saveDraft(event) {
  event.preventDefault();
  if (saving) return;
  $("save-message").textContent = "";
  if (!$("save-auth").checked) {
    $("save-message").textContent = "Autoriza el guardado para continuar.";
    return;
  }
  const cause = $("save-cause").value.trim();
  const recommended = $("save-recommended").value.trim();
  const performed = $("save-performed").value.trim();
  const done = $("save-done").checked;
  const verified = $("save-verified").checked;
  let status = "in_progress";
  if (cause && (recommended || performed)) status = "diagnosed_pending_action";
  if (done && verified) status = "resolved";
  const arguments_ = {
    work_order_id: workOrderId(),
    status,
    probable_or_confirmed_cause: cause || undefined,
    evidence: $("save-evidence").value.trim() || undefined,
    recommended_action: recommended || undefined,
    action: performed || undefined,
    action_completed: done,
    restoration_verified: verified,
    parts_required: $("save-parts").value.trim() || undefined,
    follow_up: $("save-follow").value.trim() || undefined,
  };
  saving = true;
  $("btn-save").disabled = true;
  try {
    await invokeTool("create_or_update_work_order", arguments_);
    if (!isDocumented(orderRecord) && status !== "in_progress") {
      $("save-message").textContent = "No se pudo confirmar si la orden se guardó.";
    }
  } catch (error) {
    const timedOut = String(error?.message || "").includes("timeout");
    if (timedOut) {
      const confirmed = await fetchRecord(workOrderId());
      if (confirmed && (confirmed.probable_or_confirmed_cause || "") === cause) {
        await acceptWrite(confirmed);
        return;
      }
      $("save-message").textContent = "No se pudo confirmar si la orden se guardó. Revisa la orden antes de reintentar.";
      return;
    }
    $("save-message").textContent = "No se pudo guardar la orden";
  } finally {
    saving = false;
    $("btn-save").disabled = false;
  }
}

function render(data) {
  session = data;
  renderHeader();
  renderAsset();
  renderReport();
  renderTelemetry();
  renderPrior();
  renderOrder();
  if (typeof data.voice?.usage?.remaining === "number" && data.voice.usage.remaining < 200) {
    setCallState("disconnected", "El cupo de voz se agotó. Puedes consultar la documentación técnica por texto.");
  } else if (data.voice?.configured) {
    setCallState("disconnected", "");
  } else {
    setCallState("disconnected", "La asistencia por voz no está disponible en este equipo.");
  }
}

$("tab-diagnosis").addEventListener("click", () => selectTab("diagnosis"));
$("tab-log").addEventListener("click", () => selectTab("log"));
$("tab-order").addEventListener("click", () => selectTab("order"));
$("equip-open").addEventListener("click", openAsset);
$("asset-back").addEventListener("click", closeAsset);
$("btn-start").addEventListener("click", () => startVoice());
$("btn-end").addEventListener("click", () => endVoice());
$("btn-escalate").addEventListener("click", () => {
  if (supportPending) return;
  $("escalate-folio").textContent = workOrderId() || "Sin datos";
  $("escalate-error").textContent = "";
  $("escalate-dialog").showModal();
});
$("escalate-cancel").addEventListener("click", () => $("escalate-dialog").close());
$("escalate-form").addEventListener("submit", confirmSupport);
$("btn-revise").addEventListener("click", () => {
  fillDraft(orderRecord);
  $("order-form").hidden = false;
  $("save-message").textContent = "";
});
$("order-form").addEventListener("submit", saveDraft);
$("probe-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = $("probe-input").value.trim();
  if (!text) return;
  $("probe-reply").textContent = "Consultando fuentes…";
  try {
    const response = await fetch("/api/probe", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    const payload = await response.json();
    $("probe-reply").textContent = payload.reply || "Sin respuesta de las fuentes.";
  } catch {
    $("probe-reply").textContent = "No se pudo consultar las fuentes.";
  }
});

fetch("/api/session")
  .then(async (response) => {
    if (!response.ok) throw new Error("load");
    const data = await response.json();
    const id = data?.work_order?.work_order_id;
    const record = id ? await fetchRecord(id) : null;
    if (record) orderRecord = record;
    render(data);
    fillDraft(orderRecord);
    const logResponse = await fetch(`/api/work-orders/${encodeURIComponent(id)}/log`);
    const logBody = logResponse.ok ? await logResponse.json() : { events: [] };
    const events = await ensureBaseline(logBody.events || []);
    restoreNextStep(events);
    if (isDocumented(orderRecord)) selectTab("order");
  })
  .catch(() => {
    setCallState("disconnected", "No se pudo cargar la orden.");
  });
