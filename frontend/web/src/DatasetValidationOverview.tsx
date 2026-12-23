type RecordingResult = {
  name: string;
  mode: "IPPT" | "MPPT";
  pv: number;
  dc: number;
  grid: number;
};

const RECORDINGS: RecordingResult[] = [
  { name: "F0L", mode: "IPPT", pv: 1, dc: 0, grid: 0 },
  { name: "F0M", mode: "MPPT", pv: 0, dc: 0, grid: 0 },
  { name: "F1L", mode: "IPPT", pv: 0, dc: 1, grid: 5 },
  { name: "F1M", mode: "MPPT", pv: 1, dc: 1, grid: 1 },
  { name: "F2L", mode: "IPPT", pv: 0, dc: 1, grid: 44 },
  { name: "F2M", mode: "MPPT", pv: 0, dc: 1, grid: 1 },
  { name: "F3L", mode: "IPPT", pv: 5, dc: 1, grid: 1 },
  { name: "F3M", mode: "MPPT", pv: 0, dc: 1, grid: 1 },
  { name: "F4L", mode: "IPPT", pv: 0, dc: 0, grid: 0 },
  { name: "F4M", mode: "MPPT", pv: 0, dc: 0, grid: 1 },
  { name: "F5L", mode: "IPPT", pv: 1, dc: 1, grid: 1 },
  { name: "F5M", mode: "MPPT", pv: 2, dc: 1, grid: 1 },
  { name: "F6L", mode: "IPPT", pv: 4, dc: 0, grid: 0 },
  { name: "F6M", mode: "MPPT", pv: 1, dc: 0, grid: 0 },
  { name: "F7L", mode: "IPPT", pv: 0, dc: 0, grid: 0 },
  { name: "F7M", mode: "MPPT", pv: 0, dc: 1, grid: 1 },
];

const TOTAL_EVENTS = 81;
const PV_TOTAL = 15;
const DC_TOTAL = 9;
const GRID_TOTAL = 57;

