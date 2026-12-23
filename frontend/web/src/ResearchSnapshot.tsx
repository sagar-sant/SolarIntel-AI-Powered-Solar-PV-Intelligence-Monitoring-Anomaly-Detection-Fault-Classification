import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000/api/v1";

type ResearchSummary = {
  status: string;
  temporal_validation: {
    source_run: string;
    total_recordings: number;
    successful_recordings: number;
    failed_recordings: number;
    total_events: number;
    subsystem_events: {
      PV_side: number;
      DC_link: number;
      Grid_side: number;
    };
    integrity_check: string;
  };
  model_evaluation: {
    source_directory: string;
    windows: number;
    recordings: number;
    scenarios: number;
    folds: number;
    validation: string;
    models: {
      name: string;
      window_accuracy: number;
      window_balanced_accuracy: number;
      window_macro_f1: number;
      recording_accuracy: number;
    }[];
    warning: string;
  };
};

type Props = {
  onViewModelEvaluation: () => void;
};

function ResearchSnapshot({ onViewModelEvaluation }: Props) {
  const [data, setData] = useState<ResearchSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    async function loadSummary() {
      setLoading(true);
      setError("");

      try {
        const response = await fetch(`${API}/research/summary`, {
          signal: controller.signal,
        });

        if (!response.ok) {
          const result = await response.json().catch(() => ({}));
          throw new Error(
            result.detail || "Research results could not be retrieved."
          );
        }

        const result: ResearchSummary = await response.json();

        if (
          result.status !== "success" ||
          result.temporal_validation.integrity_check !== "passed"
        ) {
          throw new Error("Research results failed their integrity check.");
        }

        setData(result);
      } catch (err) {
        if (err instanceof Error && err.name === "AbortError") return;

        setData(null);
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load research results."
        );
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    void loadSummary();

    return () => controller.abort();
  }, []);

  const temporal = data?.temporal_validation;
  const evaluation = data?.model_evaluation;
  const subsystems = temporal
    ? [
        { label: "PV side", value: temporal.subsystem_events.PV_side },
        { label: "DC link", value: temporal.subsystem_events.DC_link },
        { label: "Grid side", value: temporal.subsystem_events.Grid_side },
      ]
    : [];

  const maxEvents = Math.max(
    1,
    ...subsystems.map((item) => item.value)
  );

  return (
    <section className="panel research-snapshot">
      <div className="research-snapshot-heading">
        <div>
          <span className="research-eyebrow">
            CAPSTONE RESEARCH / VALIDATION SUMMARY
          </span>
          <h2>Research Intelligence Snapshot</h2>
          <p>Historical GPVS-Faults dataset analysis and supervised model evaluation.</p>
        </div>
        <span className="research-status">EXPERIMENTAL RESULTS</span>
      </div>

      {loading && (
        <div className="research-muted" role="status">
          Loading research results from the backend...
        </div>
      )}

      {!loading && error && (
        <div className="notice notice-error" role="alert">
          <span>!</span>
          <div>
            <strong>Research results unavailable</strong>
            <p>{error}</p>
            <p>Displayed metrics have been withheld because current results could not be verified.</p>
          </div>
        </div>
      )}

      {!loading && data && temporal && evaluation && (
        <>
          <div className="research-stat-grid">
            <article className="research-stat">
              <span>UNIQUE SOURCE RECORDINGS</span>
              <strong>{temporal.total_recordings.toLocaleString()}</strong>
              <small>GPVS-Faults recordings, F0-F7</small>
            </article>

            <article className="research-stat">
              <span>TEMPORAL ANOMALY EVENTS</span>
              <strong>{temporal.total_events.toLocaleString()}</strong>
              <small>Qualified events in the validation run</small>
            </article>

            <article className="research-stat">
              <span>SUBSYSTEMS ANALYSED</span>
              <strong>{subsystems.length}</strong>
              <small>PV side / DC link / Grid side</small>
            </article>

            <article className="research-stat">
              <span>SUPERVISED MODELS EVALUATED</span>
              <strong>{evaluation.models.length}</strong>
              <small>{evaluation.models.map((model) => model.name).join(" / ")}</small>
            </article>
          </div>

          <div className="research-detail-grid">
            <div className="research-detail">
              <h3>Temporal anomaly event distribution</h3>
              <p className="research-muted">
                Qualified events across the {temporal.total_recordings}-recording validation run.
              </p>

              {subsystems.map((item) => (
                <div className="research-bar-row" key={item.label}>
                  <div>
                    <span>{item.label}</span>
                    <strong>{item.value}</strong>
                  </div>
                  <div className="research-track">
                    <span
                      style={{
                        width: `${(item.value / maxEvents) * 100}%`,
                      }}
                    />
                  </div>
                </div>
              ))}

              <p className="research-footnote">
                Total: {temporal.total_events} events. Statistical detections,
                not independently confirmed physical faults.
              </p>
            </div>

            <div className="research-detail">
              <h3>Supervised classification performance</h3>
              <p className="research-muted">
                Window-level accuracy / {evaluation.validation} evaluation.
              </p>

              {evaluation.models.map((model) => (
                <div className="research-model-row" key={model.name}>
                  <span>{model.name}</span>
                  <strong>
                    {(model.window_accuracy * 100).toFixed(2)}%
                  </strong>
                </div>
              ))}

              <p className="research-footnote">
                Eight-class uniform random-guess reference: 12.50%.
                Results do not demonstrate reliable scenario classification.
              </p>

              <button
                className="text-button research-link"
                onClick={onViewModelEvaluation}
              >
                View detailed model evaluation
              </button>
            </div>
          </div>

          <div className="research-caveat">
            <strong>Research interpretation</strong>
            <p>
              These figures describe completed offline experiments, not live
              monitoring. {temporal.successful_recordings} of{" "}
              {temporal.total_recordings} recordings were processed
              successfully. The model evaluation used {evaluation.windows.toLocaleString()}{" "}
              windows, {evaluation.recordings} recordings, {evaluation.scenarios}{" "}
              scenarios and {evaluation.folds} validation folds.
              {` ${evaluation.warning} `}
              Temporal events and scenario predictions require further
              independent ground-truth validation. Live hardware telemetry is
              not connected.
            </p>
          </div>

          <p className="research-footnote">
            Data source: {temporal.source_run} / {evaluation.source_directory}.
            Integrity check: {temporal.integrity_check}.
          </p>
        </>
      )}
    </section>
  );
}

export default ResearchSnapshot;
