import { Conversation } from "https://cdn.jsdelivr.net/npm/@elevenlabs/client/+esm";

const $ = (id) => document.getElementById(id);
const TOOL_TIMEOUT_MS = 15000;
const WRITE_TOOLS = new Set(["create_or_update_work_order", "escalate_to_expert"]);

let session = null;
let conversation = null;
let conversationId = null;
let callState = "disconnected";
let starting = false;
let startGeneration = 0;
let userEnded = false;

function setCallState(state, statusText) {
  callState = state;
  $("call-state").dataset.state = state;
  $("call-state").textContent = {
    disconnected: "Disconnected",
    connecting: "Connecting",
    listening: "Listening",
    speaking: "Speaking",
  }[state];
  $("orb").dataset.state = state;
  $("orb").textContent = state === "disconnected" ? "Start" : state;
  $("btn-start").disabled = state !== "disconnected";
  $("btn-end").disabled = state === "disconnected";
  if (statusText) $("voice-status").textContent = statusText;
}

function setConversationId(id) {
  conversationId = id || null;
  $("conversation-id").textContent = conversationId
    ? `conversationId: ${conversationId}`
    : "conversationId: —";
}

function addReading(text) {
  const item = document.createElement("li");
  item.textContent = text;
  $("readings").appendChild(item);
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
    return "El navegador bloqueó el micrófono. Permítelo en la barra de dirección y pulsa Start otra vez.";
  }
  if (name === "NotFoundError") {
    return "No hay micrófono disponible en este equipo.";
  }
  return `No se pudo usar el micrófono: ${errorMessage(error)}`;
}

function remainingChars() {
  return session?.voice?.usage?.remaining;
}

async function explainDisconnect(id) {
  if (!id || userEnded) return;
  try {
    const response = await fetch(`/api/conversations/${encodeURIComponent(id)}`);
    const payload = await response.json().catch(() => ({}));
    const reason = payload.termination_reason || payload.detail;
    if (reason) {
      setCallState("disconnected", `ElevenLabs cerró la sesión: ${reason}`);
      await logEvent("disconnected", { conversation_id: id, error: reason });
    }
  } catch {
    /* keep the generic disconnected status */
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
    console.warn("conversation log failed", event, body);
  } finally {
    timeout.cancel();
  }
  console.info("[conversation]", event, body);
}

function logToolInvoke(entry) {
  console.info("[tool_invoke]", entry);
  logEvent("tool_invoke", entry);
}

function sessionContext() {
  return {
    work_order_id: session?.work_order?.work_order_id || null,
    asset_id: session?.asset?.asset_id || null,
  };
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
      throw err;
    }
    if (WRITE_TOOLS.has(name)) {
      addReading(`${name}: ok`);
    }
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
  set_diagnostic_step: async ({ step }) => {
    $("step").textContent = step;
    return { ok: true };
  },
  record_reading: async ({ label, value }) => {
    addReading(`${label}: ${value}`);
    return { ok: true };
  },
};

async function endVoice(statusText = "Sesión terminada") {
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
  if (conversationId) {
    await logEvent("ended");
  }
  conversation = null;
  setConversationId(null);
  setCallState("disconnected", statusText);
}

async function startVoice() {
  if (starting || callState !== "disconnected") return;

  const remaining = remainingChars();
  if (typeof remaining === "number" && remaining < 200) {
    setCallState(
      "disconnected",
      `Cupo de voz agotado (${remaining} de ${session.voice.usage.character_limit} caracteres). ElevenLabs no puede iniciar la sesión. Usa la prueba por texto o sube de plan.`,
    );
    return;
  }

  starting = true;
  userEnded = false;
  const generation = ++startGeneration;
  setCallState("connecting", "Pidiendo micrófono y signed URL…");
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
      signedResponse = await fetch("/api/elevenlabs/signed-url", {
        signal: signedTimeout.signal,
      });
    } catch (error) {
      if (error.name === "AbortError") {
        throw new Error("timeout al pedir la signed URL");
      }
      throw error;
    } finally {
      signedTimeout.cancel();
    }
    const signedBody = await signedResponse.json().catch(() => ({}));
    if (!signedResponse.ok || !signedBody.signed_url) {
      throw new Error(errorMessage(signedBody.detail) || `HTTP ${signedResponse.status}`);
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
          setCallState("listening", "Conectado. Habla cuando quieras.");
        }
        if (status === "disconnected") {
          const id =
            conversationId ||
            (typeof conversation?.getId === "function" ? conversation.getId() : null);
          conversation = null;
          if (userEnded) {
            setCallState("disconnected", "Sesión terminada");
            return;
          }
          setCallState("disconnected", "ElevenLabs cerró la sesión. Consultando el motivo…");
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
          $("voice-status").textContent = `ElevenLabs: ${reason}`;
        }
      },
      onError: (error) => {
        if (generation !== startGeneration) return;
        $("voice-status").textContent = `ElevenLabs: ${errorMessage(error)}`;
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
    if (callState === "connecting") {
      setCallState("listening", "Conectado. Habla cuando quieras.");
    }
  } catch (error) {
    if (generation !== startGeneration) return;
    conversation = null;
    setConversationId(null);
    setCallState(
      "disconnected",
      `ElevenLabs no pudo iniciar la sesión: ${errorMessage(error)}`,
    );
  } finally {
    if (generation === startGeneration) starting = false;
  }
}

