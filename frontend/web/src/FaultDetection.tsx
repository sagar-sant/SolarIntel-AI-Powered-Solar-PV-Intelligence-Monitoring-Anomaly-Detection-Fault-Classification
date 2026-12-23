import { useEffect, useMemo, useState } from "react";
import DatasetValidationOverview from "./DatasetValidationOverview";
import Plot from "react-plotly.js";
import type { Data, Layout } from "plotly.js";

const API = "http://127.0.0.1:8000/api/v1";

type Dataset = {
  dataset_id: string;
  filename: string;
  rows: number;
  duration_seconds: number;
  columns: string[];
};

type Contributor = {
  feature: string;
  maximum_deviation: number;
};

type AnomalyEvent = {
  start_time_s: number;
  end_time_s: number;
  number_of_bins: number;
  maximum_score: number;
  top_contributing_features: Contributor[];
};

type SubsystemResult = {
  threshold: number;
  threshold_percentile: number;
  aggregation_percentile: number;
  raw_threshold_exceedance_windows: number;
  persistence_qualified_anomaly_windows: number;
  detected_events: number;
  events: AnomalyEvent[];
  threshold_status: string;
};

type TimeSeriesPoint = {
  time_s: number;
  sample_count: number;
  pv_side_score: number;
  pv_side_raw_exceedance: boolean;
  pv_side_anomaly: boolean;
  dc_link_score: number;
  dc_link_raw_exceedance: boolean;
  dc_link_anomaly: boolean;
  grid_side_score: number;
  grid_side_raw_exceedance: boolean;
  grid_side_anomaly: boolean;
};

type AnalysisResponse = {
  dataset_id: string;
  filename: string;
  method: {
    name: string;
    window_seconds: number;
    minimum_samples_per_window: number;
    signals: string[];
    features: string[];
    baseline_interval_seconds: number[];
    calibration_interval_seconds: number[];
    monitoring_start_seconds: number;
    feature_normalization: string;
    subsystem_aggregation: string;
    threshold_method: string;
    minimum_consecutive_bins: number;
    detection_persistence_seconds: number;
    score_smoothing: boolean;
    event_gap_consolidation: boolean;
    threshold_status: string;
  };
  baseline_windows: number;
  calibration_windows: number;
  processed_windows: number;
  monitoring_windows: number;
  subsystems: {
    PV_side: SubsystemResult;
    DC_link: SubsystemResult;
    Grid_side: SubsystemResult;
  };
  time_series: TimeSeriesPoint[];
};

type Props = {
  datasets: Dataset[];
  selectedDataset: string;
  onDatasetChange: (id: string) => void;
};

const SUBSYSTEMS = [
  {
    key: "PV_side" as const,
    label: "PV Side",
    scoreKey: "pv_side_score" as const,
    anomalyKey: "pv_side_anomaly" as const,
    rawKey: "pv_side_raw_exceedance" as const,
    description: "PV current and voltage measurements",
    color: "#e9bd5b",
  },
  {
    key: "DC_link" as const,
    label: "DC Link",
    scoreKey: "dc_link_score" as const,
    anomalyKey: "dc_link_anomaly" as const,
    rawKey: "dc_link_raw_exceedance" as const,
    description: "DC-link voltage measurement",
    color: "#54c6a1",
  },
  {
    key: "Grid_side" as const,
    label: "Grid Side",
    scoreKey: "grid_side_score" as const,
    anomalyKey: "grid_side_anomaly" as const,
    rawKey: "grid_side_raw_exceedance" as const,
    description: "Grid current and voltage measurements",
    color: "#76a9ef",
  },
];

function formatNumber(value: number, digits = 2) {
  return Number.isFinite(value) ? value.toFixed(digits) : "—";
}