export default function DatasetValidationOverview() {
  const calculatedTotal = RECORDINGS.reduce(
    (sum, item) => sum + item.pv + item.dc + item.grid,
    0
  );

  const subsystemTotals = [
    { label: "PV Side", value: PV_TOTAL, className: "validation-pv" },
    { label: "DC Link", value: DC_TOTAL, className: "validation-dc" },
    { label: "Grid Side", value: GRID_TOTAL, className: "validation-grid" },
  ];

  return (
    <section className="validation-overview">
      <div className="panel validation-header">
        <div>
          <div className="eyebrow">COMPLETED DATASET VALIDATION</div>
          <h2>Dataset-Wide Validation Overview</h2>
          <p>
            Consolidated temporal anomaly results from the 16 GPVS-Faults
            experimental recordings.
          </p>
        </div>
        <span className="pill pill-pending">EXPERIMENTAL RESULTS</span>
      </div>

      <div className="metric-grid validation-metrics">
        <div className="metric-card">
          <div className="metric-top">RECORDINGS ANALYSED</div>
          <div className="metric-value">16<small>recordings</small></div>
          <div className="metric-detail">16 successful | 0 failed</div>
        </div>

        <div className="metric-card">
          <div className="metric-top">QUALIFIED EVENT RECORDS</div>
          <div className="metric-value">{TOTAL_EVENTS}<small>events</small></div>
          <div className="metric-detail">Across all three subsystems</div>
        </div>

        <div className="metric-card">
          <div className="metric-top">SUBSYSTEMS EVALUATED</div>
          <div className="metric-value">3<small>subsystems</small></div>
          <div className="metric-detail">PV / DC Link / Grid</div>
        </div>

        <div className="metric-card">
          <div className="metric-top">CUMULATIVE EVENT DURATION</div>
          <div className="metric-value">91.38<small>seconds</small></div>
          <div className="metric-detail">Sum across subsystem event records</div>
        </div>
      </div>

      <section className="panel validation-panel">
        <div className="panel-header">
          <div>
            <h2>Event Distribution by Subsystem</h2>
            <p>Persistence-qualified event records in the validation export.</p>
          </div>
          <span className="pill pill-pending">81 TOTAL</span>
        </div>

        <div className="validation-distribution">
          {subsystemTotals.map((item) => (
            <div className="validation-distribution-row" key={item.label}>
              <div className="validation-distribution-label">
                <span>{item.label}</span>
                <strong>{item.value}</strong>
              </div>
              <div className="validation-track">
                <div
                  className={`validation-fill ${item.className}`}
                  style={{ width: `${(item.value / TOTAL_EVENTS) * 100}%` }}
                />
              </div>
              <span className="validation-percentage">
                {((item.value / TOTAL_EVENTS) * 100).toFixed(1)}%
              </span>
            </div>
          ))}
        </div>
      </section>

      <section className="panel validation-panel">
        <div className="panel-header">
          <div>
            <h2>Recording-Wise Event Summary</h2>
            <p>
              Event records grouped by recording and operating mode.
              L = IPPT ? M = MPPT.
            </p>
          </div>
        </div>

        <div className="table-scroll">
          <table className="validation-table">
            <thead>
              <tr>
                <th>RECORDING</th>
                <th>MODE</th>
                <th>PV SIDE</th>
                <th>DC LINK</th>
                <th>GRID SIDE</th>
                <th>TOTAL EVENTS</th>
              </tr>
            </thead>
            <tbody>
              {RECORDINGS.map((item) => {
                const total = item.pv + item.dc + item.grid;

                return (
                  <tr key={item.name}>
                    <td><strong>{item.name}</strong></td>
                    <td>{item.mode}</td>
                    <td>{item.pv}</td>
                    <td>{item.dc}</td>
                    <td>{item.grid}</td>
                    <td>
                      <strong className={total > 0 ? "validation-event-count" : ""}>
                        {total}
                      </strong>
                    </td>
                  </tr>
                );
              })}
              <tr className="validation-total-row">
                <td colSpan={2}>TOTAL</td>
                <td>{PV_TOTAL}</td>
                <td>{DC_TOTAL}</td>
                <td>{GRID_TOTAL}</td>
                <td>{calculatedTotal}</td>
              </tr>
            </tbody>
          </table>
        </div>

        {calculatedTotal !== TOTAL_EVENTS && (
          <p className="validation-warning">
            The displayed recording totals do not match the expected validation
            total. Check the source export.
          </p>
        )}
      </section>

      <section className="validation-findings-grid">
        <div className="panel validation-finding">
          <span className="validation-finding-tag">FAULT-FREE CONTROLS</span>
          <h3>F0L and F0M</h3>
          <p>
            F0L produced one short PV-side event (0.06 s), a nuisance-event
            candidate. F0M produced no persistence-qualified events.
          </p>
        </div>

        <div className="panel validation-finding">
          <span className="validation-finding-tag">FRAGMENTED DETECTIONS</span>
          <h3>F2L Grid Side</h3>
          <p>
            44 separate grid-side event records were reported. The events are
            retained as separate records; automatic merging has not been applied.
          </p>
        </div>

        <div className="panel validation-finding">
          <span className="validation-finding-tag">ZERO QUALIFIED EVENTS</span>
          <h3>F4L and F7L</h3>
          <p>
            Neither recording produced a persistence-qualified event. This is
            a potential missed-detection concern, not a confirmed false negative.
          </p>
        </div>
      </section>

      <div className="development-note validation-caveat">
        <strong>Interpretation and validation limitations</strong>
        <span>
          These are precomputed results from the completed historical dataset
          validation export, not live measurements. Event records are statistical
          detector outputs, not independently confirmed physical faults.
        </span>
        <span>
          The results do not establish classification accuracy, fault-location
          accuracy, precision, recall or a general false-alarm rate. The method
          remains experimental and requires independent ground-truth validation.
        </span>
        <span>
          Source: results/metrics/temporal_validation_20261219_142834
        </span>
      </div>
    </section>
  );
}