function displayState(value) {
  if (!value) return "—";
  const labels = {
    running: "Running",
    on: "Running",
    off: "Off",
    idle: "Idle",
  };
  return labels[String(value).toLowerCase()] || value;
}

function render(data) {
  session = data;
  $("wo-id").textContent = data.work_order.work_order_id;
  $("priority-pill").textContent = `${(data.work_order.priority || "High").toUpperCase()} PRIORITY`;
  $("customer-line").textContent = data.asset.customer;
  $("site-line").textContent = data.asset.site;
  $("wo-status").textContent = data.work_order.status || "";
  $("asset-model").textContent = `${data.asset.manufacturer} ${data.asset.model}`;
  $("asset-id").textContent = data.asset.asset_id;
  $("asset-type").textContent =
    data.asset.equipment_type || data.asset.equipment_family || "—";
  $("asset-location").textContent = data.asset.area || "—";
  $("asset-controller").textContent = data.asset.controller || "Electronic controller";
  $("st-compressor").textContent = displayState(data.controller.compressor_state);
  $("st-evap").textContent = displayState(data.controller.evaporator_fan_state);
  $("alert-line").textContent = data.controller.monitoring_alert || "None";
  $("oem-alarm").textContent = data.controller.oem_alarm_code || "None reported";
  $("temp-now").textContent =
    data.controller.current_temperature_c == null
      ? "—"
      : `${data.controller.current_temperature_c.toFixed(1)} °C`;
  $("temp-set").textContent =
    data.controller.setpoint_c == null ? "—" : `${data.controller.setpoint_c.toFixed(1)} °C`;
  $("observation").textContent = data.work_order.technician_observation || "—";
  $("tech-line").textContent = `Técnico: ${data.work_order.assigned_technician || "—"}`;

  const usage = data.voice?.usage;
  if (usage?.remaining != null) {
    $("quota-line").textContent =
      `Cupo de voz ElevenLabs: ${usage.remaining} / ${usage.character_limit} caracteres restantes (plan ${usage.tier}).`;
  }
  if (typeof usage?.remaining === "number" && usage.remaining < 200) {
    setCallState(
      "disconnected",
      "El cupo gratis de voz está agotado. Start no va a mantener una conversación. Usa la prueba por texto.",
    );
  } else if (data.voice.configured) {
    setCallState("disconnected", "Listo. Pulsa Start y permite el micrófono.");
  } else {
    setCallState(
      "disconnected",
      "Falta ELEVENLABS_AGENT_ID. Corre scripts/provision_elevenlabs_agent.py",
    );
  }
}

$("orb").addEventListener("click", () => {
  if (callState === "disconnected") startVoice();
});
$("btn-start").addEventListener("click", () => startVoice());
$("btn-end").addEventListener("click", () => endVoice());

$("btn-escalate").addEventListener("click", async () => {
  try {
    const pack = await invokeTool("escalate_to_expert", {
      work_order_id: session?.work_order?.work_order_id,
      current_issue: "Technician pressed escalate",
      uncertainty_reason: "Manual escalate from console",
    });
    $("step").textContent = `Escalado ${pack.escalation_id}`;
  } catch (error) {
    $("step").textContent = errorMessage(error);
  }
});

$("btn-resolve").addEventListener("click", async () => {
  try {
    await invokeTool("create_or_update_work_order", {
      work_order_id: session?.work_order?.work_order_id,
      status: "resolved",
      action_completed: true,
      restoration_verified: true,
      summary: "Technician marked resolved from console after verifying the corrective action.",
    });
    $("step").textContent = "Orden actualizada — resuelto";
  } catch (error) {
    $("step").textContent = errorMessage(error);
  }
});

$("probe-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = $("probe-input").value.trim();
  if (!text) return;
  $("probe-reply").textContent = "Consultando fuentes aprobadas…";
  const response = await fetch("/api/probe", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  const payload = await response.json();
  $("probe-reply").textContent = payload.reply || payload.detail || "Sin respuesta";
});

fetch("/api/session")
  .then((res) => {
    if (!res.ok) throw new Error("No se pudo cargar /api/session");
    return res.json();
  })
  .then(render)
  .catch((error) => {
    setCallState("disconnected", error.message);
  });
