import { useEffect, useMemo, useState } from "react";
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

type Statistics = {
  valid_samples: number;
  missing_or_invalid_samples: number;
  minimum: number | null;
  maximum: number | null;
  mean: number | null;
  standard_deviation: number | null;
  rms: number | null;
};

type SignalResponse = {
  dataset_id: string;
  filename: string;
  total_rows: number;
  window_rows: number;
  returned_points: number;
  downsampled: boolean;
  recording_start_time: number;
  recording_end_time: number;
  start_time: number;
  end_time: number;
  duration_seconds: number;
  time: number[];
  signals: Record<string, (number | null)[]>;
  statistics: Record<string, Statistics>;
  sampling: {
    median_interval_seconds: number;
    estimated_frequency_hz: number;
    duplicate_timestamp_count: number;
    irregular_interval_count: number;
    irregular_interval_percentage: number;
    frequency_note: string;
  };
};

type Props = {
  datasets: Dataset[];
  selectedDataset: string;
  onDatasetChange: (id: string) => void;
};

const SIGNAL_GROUPS = [
  {
    title: "PV-side measurements",
    columns: ["Ipv", "Vpv", "Vdc"],
  },
  {
    title: "Three-phase current",
    columns: ["ia", "ib", "ic"],
  },
  {
    title: "Three-phase voltage",
    columns: ["va", "vb", "vc"],
  },
  {
    title: "System measurements",
    columns: ["Iabc", "If", "Vabc", "Vf"],
  },
];

const COLORS = [
  "#e9bd5b",
  "#54c6a1",
  "#76a9ef",
  "#d58de8",
  "#e98d79",
  "#65c9d9",
];

function formatValue(value: number | null | undefined, digits = 5) {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return "—";
  }
  return value.toFixed(digits);
}

