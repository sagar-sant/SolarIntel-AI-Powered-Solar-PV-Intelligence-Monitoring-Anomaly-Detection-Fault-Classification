import { Suspense, lazy, useCallback, useEffect, useState } from "react";
import type { LucideIcon } from "lucide-react";
import {
  Activity, AlertTriangle, ArrowRight, BarChart3, BrainCircuit,
  CalendarDays, Check, ChevronDown, Database, FileSpreadsheet,
  HardDrive, LayoutDashboard, LocateFixed, Radio, RefreshCw,
  Rows3, Server, Settings, ShieldAlert, Sun, Upload, X
} from "lucide-react";
import "./App.css";
const SignalAnalysis = lazy(() => import("./SignalAnalysis"));
const FaultDetection = lazy(() => import("./FaultDetection"));
const FaultLocalization = lazy(() => import("./FaultLocalization"));
const ReportsAnalytics = lazy(() => import("./ReportsAnalytics"));
const ModelEvaluation = lazy(() => import("./ModelEvaluation"));
import ResearchSnapshot from "./ResearchSnapshot";

const API = "http://127.0.0.1:8000/api/v1";

type Dataset = {
  dataset_id: string;
  filename: string;
  rows: number;
  columns: string[];
  time_column: string;
  duration_seconds: number;
  missing_values: number;
  duplicate_rows: number;
  status: string;
  uploaded_at: string;
  warnings: string[];
};

type DatasetListResponse = {
  count: number;
  datasets: Dataset[];
};

type Page =
  | "overview"
  | "datasets"
  | "signals"
  | "faults"
  | "localization"
  | "model-evaluation"
  | "reports"
  | "settings";

const navigation: { id: Page; label: string; icon: LucideIcon; group: string }[] = [
  { id: "overview", label: "System Overview", icon: LayoutDashboard, group: "MONITORING" },
  { id: "datasets", label: "Dataset Management", icon: Database, group: "MONITORING" },
  { id: "signals", label: "Signal Analysis", icon: Activity, group: "ANALYSIS" },
  { id: "faults", label: "Fault Detection", icon: ShieldAlert, group: "ANALYSIS" },
  { id: "localization", label: "Fault Localization", icon: LocateFixed, group: "ANALYSIS" },
  { id: "model-evaluation", label: "Model Evaluation", icon: BarChart3, group: "ANALYSIS" },
  { id: "reports", label: "Reports & Analytics", icon: FileSpreadsheet, group: "SYSTEM" },
  { id: "settings", label: "Settings", icon: Settings, group: "SYSTEM" },
];

