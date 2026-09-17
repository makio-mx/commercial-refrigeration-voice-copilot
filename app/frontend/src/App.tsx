import { useEffect, useMemo, useState } from "react";

type Alarm = { code: string; label: string; severity: "info" | "caution" | "critical" };

type Session = {
  work_order: {
    work_order_id: string;
    assigned_technician?: string;
    symptom_intake?: string;
    priority?: string;
    status: string;
  };
  asset: {
    customer: string;
    site: string;
    model: string;
    controller: string;
    asset_id: string;
    refrigerant: string;
  };
  controller: {
    current_temperature_c: number | null;
    setpoint_c: number | null;
    compressor_state: string;
    evaporator_fan_state: string;
    condenser_fan_state: string;
    defrost_state: string;
    active_alarms: Alarm[];
  };
  voice: { configured: boolean };
};

type VoiceState = "idle" | "ready" | "listening";

export default function App() {
  const [session, setSession] = useState<Session | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [voice, setVoice] = useState<VoiceState>("idle");
  const [step, setStep] = useState("Confirm asset and pull controller context");
  const [readings, setReadings] = useState<string[]>([
    "Intake: room not holding temperature",
  ]);

  useEffect(() => {
    fetch("/api/session")
      .then(async (response) => {
        if (!response.ok) throw new Error("Backend not reachable on :8000");
        return response.json();
      })
      .then(setSession)
      .catch((err: Error) => setError(err.message));
  }, []);

  const alarm = session?.controller.active_alarms[0];
  const tempLabel = useMemo(() => {
    const current = session?.controller.current_temperature_c;
    return current == null ? "—" : `${current.toFixed(1)}°C`;
  }, [session]);

  function startVoice() {
    setVoice("listening");
    setStep("Ask whether evaporator fans are running while calling for cooling");
    setReadings((current) =>
      current.includes("Technician: compressor running, 38 PSI, heavy ice")
        ? current
        : [...current, "Technician: compressor running, 38 PSI, heavy ice"],
    );
  }

  if (error) {
    return (
      <main className="shell">
        <p className="error">{error}. Start the API with `npm run dev:backend`.</p>
      </main>
    );
  }

  if (!session) {
    return (
      <main className="shell">
        <p className="muted">Loading work order…</p>
      </main>
    );
  }

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Commercial Refrigeration Voice Copilot</p>
          <h1>{session.work_order.work_order_id}</h1>
          <p className="sub">
            {session.asset.customer} · {session.asset.site}
          </p>
        </div>
        <span className={`pill ${alarm?.severity ?? "info"}`}>
          {alarm ? `${alarm.code} ${alarm.label}` : "No active alarm"}
        </span>
      </header>

      <section className="grid main">
        <article className="card">
          <div className="temp">
            <div>
              <p className="eyebrow">Cabinet temperature</p>
              <strong>{tempLabel}</strong>
            </div>
            <div>
              <p className="eyebrow">Setpoint</p>
              <p>{session.controller.setpoint_c?.toFixed(1) ?? "—"}°C</p>
            </div>
          </div>
          <dl className="kvs" style={{ marginTop: 16 }}>
            <div>
              <dt>Asset</dt>
              <dd>{session.asset.model}</dd>
            </div>
            <div>
              <dt>Controller</dt>
              <dd>{session.asset.controller}</dd>
            </div>
            <div>
              <dt>Compressor</dt>
              <dd>{session.controller.compressor_state}</dd>
            </div>
            <div>
              <dt>Evaporator fans</dt>
              <dd>{session.controller.evaporator_fan_state}</dd>
            </div>
            <div>
              <dt>Condenser fans</dt>
              <dd>{session.controller.condenser_fan_state}</dd>
            </div>
            <div>
              <dt>Defrost</dt>
              <dd>{session.controller.defrost_state}</dd>
            </div>
          </dl>
        </article>

        <article className="card voice">
          <p className="eyebrow">Voice</p>
          <button
            className="orb"
            data-state={voice}
            onClick={() => (voice === "listening" ? setVoice("idle") : startVoice())}
          >
            {voice === "listening" ? "Listening" : session.voice.configured ? "Start" : "Start (stub)"}
          </button>
          <p className="muted">
            {session.voice.configured
              ? "ElevenLabs session ready"
              : "Voice stub — add ELEVENLABS_API_KEY to go live"}
          </p>
          <div className="actions">
            <button type="button">Repeat</button>
            <button type="button" onClick={() => setVoice("idle")}>
              Pause
            </button>
            <button
              type="button"
              className="ghost"
              onClick={() =>
                setReadings((current) => [...current, "Reading corrected by technician"])
              }
            >
              Correct reading
            </button>
            <button
              type="button"
              className="danger"
              onClick={() => setStep("Escalate to senior tech with packaged context")}
            >
              Escalate
            </button>
            <button
              type="button"
              className="ok"
              onClick={() => setStep("Mark resolved and write work-order summary")}
              style={{ gridColumn: "1 / -1" }}
            >
              Mark resolved
            </button>
          </div>
        </article>
      </section>

      <section className="grid" style={{ marginTop: 12 }}>
        <article className="card">
          <p className="eyebrow">Current diagnostic step</p>
          <p className="step">{step}</p>
        </article>
        <article className="card">
          <p className="eyebrow">Readings collected</p>
          <ul className="readings">
            {readings.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
          <p className="muted">Technician: {session.work_order.assigned_technician}</p>
        </article>
      </section>
    </main>
  );
}