export default function SignalAnalysis({
  datasets,
  selectedDataset,
  onDatasetChange,
}: Props) {
  const [selectedSignals, setSelectedSignals] = useState<string[]>([
    "va",
    "vb",
    "vc",
  ]);
  const [startTime, setStartTime] = useState("0");
  const [endTime, setEndTime] = useState("");
  const [result, setResult] = useState<SignalResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [maxPoints, setMaxPoints] = useState("10000");

  const dataset = datasets.find(
    (item) => item.dataset_id === selectedDataset
  );

  useEffect(() => {
    setResult(null);
    setError("");
    setStartTime("0");
    setEndTime(
      dataset ? String(dataset.duration_seconds) : ""
    );

    if (dataset) {
      const available = dataset.columns.filter(
        (column) => column !== "Time"
      );

      setSelectedSignals(
        ["va", "vb", "vc"].filter((column) =>
          available.includes(column)
        ).length
          ? ["va", "vb", "vc"].filter((column) =>
              available.includes(column)
            )
          : available.slice(0, 1)
      );
    } else {
      setSelectedSignals([]);
    }
  }, [selectedDataset, dataset?.duration_seconds]);

  const toggleSignal = (column: string) => {
    setSelectedSignals((current) =>
      current.includes(column)
        ? current.filter((item) => item !== column)
        : [...current, column]
    );
  };

  const loadSignals = async () => {
    if (!selectedDataset) {
      setError("Select a dataset first.");
      return;
    }

    if (selectedSignals.length === 0) {
      setError("Select at least one measurement.");
      return;
    }

    const start = Number(startTime);
    const end = Number(endTime);
    const limit = Number(maxPoints);

    if (!Number.isFinite(start) || !Number.isFinite(end) || start >= end) {
      setError("Enter a valid start and end time.");
      return;
    }

    if (!Number.isInteger(limit) || limit < 100 || limit > 10000) {
      setError("Maximum points must be between 100 and 10,000.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const params = new URLSearchParams();

      selectedSignals.forEach((column) =>
        params.append("columns", column)
      );

      params.set("start_time", String(start));
      params.set("end_time", String(end));
      params.set("max_points", String(limit));

      const response = await fetch(
        `${API}/datasets/${selectedDataset}/signals?${params.toString()}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to retrieve signal data."
        );
      }

      setResult(data as SignalResponse);
    } catch (err) {
      setResult(null);
      setError(
        err instanceof Error
          ? err.message
          : "An unexpected signal analysis error occurred."
      );
    } finally {
      setLoading(false);
    }
  };

  const chartData = useMemo<Data[]>(() => {
    if (!result) return [];

    return selectedSignals
      .filter((column) => result.signals[column])
      .map((column, index) => ({
        type: "scattergl",
        mode: "lines",
        name: column,
        x: result.time,
        y: result.signals[column],
        line: {
          color: COLORS[index % COLORS.length],
          width: 1.5,
        },
        connectgaps: false,
        hovertemplate:
          `<b>${column}</b><br>` +
          "Time: %{x:.6f} s<br>" +
          "Value: %{y:.6f}<extra></extra>",
      }));
  }, [result, selectedSignals]);

  const chartLayout = useMemo<Partial<Layout>>(
    () => ({
      autosize: true,
      height: 430,
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "#0e1a2a",
      font: {
        color: "#aebdd0",
        family: "Inter, Arial, sans-serif",
        size: 11,
      },
      margin: { l: 65, r: 25, t: 25, b: 60 },
      xaxis: {
        title: { text: "Time (seconds)" },
        gridcolor: "#24354a",
        zerolinecolor: "#42536a",
        linecolor: "#35475e",
        automargin: true,
      },
      yaxis: {
        title: { text: "Measurement value" },
        gridcolor: "#24354a",
        zerolinecolor: "#42536a",
        linecolor: "#35475e",
        automargin: true,
      },
      legend: {
        orientation: "h",
        y: -0.2,
      },
      hovermode: "x unified",
    }),
    []
  );

  return (
    <div className="signal-workspace">
      <section className="panel signal-controls">
        <div className="panel-header">
          <div>
            <h2>Signal Configuration</h2>
            <p>Choose a recording, electrical measurements and analysis window.</p>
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

          <label className="signal-field">
            <span>START TIME (SECONDS)</span>
            <input
              className="signal-input"
              type="number"
              step="any"
              value={startTime}
              onChange={(event) => setStartTime(event.target.value)}
            />
          </label>

          <label className="signal-field">
            <span>END TIME (SECONDS)</span>
            <input
              className="signal-input"
              type="number"
              step="any"
              value={endTime}
              onChange={(event) => setEndTime(event.target.value)}
            />
          </label>

          <label className="signal-field">
            <span>MAXIMUM DISPLAY POINTS</span>
            <select
              className="dataset-select"
              value={maxPoints}
              onChange={(event) => setMaxPoints(event.target.value)}
            >
              <option value="1000">1,000</option>
              <option value="2000">2,000</option>
              <option value="5000">5,000</option>
              <option value="10000">10,000</option>
            </select>
          </label>
        </div>

        <div className="signal-selection">
          <div className="signal-selection-heading">
            <strong>MEASUREMENT CHANNELS</strong>
            <span>{selectedSignals.length} selected</span>
          </div>

          {SIGNAL_GROUPS.map((group) => {
            const available = group.columns.filter((column) =>
              dataset?.columns.includes(column)
            );

            if (!available.length) return null;

            return (
              <div className="signal-group" key={group.title}>
                <span className="signal-group-title">{group.title}</span>
                <div className="signal-checkboxes">
                  {available.map((column) => (
                    <label className="signal-checkbox" key={column}>
                      <input
                        type="checkbox"
                        checked={selectedSignals.includes(column)}
                        onChange={() => toggleSignal(column)}
                      />
                      <span>{column}</span>
                    </label>
                  ))}
                </div>
              </div>
            );
          })}
        </div>

        <div className="signal-actions">
          <button
            className="primary-button"
            disabled={loading || !dataset}
            onClick={() => void loadSignals()}
          >
            {loading ? "Processing signals..." : "Run Signal Analysis →"}
          </button>

          <span className="signal-hint">
            Statistics are calculated from all samples in the selected window.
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
          <div className="coming-icon">∿</div>
          <h2>Signal Analysis Workspace</h2>
          <p>
            Select an uploaded dataset, choose its electrical measurements
            and define a time window to inspect the original signal samples.
          </p>
        </section>
      )}

      {loading && (
        <section className="panel signal-empty">
          <div className="signal-loading-indicator" />
          <h2>Processing electrical measurements</h2>
          <p>Retrieving and analysing the selected time window.</p>
        </section>
      )}

      {result && !loading && (
        <>
          <section className="metric-grid compact-metrics signal-metrics">
            <div className="metric-card">
              <div className="metric-top">WINDOW SAMPLES</div>
              <div className="metric-value">
                {result.window_rows.toLocaleString()}
                <small>samples</small>
              </div>
              <div className="metric-detail">Original samples in window</div>
            </div>

            <div className="metric-card">
              <div className="metric-top">DISPLAY POINTS</div>
              <div className="metric-value">
                {result.returned_points.toLocaleString()}
                <small>points</small>
              </div>
              <div className="metric-detail">
                {result.downsampled ? "Downsampled for display" : "Full window resolution"}
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-top">ESTIMATED SAMPLING</div>
              <div className="metric-value">
                {formatValue(result.sampling.estimated_frequency_hz, 2)}
                <small>Hz</small>
              </div>
              <div className="metric-detail">Timestamp-derived estimate</div>
            </div>

            <div className="metric-card">
              <div className="metric-top">TIME WINDOW</div>
              <div className="metric-value">
                {formatValue(result.duration_seconds, 3)}
                <small>seconds</small>
              </div>
              <div className="metric-detail">Selected recording interval</div>
            </div>
          </section>

          <section className="panel signal-chart-panel">
            <div className="panel-header">
              <div>
                <h2>Electrical Waveform Analysis</h2>
                <p>{result.filename} · {selectedSignals.join(", ")}</p>
              </div>
              <span className="pill pill-online">DATA LOADED</span>
            </div>

            <div className="signal-chart">
              <Plot
                data={chartData}
                layout={chartLayout}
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
              X-axis: recorded time in seconds. Y-axis: source measurement
              values. No engineering units are assumed.
            </div>
          </section>

          <section className="panel signal-statistics-panel">
            <div className="panel-header">
              <div>
                <h2>Signal Statistics</h2>
                <p>Computed using all valid samples in the selected window.</p>
              </div>
            </div>

            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>MEASUREMENT</th>
                    <th>VALID SAMPLES</th>
                    <th>MINIMUM</th>
                    <th>MAXIMUM</th>
                    <th>MEAN</th>
                    <th>STD. DEV.</th>
                    <th>RMS</th>
                    <th>INVALID</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedSignals.map((column) => {
                    const stats = result.statistics[column];
                    if (!stats) return null;

                    return (
                      <tr key={column}>
                        <td><strong>{column}</strong></td>
                        <td>{stats.valid_samples.toLocaleString()}</td>
                        <td>{formatValue(stats.minimum)}</td>
                        <td>{formatValue(stats.maximum)}</td>
                        <td>{formatValue(stats.mean)}</td>
                        <td>{formatValue(stats.standard_deviation)}</td>
                        <td>{formatValue(stats.rms)}</td>
                        <td>{stats.missing_or_invalid_samples}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <section className="panel signal-quality-panel">
            <div className="panel-header">
              <div>
                <h2>Sampling & Data Quality</h2>
                <p>Timestamp and recording consistency indicators.</p>
              </div>
            </div>

            <div className="detail-grid">
              <div className="detail-item">
                <span>Median sampling interval</span>
                <strong>{formatValue(result.sampling.median_interval_seconds, 9)} s</strong>
              </div>
              <div className="detail-item">
                <span>Duplicate timestamps</span>
                <strong>{result.sampling.duplicate_timestamp_count}</strong>
              </div>
              <div className="detail-item">
                <span>Irregular intervals</span>
                <strong>{result.sampling.irregular_interval_count}</strong>
              </div>
              <div className="detail-item">
                <span>Irregular interval percentage</span>
                <strong>{formatValue(result.sampling.irregular_interval_percentage, 4)}%</strong>
              </div>
            </div>

            <div className="development-note">
              <strong>Sampling interpretation</strong>
              <span>{result.sampling.frequency_note}</span>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
