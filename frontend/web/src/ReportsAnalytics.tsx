import DatasetValidationOverview from "./DatasetValidationOverview";

type RecordingResult = {
  recording: string;
  mode: "IPPT" | "MPPT";
  pv: number;
  dc: number;
  grid: number;
};

const RECORDINGS: RecordingResult[] = [
  { recording: "F0L", mode: "IPPT", pv: 1, dc: 0, grid: 0 },
  { recording: "F0M", mode: "MPPT", pv: 0, dc: 0, grid: 0 },
  { recording: "F1L", mode: "IPPT", pv: 0, dc: 1, grid: 5 },
  { recording: "F1M", mode: "MPPT", pv: 1, dc: 1, grid: 1 },
  { recording: "F2L", mode: "IPPT", pv: 0, dc: 1, grid: 44 },
  { recording: "F2M", mode: "MPPT", pv: 0, dc: 1, grid: 1 },
  { recording: "F3L", mode: "IPPT", pv: 5, dc: 1, grid: 1 },
  { recording: "F3M", mode: "MPPT", pv: 0, dc: 1, grid: 1 },
  { recording: "F4L", mode: "IPPT", pv: 0, dc: 0, grid: 0 },
  { recording: "F4M", mode: "MPPT", pv: 0, dc: 0, grid: 1 },
  { recording: "F5L", mode: "IPPT", pv: 1, dc: 1, grid: 1 },
  { recording: "F5M", mode: "MPPT", pv: 2, dc: 1, grid: 1 },
  { recording: "F6L", mode: "IPPT", pv: 4, dc: 0, grid: 0 },
  { recording: "F6M", mode: "MPPT", pv: 1, dc: 0, grid: 0 },
  { recording: "F7L", mode: "IPPT", pv: 0, dc: 0, grid: 0 },
  { recording: "F7M", mode: "MPPT", pv: 0, dc: 1, grid: 1 },
];

function downloadCsv() {
  const header = [
    "Recording",
    "Operating Mode",
    "PV Side Events",
    "DC Link Events",
    "Grid Side Events",
    "Total Events",
  ];

  const rows = RECORDINGS.map((item) => [
    item.recording,
    item.mode,
    item.pv,
    item.dc,
    item.grid,
    item.pv + item.dc + item.grid,
  ]);

  rows.push([
    "TOTAL",
    "",
    15,
    9,
    57,
    81,
  ]);

  const csv = [
    header.join(","),
    ...rows.map((row) => row.join(",")),
  ].join("\r\n");

  const blob = new Blob(["\uFEFF", csv], {
    type: "text/csv;charset=utf-8;",
  });

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = "SolarIntel_Temporal_Validation_Results.csv";
  document.body.appendChild(link);
  link.click();
  link.remove();

  URL.revokeObjectURL(url);
}

export default function ReportsAnalytics() {
  return (
    <div className="reports-page">
      <section className="panel reports-intro">
        <div>
          <div className="eyebrow">VALIDATION REPORTS</div>
          <h2>Temporal Anomaly Detection Report</h2>
          <p>
            Consolidated results from the completed GPVS-Faults
            dataset-wide temporal anomaly analysis.
          </p>
          <span className="pill pill-pending">
            EXPERIMENTAL VALIDATION
          </span>
        </div>

        <button
          type="button"
          onClick={downloadCsv}
          style={{
            background: "#e7b94f",
            color: "#111827",
            border: "1px solid #e7b94f",
            borderRadius: "8px",
            padding: "12px 18px",
            fontWeight: 700,
            cursor: "pointer",
            whiteSpace: "nowrap",
          }}
        >
          Download CSV
        </button>
      </section>

      <DatasetValidationOverview />

      <section className="panel reports-export-note">
        <div className="eyebrow">REPORT EXPORT</div>
        <h3>Recording-Level Results</h3>
        <p>
          The CSV export contains the 16 recording identifiers, operating
          modes, persistence-qualified event counts for each subsystem,
          and the consolidated totals. It can be opened in spreadsheet
          software for further analysis.
        </p>
        <p>
          Export source: results/metrics/temporal_validation_20261219_142834
        </p>
      </section>
    </div>
  );
}
