import { useEffect, useMemo, useState } from "react";

const API = "http://127.0.0.1:8000/api/v1";

type Dataset = {
  dataset_id: string;
  filename: string;
  rows: number;
  duration_seconds: number;
  columns: string[];
};

type Event = {
  start_time_s: number;
  end_time_s: number;
  number_of_bins: number;
  maximum_score: number;
  top_contributing_features: {
    feature: string;
    maximum_deviation: number;
  }[];
};

type Subsystem = {
  threshold: number;
  raw_threshold_exceedance_windows: number;
  persistence_qualified_anomaly_windows: number;
  detected_events: number;
  events: Event[];
};

type Result = {
  filename: string;
  method: {
    window_seconds: number;
    minimum_consecutive_bins: number;
    detection_persistence_seconds: number;
    threshold_status: string;
  };
  baseline_windows: number;
  calibration_windows: number;
  monitoring_windows: number;
  subsystems: {
    PV_side: Subsystem;
    DC_link: Subsystem;
    Grid_side: Subsystem;
  };
};

type Props = {
  datasets: Dataset[];
  selectedDataset: string;
  onDatasetChange: (id: string) => void;
};

const groups = [
  { key: "PV_side" as const, label: "PV Side", signals: "Ipv, Vpv", color: "localization-pv" },
  { key: "DC_link" as const, label: "DC Link", signals: "Vdc", color: "localization-dc" },
  { key: "Grid_side" as const, label: "Grid Side", signals: "ia, ib, ic, va, vb, vc, Iabc, If, Vabc, Vf", color: "localization-grid" },
];

const fmt = (n: number, digits = 3) =>
  Number.isFinite(n) ? n.toFixed(digits) : "?";