function App() {
  const [page, setPage] = useState<Page>("overview");
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [backendOnline, setBackendOnline] = useState(false);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [selectedDataset, setSelectedDataset] = useState("");

  const refreshData = useCallback(async () => {
    setLoading(true);
    try {
      const [healthResponse, datasetsResponse] = await Promise.all([
        fetch(`${API}/health`),
        fetch(`${API}/datasets`),
      ]);

      setBackendOnline(healthResponse.ok);

      if (!datasetsResponse.ok) {
        throw new Error("Could not retrieve datasets from the backend.");
      }

      const data: DatasetListResponse = await datasetsResponse.json();
      setDatasets(data.datasets ?? []);
    } catch (err) {
      setBackendOnline(false);
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to the backend."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshData();
  }, [refreshData]);

  async function handleUpload(file?: File) {
    if (!file) return;

    setMessage("");
    setError("");

    if (!file.name.toLowerCase().endsWith(".csv")) {
      setError("Please select a CSV file.");
      return;
    }

    setUploading(true);

    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch(`${API}/datasets/upload`, {
        method: "POST",
        body: formData,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.detail || result.message || "CSV upload failed."
        );
      }

      setMessage(
        `${result.filename} uploaded successfully. ${Number(result.rows).toLocaleString()} rows validated.`
      );
      setPage("datasets");
      await refreshData();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "An unexpected upload error occurred."
      );
    } finally {
      setUploading(false);
    }
  }

  const totalRows = datasets.reduce((sum, item) => sum + item.rows, 0);
  const warningCount = datasets.reduce(
    (sum, item) => sum + (item.warnings?.length ?? 0),
    0
  );

  const pageTitle = navigation.find((item) => item.id === page)?.label ?? "System Overview";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><Sun size={25} strokeWidth={2.2} /></div>
          <div>
            <div className="brand-name">SOLAR<span>INTEL</span></div>
            <div className="brand-subtitle">PV INTELLIGENCE PLATFORM</div>
          </div>
        </div>

        <div className="plant-selector">
          <div className="plant-icon"><Sun size={17} /></div>
          <div className="plant-info">
            <span className="muted-label">WORKSPACE</span>
            <strong>Solar PV System</strong>
          </div>
          <span className="selector-arrow"><ChevronDown size={15} /></span>
        </div>

        {["MONITORING", "ANALYSIS", "SYSTEM"].map((group) => (
          <div className="nav-group" key={group}>
            <div className="nav-heading">{group}</div>
            {navigation
              .filter((item) => item.group === group)
              .map((item) => (
                <button
                  key={item.id}
                  className={`nav-item ${page === item.id ? "active" : ""}`}
                  onClick={() => {
                    setPage(item.id);
                    setMessage("");
                    setError("");
                  }}
                >
                  <span className="nav-icon"><item.icon size={17} strokeWidth={1.8} /></span>
                  <span>{item.label}</span>
                  {page === item.id && <span className="active-indicator" />}
                </button>
              ))}
          </div>
        ))}

        <div className="sidebar-bottom">
          <div className="connection-card">
            <span className={`status-dot ${backendOnline ? "online" : "offline"}`} />
            <div>
              <strong>Backend API</strong>
              <span>{backendOnline ? "Connected" : "Disconnected"}</span>
            </div>
          </div>
          <div className="sidebar-version">PLATFORM VERSION 0.1.0</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <span>PLATFORM</span><span className="crumb-divider">/</span>
            <strong>{pageTitle.toUpperCase()}</strong>
          </div>
          <div className="topbar-right">
            <div className="environment-tag"><span /> DEVELOPMENT ENVIRONMENT</div>
            <button className="refresh-button" onClick={() => void refreshData()} title="Refresh data">
              <RefreshCw size={14} /><span>Refresh</span>
            </button>
            <div className="user-avatar">AI</div>
          </div>
        </header>

        <div className="content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">SOLAR PV / INTELLIGENT MONITORING</div>
              <h1>{pageTitle}</h1>
              <p className="page-description">
                {page === "overview" && "Monitor your solar photovoltaic data and platform services."}
                {page === "datasets" && "Upload, validate and manage your solar system datasets."}
                {page === "signals" && "Explore electrical measurements and prepare signal analysis."}
                {page === "faults" && "Experimental temporal anomaly detection and dataset-wide validation results."}
                {page === "localization" && "Investigate affected electrical subsystems and fault locations."}
                {page === "model-evaluation" && "Review supervised scenario classification performance and validation results."}
                {page === "reports" && "Review dataset statistics and analysis outputs."}
                {page === "settings" && "Platform configuration and service connection information."}
              </p>
            </div>
            <div className="date-chip"><span className="date-icon"><CalendarDays size={13} /></span> DATA-DRIVEN MONITORING</div>
          </div>

          {(message || error) && (
            <div className={`notice ${error ? "notice-error" : "notice-success"}`}>
              <span>{error ? <AlertTriangle size={16} /> : <Check size={16} />}</span>
              <div>{error || message}</div>
              <button onClick={() => { setMessage(""); setError(""); }} aria-label="Dismiss notification"><X size={16} /></button>
            </div>
          )}

          {page === "overview" && (
            <>
              <section className="metric-grid">
                <MetricCard label="UPLOADED DATASETS" value={String(datasets.length)} unit="datasets" detail="Stored CSV recordings" icon={<Database size={16} />} />
                <MetricCard label="TOTAL DATA RECORDS" value={totalRows.toLocaleString()} unit="rows" detail="Across uploaded datasets" icon={<Rows3 size={16} />} />
                <MetricCard label="DATA QUALITY WARNINGS" value={String(warningCount)} unit="warnings" detail="Reported during upload" icon={<AlertTriangle size={16} />} />
                <MetricCard label="BACKEND SERVICE" value={backendOnline ? "Online" : "Offline"} unit="API status" detail={backendOnline ? "FastAPI responding" : "API connection unavailable"} icon={<Server size={16} />} status={backendOnline} />
              </section>

              <ResearchSnapshot onViewModelEvaluation={() => setPage("model-evaluation")} />

              <div className="section-grid">
                <section className="panel overview-panel">
                  <PanelHeader title="Platform Status" subtitle="Application service connectivity" />
                  <div className="service-row">
                    <div className="service-symbol"><Server size={16} /></div>
                    <div className="service-details">
                      <strong>FastAPI Backend</strong>
                      <span>http://127.0.0.1:8000</span>
                    </div>
                    <StatusPill online={backendOnline} />
                  </div>
                  <div className="service-row">
                    <div className="service-symbol storage-symbol"><HardDrive size={16} /></div>
                    <div className="service-details">
                      <strong>Dataset Storage</strong>
                      <span>Local CSV and JSON metadata storage</span>
                    </div>
                    <StatusPill online={backendOnline} />
                  </div>
                  <div className="service-row">
                    <div className="service-symbol ai-symbol"><BrainCircuit size={17} /></div>
                    <div className="service-details">
                      <strong>AI Analysis Engine</strong>
                      <span>AI-based monitoring, fault detection, localization and ML-based scenario classification</span>
                    </div>
                    <span className="pill pill-online">CONNECTED</span>
                  </div>
                  <div className="service-row">
                    <div className="service-symbol live-symbol"><Radio size={16} /></div>
                    <div className="service-details">
                      <strong>Live Hardware Telemetry</strong>
                      <span>Optional future integration for real-time PV system data</span>
                    </div>
                    <span className="pill pill-optional">OPTIONAL</span>
                  </div>
                </section>

                <section className="panel upload-panel">
                  <PanelHeader title="Quick Dataset Upload" subtitle="Import a historical solar PV CSV recording" />
                  <label className={`upload-zone ${uploading ? "uploading" : ""}`}>
                    <input
                      type="file"
                      accept=".csv,text/csv"
                      disabled={uploading}
                      onChange={(event) => {
                        void handleUpload(event.target.files?.[0]);
                        event.currentTarget.value = "";
                      }}
                    />
                    <div className="upload-icon"><Upload size={21} /></div>
                    <strong>{uploading ? "Uploading and validating..." : "Select a CSV file to upload"}</strong>
                    <span>CSV format ? Maximum size 200 MB</span>
                    <span className="browse-button">{uploading ? "PLEASE WAIT" : "BROWSE FILES"}</span>
                  </label>
                  <div className="upload-footnote">Files are validated and stored by the backend API.</div>
                </section>
              </div>

              <section className="panel table-panel">
                <PanelHeader
                  title="Recent Datasets"
                  subtitle="Recently uploaded recordings"
                  action={<button className="text-button" onClick={() => setPage("datasets")}>View all datasets <ArrowRight size={13} /></button>}
                />
                <DatasetTable datasets={datasets.slice(0, 5)} loading={loading} onSelect={(item) => { setSelectedDataset(item.dataset_id); setPage("signals"); }} />
              </section>
            </>
          )}

          {page === "datasets" && (
            <>
              <section className="panel upload-wide">
                <div>
                  <div className="eyebrow">DATA INGESTION</div>
                  <h2>Import a new dataset</h2>
                  <p>Upload a CSV recording for structural validation and storage.</p>
                </div>
                <label className={`primary-button file-button ${uploading ? "disabled" : ""}`}>
                  {uploading ? "Uploading..." : "+ Upload CSV"}
                  <input
                    type="file"
                    accept=".csv,text/csv"
                    disabled={uploading}
                    onChange={(event) => {
                      void handleUpload(event.target.files?.[0]);
                      event.currentTarget.value = "";
                    }}
                  />
                </label>
              </section>
              <section className="metric-grid compact-metrics">
                <MetricCard label="DATASETS" value={String(datasets.length)} unit="files" detail="Uploaded recordings" icon={<Database size={16} />} />
                <MetricCard label="TOTAL ROWS" value={totalRows.toLocaleString()} unit="records" detail="Combined data volume" icon={<Rows3 size={16} />} />
                <MetricCard label="WARNINGS" value={String(warningCount)} unit="items" detail="Validation warnings" icon={<AlertTriangle size={16} />} />
                <MetricCard label="STORAGE" value="Local" unit="filesystem" detail="CSV and JSON metadata" icon={<HardDrive size={16} />} />
              </section>
              <section className="panel table-panel">
                <PanelHeader title="Dataset Registry" subtitle={`${datasets.length} dataset(s) available`} />
                <DatasetTable datasets={datasets} loading={loading} onSelect={(item) => { setSelectedDataset(item.dataset_id); setPage("signals"); }} />
              </section>
            </>
          )}
          {page === "signals" && (
            <Suspense fallback={<div className="panel detail-panel">Loading Signal Analysis...</div>}>
              <SignalAnalysis
                datasets={datasets}
                selectedDataset={selectedDataset}
                onDatasetChange={setSelectedDataset}
              />
            </Suspense>
          )}

          {page === "faults" && (
            <Suspense fallback={<div className="panel detail-panel">Loading Fault Detection...</div>}>
              <FaultDetection
                datasets={datasets}
                selectedDataset={selectedDataset}
                onDatasetChange={setSelectedDataset}
              />
            </Suspense>
          )}

          {page === "localization" && (
            <Suspense fallback={<div className="panel detail-panel">Loading Fault Localization...</div>}>
              <FaultLocalization
                datasets={datasets}
                selectedDataset={selectedDataset}
                onDatasetChange={setSelectedDataset}
              />
            </Suspense>
          )}

          {page === "model-evaluation" && (
            <Suspense fallback={<div className="panel detail-panel">Loading Model Evaluation...</div>}>
              <ModelEvaluation />
            </Suspense>
          )}

          {page === "reports" && (
            <Suspense fallback={<div className="panel detail-panel">Loading Reports & Analytics...</div>}>
              <ReportsAnalytics />
            </Suspense>
          )}

          {page === "settings" && (
            <section className="panel detail-panel">
              <PanelHeader title="Connection Settings" subtitle="Current local development configuration" />
              <div className="settings-row"><div><strong>Backend API URL</strong><span>FastAPI service endpoint</span></div><code>{API}</code></div>
              <div className="settings-row"><div><strong>Frontend development server</strong><span>Vite development environment</span></div><code>http://localhost:5173</code></div>
              <div className="settings-row"><div><strong>Backend connectivity</strong><span>Health endpoint check</span></div><StatusPill online={backendOnline} /></div>
              <div className="development-note"><strong>Configuration is currently local.</strong><span>Authentication, production deployment, database configuration and hardware telemetry settings have not yet been implemented.</span></div>
            </section>
          )}

          <footer className="footer">
            <span>SOLARINTEL <span className="footer-dot" /> PV INTELLIGENCE PLATFORM</span>
            <span>DEVELOPMENT BUILD 0.1.0</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