export default function FaultDetection({
  datasets,
  selectedDataset,
  onDatasetChange,
}: Props) {
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const dataset = datasets.find(
    (item) => item.dataset_id === selectedDataset
  );

  useEffect(() => {
    setResult(null);
    setError("");
  }, [selectedDataset]);

  async function runAnalysis() {
    if (!selectedDataset) {
      setError("Select a dataset before running anomaly analysis.");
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
        throw new Error(
          data.detail || "The temporal anomaly analysis request failed."
        );
      }

      setResult(data as AnalysisResponse);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "An unexpected error occurred during anomaly analysis."
      );
    } finally {
      setLoading(false);
    }
  }

  const chartLayouts = useMemo(() => {
    if (!result) return {};

    const layouts: Record<string, Partial<Layout>> = {};

    for (const subsystem of SUBSYSTEMS) {
      layouts[subsystem.key] = {
        autosize: true,
        height: 300,
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "#0e1a2a",
        font: { color: "#aebdd0", size: 10 },
        margin: { l: 55, r: 20, t: 20, b: 55 },
        xaxis: {
          title: { text: "Time (seconds)" },
          gridcolor: "#24354a",
          linecolor: "#35475e",
        },
        yaxis: {
          title: { text: "Deviation score" },
          gridcolor: "#24354a",
          linecolor: "#35475e",
          rangemode: "tozero",
        },
        shapes: [
          {
            type: "line",
            xref: "paper",
            x0: 0,
            x1: 1,
            y0: result.subsystems[subsystem.key].threshold,
            y1: result.subsystems[subsystem.key].threshold,
            line: {
              color: "#ed8585",
              width: 1.5,
              dash: "dash",
            },
          },
        ],
        annotations: [
          {
            xref: "paper",
            x: 1,
            y: result.subsystems[subsystem.key].threshold,
            text: `P99 threshold: ${formatNumber(result.subsystems[subsystem.key].threshold, 3)}`,
            showarrow: false,
            xanchor: "right",
            yanchor: "bottom",
            font: { color: "#ed9999", size: 9 },
          },
        ],
        hovermode: "x unified",
      };
    }

    return layouts;
  }, [result]);

  function chartData(
    subsystem: (typeof SUBSYSTEMS)[number]
  ): Data[] {
    if (!result) return [];

    const points = result.time_series;

    return [
      {
        type: "scattergl",
        mode: "lines",
        name: "Subsystem score",
        x: points.map((point) => point.time_s),
        y: points.map((point) => point[subsystem.scoreKey]),
        line: { color: subsystem.color, width: 1.6 },
        hovertemplate:
          "Time: %{x:.3f} s<br>Score: %{y:.4f}<extra></extra>",
      },
      {
        type: "scatter",
        mode: "markers",
        name: "Persistence-qualified anomaly",
        x: points
          .filter((point) => point[subsystem.anomalyKey])
          .map((point) => point.time_s),
        y: points
          .filter((point) => point[subsystem.anomalyKey])
          .map((point) => point[subsystem.scoreKey]),
        marker: {
          color: "#ed8585",
          size: 6,
          symbol: "circle",
        },
        hovertemplate:
          "Qualified anomaly<br>Time: %{x:.3f} s<br>Score: %{y:.4f}<extra></extra>",
      },
    ];
  }

  return (
    <div className="signal-workspace">
      <DatasetValidationOverview />
      <section className="panel signal-controls">
        <div className="panel-header">
          <div>
            <h2>Temporal Anomaly Analysis</h2>
            <p>
              Detect statistically unusual changes across PV, DC-link and
              grid-side measurements.
            </p>
          </div>
          <span className="pill pill-pending">HISTORICAL DATA</span>
        </div>

        <div className="signal-form-grid">
          <label className="signal-field">
            <span>DATASET</span>
            <select
              className="dataset-select"
              value={selectedDataset}
              onChange={(event) => onDatasetChange(event.target.value)}
            >
              <option value="">Select a dataset</option>
              {datasets.map((item) => (
                <option key={item.dataset_id} value={item.dataset_id}>
                  {item.filename} ({item.rows.toLocaleString()} rows)
                </option>
              ))}
            </select>
          </label>

          <div className="signal-field">
            <span>SELECTED RECORDING</span>
            <div className="detail-item">
              <strong>{dataset?.filename ?? "No dataset selected"}</strong>
            </div>
          </div>
        </div>

        <div className="signal-actions">
          <button
            className="primary-button"
            disabled={loading || !dataset}
            onClick={() => void runAnalysis()}
          >
            {loading ? "Analysing recording..." : "Run Temporal Anomaly Analysis →"}
          </button>
          <span className="signal-hint">
            Uses the within-recording baseline and calibration intervals.
          </span>
        </div>
      </section>

      {error && (
        <div className="notice notice-error">
          <span>!</span>
          <div>{error}</div>
        </div>
      )}

      {!result && !loading && !error && (
        <section className="panel signal-empty">
          <div className="coming-icon">⌁</div>
          <h2>Fault Detection Workspace</h2>
          <p>
            Select a recording and run temporal anomaly analysis to inspect
            subsystem scores, threshold exceedances and detected events.
          </p>
        </section>
      )}

      {loading && (
        <section className="panel signal-empty">
          <div className="signal-loading-indicator" />
          <h2>Processing subsystem measurements</h2>
          <p>Calculating temporal deviations and evaluating detection persistence.</p>
        </section>
      )}

      {result && !loading && (
        <>
          <div className="development-note">
            <strong>Experimental research method — independent validation required</strong>
            <span>
              This analysis identifies statistical changes in historical
              measurements. It does not establish a physical fault cause,
              certified protection decision or confirmed fault location.
            </span>
          </div>

          <section className="metric-grid compact-metrics">
            <div className="metric-card">
              <div className="metric-top">MONITORING WINDOWS</div>
              <div className="metric-value">
                {result.monitoring_windows.toLocaleString()}
                <small>windows</small>
              </div>
              <div className="metric-detail">From 5 seconds onward</div>
            </div>

            <div className="metric-card">
              <div className="metric-top">BASELINE WINDOWS</div>
              <div className="metric-value">
                {result.baseline_windows.toLocaleString()}
                <small>windows</small>
              </div>
              <div className="metric-detail">Reference interval: 1–3 s</div>
            </div>

            <div className="metric-card">
              <div className="metric-top">CALIBRATION WINDOWS</div>
              <div className="metric-value">
                {result.calibration_windows.toLocaleString()}
                <small>windows</small>
              </div>
              <div className="metric-detail">Calibration interval: 3–5 s</div>
            </div>

            <div className="metric-card">
              <div className="metric-top">DETECTED EVENTS</div>
              <div className="metric-value">
                {Object.values(result.subsystems).reduce(
                  (sum, item) => sum + item.detected_events,
                  0
                )}
                <small>events</small>
              </div>
              <div className="metric-detail">Across three subsystems</div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <div>
                <h2>Subsystem Detection Summary</h2>
                <p>
                  {result.filename} · P75 aggregation · P99 calibration
                  threshold · 3 consecutive bins
                </p>
              </div>
              <span className="pill pill-pending">EXPERIMENTAL</span>
            </div>

            <div className="metric-grid subsystem-grid">
              {SUBSYSTEMS.map((subsystem) => {
                const item = result.subsystems[subsystem.key];

                return (
                  <div className="metric-card" key={subsystem.key}>
                    <div className="metric-top">{subsystem.label.toUpperCase()}</div>
                    <div className="metric-value">
                      {item.detected_events}
                      <small>events</small>
                    </div>
                    <div className="metric-detail">
                      {subsystem.description}
                    </div>
                    <div className="subsystem-stat-list">
                      <div>
                        <span>Detection threshold</span>
                        <strong>{formatNumber(item.threshold, 4)}</strong>
                      </div>
                      <div>
                        <span>Raw exceedances</span>
                        <strong>{item.raw_threshold_exceedance_windows}</strong>
                      </div>
                      <div>
                        <span>Qualified windows</span>
                        <strong>{item.persistence_qualified_anomaly_windows}</strong>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          {SUBSYSTEMS.map((subsystem) => {
            const item = result.subsystems[subsystem.key];

            return (
              <section className="panel signal-chart-panel" key={subsystem.key}>
                <div className="panel-header">
                  <div>
                    <h2>{subsystem.label} Anomaly Score</h2>
                    <p>
                      {subsystem.description} · Dashed line represents the
                      subsystem threshold.
                    </p>
                  </div>
                  <span className="pill pill-pending">
                    {item.detected_events} EVENT(S)
                  </span>
                </div>

                <div className="signal-chart">
                  <Plot
                    data={chartData(subsystem)}
                    layout={chartLayouts[subsystem.key]}
                    config={{
                      responsive: true,
                      displaylogo: false,
                      scrollZoom: true,
                      modeBarButtonsToRemove: ["lasso2d", "select2d"],
                    }}
                    style={{ width: "100%", height: "100%" }}
                    useResizeHandler
                  />
                </div>

                <div className="signal-chart-footnote">
                  Red markers identify persistence-qualified anomaly bins.
                  Raw threshold exceedances that do not meet the persistence
                  condition are not marked as qualified alarms.
                </div>
              </section>
            );
          })}

          <section className="panel signal-statistics-panel">
            <div className="panel-header">
              <div>
                <h2>Detected Event Log</h2>
                <p>
                  Event intervals and the features with the largest recorded
                  deviations.
                </p>
              </div>
            </div>

            {SUBSYSTEMS.every(
              (subsystem) => result.subsystems[subsystem.key].events.length === 0
            ) ? (
              <div className="table-empty">
                No persistence-qualified events were detected in this recording.
              </div>
            ) : (
              SUBSYSTEMS.map((subsystem) => {
                const events = result.subsystems[subsystem.key].events;

                if (!events.length) return null;

                return (
                  <div key={subsystem.key} className="event-section">
                    <h3>{subsystem.label} · {events.length} event(s)</h3>
                    <div className="table-scroll">
                      <table>
                        <thead>
                          <tr>
                            <th>START (S)</th>
                            <th>END (S)</th>
                            <th>DURATION (S)</th>
                            <th>BINS</th>
                            <th>MAXIMUM SCORE</th>
                            <th>LEADING FEATURES</th>
                          </tr>
                        </thead>
                        <tbody>
                          {events.map((event, index) => (
                            <tr key={`${subsystem.key}-${index}`}>
                              <td>{formatNumber(event.start_time_s, 2)}</td>
                              <td>{formatNumber(event.end_time_s, 2)}</td>
                              <td>
                                {formatNumber(
                                  event.end_time_s - event.start_time_s,
                                  2
                                )}
                              </td>
                              <td>{event.number_of_bins}</td>
                              <td>
                                <strong>{formatNumber(event.maximum_score, 3)}</strong>
                              </td>
                              <td>
                                {event.top_contributing_features
                                  .map((feature) => feature.feature)
                                  .join(", ")}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                );
              })
            )}
          </section>

          <section className="panel">
            <div className="panel-header">
              <div>
                <h2>Detection Method Configuration</h2>
                <p>Parameters returned by the backend analysis service.</p>
              </div>
            </div>

            <div className="detail-grid">
              <div className="detail-item">
                <span>Window duration</span>
                <strong>{formatNumber(result.method.window_seconds * 1000, 0)} ms</strong>
              </div>
              <div className="detail-item">
                <span>Minimum samples per window</span>
                <strong>{result.method.minimum_samples_per_window}</strong>
              </div>
              <div className="detail-item">
                <span>Aggregation percentile</span>
                <strong>P{result.subsystems.PV_side.aggregation_percentile}</strong>
              </div>
              <div className="detail-item">
                <span>Threshold percentile</span>
                <strong>P{result.subsystems.PV_side.threshold_percentile}</strong>
              </div>
              <div className="detail-item">
                <span>Persistence requirement</span>
                <strong>
                  {result.method.minimum_consecutive_bins} bins ·{" "}
                  {formatNumber(result.method.detection_persistence_seconds * 1000, 0)} ms
                </strong>
              </div>
              <div className="detail-item">
                <span>Monitoring starts</span>
                <strong>{formatNumber(result.method.monitoring_start_seconds, 2)} s</strong>
              </div>
              <div className="detail-item">
                <span>Score smoothing</span>
                <strong>{result.method.score_smoothing ? "Enabled" : "Disabled"}</strong>
              </div>
              <div className="detail-item">
                <span>Event gap consolidation</span>
                <strong>{result.method.event_gap_consolidation ? "Enabled" : "Disabled"}</strong>
              </div>
            </div>

            <div className="development-note">
              <strong>{result.method.name}</strong>
              <span>
                Features: {result.method.features.join(", ")}. Normalization:{" "}
                {result.method.feature_normalization}. Baseline:{" "}
                {result.method.baseline_interval_seconds.join("–")} s.
                Calibration: {result.method.calibration_interval_seconds.join("–")} s.
              </span>
              <span>
                {result.method.threshold_status}
              </span>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