export default function FaultLocalization({
  datasets,
  selectedDataset,
  onDatasetChange,
}: Props) {
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const selected = datasets.find((d) => d.dataset_id === selectedDataset);

  useEffect(() => {
    setResult(null);
    setError("");
  }, [selectedDataset]);

  const events = useMemo(() => {
    if (!result) return [];
    return groups.flatMap((group) =>
      result.subsystems[group.key].events.map((event, index) => ({
        ...event,
        group: group.label,
        key: group.key,
        color: group.color,
        number: index + 1,
      }))
    ).sort((a, b) => a.start_time_s - b.start_time_s);
  }, [result]);

  async function analyse() {
    if (!selectedDataset) {
      setError("Select a recording first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(
        `${API}/datasets/${selectedDataset}/temporal-anomaly-analysis`,
        { method: "POST" }
      );
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Analysis request failed.");
      }
      setResult(data as Result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to run analysis.");
    } finally {
      setLoading(false);
    }
  }

  const total = result
    ? groups.reduce((sum, g) => sum + result.subsystems[g.key].detected_events, 0)
    : 0;

  return (
    <div className="localization-workspace">
      <section className="panel localization-intro">
        <div>
          <div className="eyebrow">SUBSYSTEM EVIDENCE ANALYSIS</div>
          <h2>Fault Localization Workspace</h2>
          <p>Inspect detected event intervals, affected subsystems and contributing signal features.</p>
        </div>
        <span className="pill pill-pending">EXPERIMENTAL</span>
      </section>

      <section className="panel localization-controls">
        <div>
          <label htmlFor="localization-dataset">SELECT RECORDING</label>
          <select
            id="localization-dataset"
            value={selectedDataset}
            onChange={(e) => onDatasetChange(e.target.value)}
          >
            <option value="">Select a dataset</option>
            {datasets.map((d) => (
              <option key={d.dataset_id} value={d.dataset_id}>
                {d.filename} ({d.rows.toLocaleString()} rows)
              </option>
            ))}
          </select>
        </div>
        <div className="localization-selected">
          <label>SELECTED RECORDING</label>
          <strong>{selected?.filename ?? "No recording selected"}</strong>
          <span>{selected ? `${fmt(selected.duration_seconds, 2)} seconds` : "Choose a recording"}</span>
        </div>
        <button className="primary-button" onClick={analyse} disabled={loading || !selectedDataset}>
          {loading ? "Analysing..." : "Analyse Localization Evidence"}
        </button>
      </section>

      {error && <div className="error-banner">{error}</div>}

      {!result && !loading && (
        <section className="panel localization-empty">
          <div className="coming-icon">LOC</div>
          <h3>Subsystem Evidence Explorer</h3>
          <p>Select a recording and run the analysis to inspect its events and contributing features.</p>
        </section>
      )}

      {loading && (
        <section className="panel localization-empty">
          <h3>Analysing recording...</h3>
          <p>Processing historical measurements through the temporal anomaly service.</p>
        </section>
      )}

      {result && (
        <>
          <div className="development-note localization-disclaimer">
            <strong>Interpretation boundary</strong>
            <span>
              This page presents statistical subsystem-level evidence. It does not confirm a physical
              fault, identify a failed component, or establish a physical fault location.
            </span>
          </div>

          <section className="metric-grid localization-metrics">
            <div className="metric-card">
              <div className="metric-top">QUALIFIED EVENTS</div>
              <div className="metric-value">{total}<small>events</small></div>
              <div className="metric-detail">Across three subsystems</div>
            </div>
            <div className="metric-card">
              <div className="metric-top">MONITORING WINDOWS</div>
              <div className="metric-value">{result.monitoring_windows}<small>windows</small></div>
              <div className="metric-detail">After calibration</div>
            </div>
            <div className="metric-card">
              <div className="metric-top">BASELINE WINDOWS</div>
              <div className="metric-value">{result.baseline_windows}<small>windows</small></div>
              <div className="metric-detail">Reference interval: 1?3 s</div>
            </div>
            <div className="metric-card">
              <div className="metric-top">CALIBRATION WINDOWS</div>
              <div className="metric-value">{result.calibration_windows}<small>windows</small></div>
              <div className="metric-detail">Threshold interval: 3?5 s</div>
            </div>
          </section>

          <section className="panel localization-panel">
            <div className="panel-header">
              <div>
                <h2>Subsystem Evidence Summary</h2>
                <p>Detected events and contributing measurement groups for {result.filename}.</p>
              </div>
            </div>
            <div className="localization-subsystems">
              {groups.map((g) => {
                const s = result.subsystems[g.key];
                return (
                  <article className="localization-subsystem" key={g.key}>
                    <div className={`localization-subsystem-mark ${g.color}`} />
                    <h3>{g.label}</h3>
                    <p>Measured signals: {g.signals}</p>
                    <div className="localization-event-count">{s.detected_events}<small>qualified events</small></div>
                    <div className="localization-stat"><span>Threshold</span><strong>{fmt(s.threshold)}</strong></div>
                    <div className="localization-stat"><span>Raw exceedance windows</span><strong>{s.raw_threshold_exceedance_windows}</strong></div>
                    <div className="localization-stat"><span>Qualified windows</span><strong>{s.persistence_qualified_anomaly_windows}</strong></div>
                  </article>
                );
              })}
            </div>
          </section>

          <section className="panel localization-panel">
            <div className="panel-header">
              <div>
                <h2>Detected Event Evidence</h2>
                <p>Expand an event to inspect its interval and strongest contributing features.</p>
              </div>
              <span className="pill pill-pending">{events.length} EVENT RECORDS</span>
            </div>

            {events.length === 0 ? (
              <p className="localization-no-events">
                No persistence-qualified events were returned. This does not prove the recording
                is free from abnormal behaviour.
              </p>
            ) : (
              <div className="localization-event-list">
                {events.map((event, index) => (
                  <details className="localization-event" key={`${event.key}-${event.number}-${index}`}>
                    <summary>
                      <span className={`localization-event-dot ${event.color}`} />
                      <strong>{event.group}</strong>
                      <span>Event {event.number}</span>
                      <span>{fmt(event.start_time_s, 2)}?{fmt(event.end_time_s, 2)} s</span>
                      <span>{fmt(event.end_time_s - event.start_time_s, 2)} s</span>
                      <b>{fmt(event.maximum_score)}</b>
                    </summary>
                    <div className="localization-event-detail">
                      <div className="localization-stat"><span>Start</span><strong>{fmt(event.start_time_s)} s</strong></div>
                      <div className="localization-stat"><span>End</span><strong>{fmt(event.end_time_s)} s</strong></div>
                      <div className="localization-stat"><span>Number of bins</span><strong>{event.number_of_bins}</strong></div>
                      <div className="localization-stat"><span>Maximum score</span><strong>{fmt(event.maximum_score)}</strong></div>
                      <h4>Top contributing signal features</h4>
                      {event.top_contributing_features.map((f) => (
                        <div className="localization-feature" key={f.feature}>
                          <span>{f.feature}</span><strong>{fmt(f.maximum_deviation)}</strong>
                        </div>
                      ))}
                      <p className="localization-evidence-note">
                        Feature deviations are statistical evidence, not proof of a failed component.
                      </p>
                    </div>
                  </details>
                ))}
              </div>
            )}
          </section>

          <section className="panel localization-method">
            <div className="eyebrow">METHOD CONFIGURATION</div>
            <h3>Temporal anomaly evidence source</h3>
            <div className="localization-method-grid">
              <div><span>Window duration</span><strong>{fmt(result.method.window_seconds * 1000, 0)} ms</strong></div>
              <div><span>Persistence requirement</span><strong>{result.method.minimum_consecutive_bins} bins</strong></div>
              <div><span>Persistence duration</span><strong>{fmt(result.method.detection_persistence_seconds * 1000, 0)} ms</strong></div>
            </div>
            <p>{result.method.threshold_status}</p>
          </section>
        </>
      )}
    </div>
  );
}