function MetricCard({ label, value, unit, detail, icon, status }: {
  label: string; value: string; unit: string; detail: string; icon: React.ReactNode; status?: boolean;
}) {
  return (
    <div className="metric-card">
      <div className="metric-top"><span>{label}</span><div className="metric-icon">{icon}</div></div>
      <div className={`metric-value ${status === true ? "good-value" : status === false ? "bad-value" : ""}`}>{value}<small>{unit}</small></div>
      <div className="metric-detail"><span className="detail-bullet" />{detail}</div>
    </div>
  );
}

function PanelHeader({ title, subtitle, action }: { title: string; subtitle: string; action?: React.ReactNode }) {
  return (
    <div className="panel-header">
      <div><h2>{title}</h2><p>{subtitle}</p></div>
      {action}
    </div>
  );
}

function StatusPill({ online }: { online: boolean }) {
  return <span className={`pill ${online ? "pill-online" : "pill-offline"}`}>{online ? "CONNECTED" : "OFFLINE"}</span>;
}

function DatasetTable({ datasets, loading, onSelect }: {
  datasets: Dataset[]; loading: boolean; onSelect: (item: Dataset) => void;
}) {
  if (loading) return <div className="table-empty">Loading dataset registry...</div>;
  if (!datasets.length) return <EmptyState text="No datasets uploaded yet. Use the upload section to import your first CSV recording." />;

  return (
    <div className="table-scroll">
      <table>
        <thead><tr><th>DATASET NAME</th><th>RECORDS</th><th>COLUMNS</th><th>DATA DURATION</th><th>STATUS</th><th>DETAILS</th></tr></thead>
        <tbody>
          {datasets.map((item) => (
            <tr key={item.dataset_id}>
              <td><div className="file-name"><span className="file-icon">CSV</span><strong>{item.filename}</strong></div></td>
              <td>{item.rows.toLocaleString()}</td>
              <td>{item.columns.length}</td>
              <td>{Number(item.duration_seconds).toFixed(2)} s</td>
              <td><span className="pill pill-online">{item.status?.toUpperCase() || "UPLOADED"}</span></td>
              <td><button className="row-action" onClick={() => onSelect(item)}>Inspect <ArrowRight size={12} /></button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}


function EmptyState({ text }: { text: string }) {
  return <div className="table-empty"><span className="empty-symbol"><FileSpreadsheet size={23} /></span>{text}</div>;
}

export default App;







