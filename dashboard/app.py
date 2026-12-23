from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ============================================================
# APPLICATION CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = ROOT_DIR / "dataset" / "raw"

SCORE_FILE = (
    ROOT_DIR
    / "results"
    / "metrics"
    / "common_reference_analysis"
    / "all_subsystem_time_series_common_reference.csv"
)

APP_TITLE = "Renewable Energy Intelligence Platform"

SIGNAL_GROUPS = {
    "PV Side": ["Ipv", "Vpv"],
    "DC Link": ["Vdc"],
    "Grid Side": [
        "ia", "ib", "ic",
        "va", "vb", "vc",
        "Iabc", "If", "Vabc", "Vf"
    ],
}

SUBSYSTEMS = ["PV_side", "DC_link", "Grid_side"]

SUBSYSTEM_LABELS = {
    "PV_side": "PV Side",
    "DC_link": "DC Link",
    "Grid_side": "Grid Side",
}

# Preliminary thresholds derived from the fault-free recordings.
# These are exploratory reference thresholds, not validated
# operational alarm limits.
THRESHOLDS = {
    "L": {
        "PV_side": 1.357,
        "DC_link": 0.869,
        "Grid_side": 0.548,
    },
    "M": {
        "PV_side": 0.531,
        "DC_link": 1.250,
        "Grid_side": 0.623,
    },
}

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CUSTOM STYLING
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b1120;
    }

    [data-testid="stSidebar"] {
        background-color: #111827;
    }

    [data-testid="stMetric"] {
        background-color: #172033;
        border: 1px solid #26344d;
        padding: 16px;
        border-radius: 10px;
    }

    .main-title {
        font-size: 2rem;
        font-weight: 700;
        color: #f1f5f9;
        margin-bottom: 0;
    }

    .subtitle {
        color: #94a3b8;
        font-size: 0.95rem;
        margin-top: 5px;
    }

    .section-title {
        color: #e2e8f0;
        font-size: 1.2rem;
        font-weight: 600;
        margin-top: 15px;
    }

    .info-note {
        color: #94a3b8;
        font-size: 0.82rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)



# ============================================================
# PREMIUM DARK UI OVERRIDES
# ============================================================

st.markdown(
    """
    <style>
    /* Main application background */
    .stApp,
    [data-testid="stAppViewContainer"] {
        background: #0b1220 !important;
        color: #f1f5f9 !important;
    }

    /* Main content */
    [data-testid="stMain"] {
        background: #0b1220 !important;
    }

    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1600px;
    }

    /* Global typography and contrast */
    .stApp p,
    .stApp span,
    .stApp label,
    .stApp li,
    .stApp h1,
    .stApp h2,
    .stApp h3,
    .stApp h4,
    .stApp h5,
    .stApp h6,
    .stApp [data-testid="stMarkdownContainer"] {
        color: #e2e8f0 !important;
    }

    .stApp [data-testid="stCaptionContainer"],
    .stApp [data-testid="stCaptionContainer"] p {
        color: #94a3b8 !important;
    }

    /* Header and toolbar */
    header[data-testid="stHeader"] {
        background: #0b1220 !important;
    }

    [data-testid="stToolbar"] {
        background: transparent !important;
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: #101a2b !important;
        border-right: 1px solid #26364d;
    }

    section[data-testid="stSidebar"] * {
        color: #e2e8f0 !important;
    }

    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
        color: #94a3b8 !important;
    }

    /* Metric cards */
    [data-testid="stMetric"] {
        background: #172338 !important;
        border: 1px solid #2b3b54 !important;
        border-radius: 12px !important;
        padding: 18px !important;
        box-shadow: 0 4px 14px rgba(0,0,0,0.16);
    }

    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p {
        color: #a9bad0 !important;
        font-size: 0.88rem !important;
    }

    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] div {
        color: #f8fafc !important;
        font-weight: 700 !important;
    }

    /* Select boxes and multiselect */
    .stSelectbox label,
    .stMultiSelect label,
    .stSlider label {
        color: #cbd5e1 !important;
    }

    div[data-baseweb="select"] > div {
        background: #172338 !important;
        border-color: #40516b !important;
        color: #f8fafc !important;
    }

    div[data-baseweb="select"] span {
        color: #f8fafc !important;
    }

    /* Tables */
    [data-testid="stDataFrame"],
    [data-testid="stTable"] {
        border: 1px solid #2b3b54 !important;
        border-radius: 10px !important;
        overflow: hidden;
    }

    /* Alerts and status messages */
    [data-testid="stAlert"] {
        border-radius: 10px !important;
    }

    /* Dividers */
    hr {
        border-color: #2b3b54 !important;
    }

    /* Buttons */
    .stButton button {
        background: #1d4ed8 !important;
        color: #ffffff !important;
        border: 1px solid #3b82f6 !important;
        border-radius: 8px !important;
    }

    /* Application title */
    .main-title {
        color: #f8fafc !important;
        font-size: 2.15rem !important;
        font-weight: 750 !important;
        letter-spacing: -0.6px;
    }

    .subtitle {
        color: #9fb0c7 !important;
        font-size: 1rem !important;
    }

    .section-title {
        color: #f1f5f9 !important;
    }

    /* Plotly containers */
    [data-testid="stPlotlyChart"] {
        background: #111c2e !important;
        border: 1px solid #293a53;
        border-radius: 12px;
        padding: 8px;
    }

    /* Footer */
    .info-note {
        color: #94a3b8 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)



# ============================================================
# STATUS BOX AND ALERT CONTRAST FIX
# ============================================================

st.markdown(
    """
    <style>
    /* All Streamlit success, warning, error and info boxes */
    [data-testid="stAlert"] {
        background: #172338 !important;
        background-color: #172338 !important;
        border: 1px solid #40516b !important;
        border-radius: 10px !important;
        color: #f8fafc !important;
        box-shadow: none !important;
    }

    [data-testid="stAlert"] > div {
        background: #172338 !important;
        background-color: #172338 !important;
        color: #f8fafc !important;
    }

    [data-testid="stAlert"] p,
    [data-testid="stAlert"] span,
    [data-testid="stAlert"] div,
    [data-testid="stAlert"] li,
    [data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
        color: #f8fafc !important;
        -webkit-text-fill-color: #f8fafc !important;
        opacity: 1 !important;
    }

    [data-testid="stAlert"] svg {
        opacity: 1 !important;
    }

    /* Make all Plotly containers visually consistent */
    [data-testid="stPlotlyChart"] {
        background: #111c2e !important;
        border: 1px solid #293a53 !important;
        border-radius: 12px !important;
        padding: 8px !important;
    }

    /* Improve secondary explanatory text */
    .stApp [data-testid="stMarkdownContainer"] p {
        line-height: 1.55;
    }

    /* Ensure sidebar controls remain readable */
    [data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] {
        background-color: #172338 !important;
    }

    [data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] span {
        color: #f8fafc !important;
        -webkit-text-fill-color: #f8fafc !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)



# ============================================================
# FINAL SIDEBAR DROPDOWN READABILITY FIX
# ============================================================

st.markdown(
    """
    <style>
    /* White selector surface with dark text */
    [data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        background: #ffffff !important;
        background-color: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 9px !important;
        min-height: 48px !important;
    }

    /* Force dark text on every element inside the selected-value area */
    [data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] * {
        color: #172033 !important;
        -webkit-text-fill-color: #172033 !important;
        opacity: 1 !important;
    }

    /* Dropdown input */
    [data-testid="stSidebar"] [data-testid="stSelectbox"] input {
        color: #172033 !important;
        -webkit-text-fill-color: #172033 !important;
        background: transparent !important;
        opacity: 1 !important;
    }

    /* Dropdown arrow */
    [data-testid="stSidebar"] [data-testid="stSelectbox"] svg {
        color: #334155 !important;
        fill: #334155 !important;
    }

    /* Dropdown options menu */
    div[data-baseweb="popover"] ul,
    div[data-baseweb="popover"] li {
        background-color: #ffffff !important;
    }

    div[data-baseweb="popover"] li,
    div[data-baseweb="popover"] li * {
        color: #172033 !important;
        -webkit-text-fill-color: #172033 !important;
    }

    div[data-baseweb="popover"] li:hover {
        background-color: #e8eef7 !important;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# DATA LOADING
# ============================================================

@st.cache_data
def load_scores():
    if not SCORE_FILE.exists():
        raise FileNotFoundError(
            f"Common-reference score file not found: {SCORE_FILE}"
        )

    df = pd.read_csv(SCORE_FILE)

    required = {
        "recording",
        "mode",
        "time_s",
        "subsystem",
        "subsystem_score",
    }

    if not required.issubset(df.columns):
        raise ValueError(
            f"Score file is missing columns: {required - set(df.columns)}"
        )

    df["time_s"] = pd.to_numeric(df["time_s"], errors="coerce")
    df["subsystem_score"] = pd.to_numeric(
        df["subsystem_score"], errors="coerce"
    )

    df = df.dropna(
        subset=["recording", "time_s", "subsystem", "subsystem_score"]
    )

    return df


@st.cache_data
def load_raw_recording(recording):
    path = RAW_DIR / f"{recording}.csv"

    if not path.exists():
        raise FileNotFoundError(f"Raw recording not found: {path}")

    df = pd.read_csv(path)

    if "Time" not in df.columns:
        raise ValueError(f"Time column is missing in {recording}")

    df["Time"] = pd.to_numeric(df["Time"], errors="coerce")
    df = df.dropna(subset=["Time"])

    return df


try:
    scores = load_scores()
except Exception as exc:
    st.error(f"Unable to load subsystem scores: {exc}")
    st.stop()


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.markdown("## ⚡ REI Platform")
st.sidebar.caption("Renewable Energy Intelligence")

st.sidebar.divider()

st.sidebar.markdown("### Monitoring Configuration")

mode_choice = st.sidebar.selectbox(
    "Operating mode",
    options=["IPPT (Limited Power)", "MPPT (Maximum Power)"],
)

mode_code = "L" if mode_choice.startswith("IPPT") else "M"

available_recordings = sorted(
    r for r in scores["recording"].unique()
    if r.endswith(mode_code)
)

recording = st.sidebar.selectbox(
    "Select recording",
    options=available_recordings,
    index=0,
)

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "System Overview",
        "Signal Monitoring",
        "Fault Detection",
        "Fault Localization",
        "AI Model Performance",
    ],
)

st.sidebar.divider()

st.sidebar.markdown("### Dataset Information")
st.sidebar.metric("Available recordings", "16")
st.sidebar.metric("Subsystems monitored", "3")
st.sidebar.caption("Dataset: GPVS-Faults")
st.sidebar.caption("Data source: Experimental CSV recordings")

st.sidebar.divider()
st.sidebar.caption("Renewable Energy AI")


# ============================================================
# SELECTED DATA
# ============================================================

recording_scores = scores[
    scores["recording"] == recording
].copy()

try:
    raw = load_raw_recording(recording)
except Exception as exc:
    st.error(f"Unable to load raw recording: {exc}")
    st.stop()

fault_free = recording.startswith("F0")
fault_category = "Fault-free reference" if fault_free else (
    f"Fault-labelled recording ({recording[:2]})"
)

duration = float(raw["Time"].max())

score_summary = {}

for subsystem in SUBSYSTEMS:
    subset = recording_scores[
        recording_scores["subsystem"] == subsystem
    ].sort_values("time_s")

    threshold = THRESHOLDS[mode_code][subsystem]

    if len(subset):
        latest_score = float(subset["subsystem_score"].iloc[-1])
        maximum_score = float(subset["subsystem_score"].max())
        exceedance_pct = float(
            (subset["subsystem_score"] > threshold).mean() * 100
        )
    else:
        latest_score = np.nan
        maximum_score = np.nan
        exceedance_pct = np.nan

    score_summary[subsystem] = {
        "latest": latest_score,
        "maximum": maximum_score,
        "exceedance_pct": exceedance_pct,
        "threshold": threshold,
    }


# ============================================================
# HEADER
# ============================================================

st.markdown(
    f'<div class="main-title">⚡ {APP_TITLE}</div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="subtitle">'
    'AI-based monitoring, anomaly detection and subsystem analysis '
    'for renewable energy systems'
    '</div>',
    unsafe_allow_html=True,
)

st.divider()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Selected Recording", recording)
col2.metric("Operating Mode", "IPPT" if mode_code == "L" else "MPPT")
col3.metric("Recording Duration", f"{duration:.2f} s")
col4.metric("Signal Channels", len(SIGNAL_GROUPS["Grid Side"]) + 3)

st.caption(
    f"Recording type: {fault_category} | "
    "Historical experimental data replay"
)


# ============================================================
# REUSABLE SUBSYSTEM CHART
# ============================================================

def make_subsystem_chart(subsystem):
    subset = recording_scores[
        recording_scores["subsystem"] == subsystem
    ].sort_values("time_s")

    if subset.empty:
        st.warning(f"No score data available for {subsystem}.")
        return

    threshold = THRESHOLDS[mode_code][subsystem]

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=subset["time_s"],
            y=subset["subsystem_score"],
            mode="lines",
            name="Anomaly score",
            line=dict(width=2),
        )
    )

    fig.add_hline(
        y=threshold,
        line_dash="dash",
        line_color="#f59e0b",
        annotation_text="Preliminary threshold",
        annotation_position="top left",
    )

    fig.update_layout(
        title=SUBSYSTEM_LABELS[subsystem] + " Anomaly Score",
        xaxis_title="Time (seconds)",
        yaxis_title="Common-reference anomaly score",
        template="plotly_dark",
        height=340,
        margin=dict(l=25, r=25, t=55, b=35),
        hovermode="x unified",
        legend=dict(orientation="h"),
    )

    st.plotly_chart(fig, use_container_width=True, theme=None)


# ============================================================
# SYSTEM OVERVIEW
# ============================================================

if page == "System Overview":

    st.markdown("### System Overview")

    st.write(
        "Monitoring summary for the selected photovoltaic system recording."
    )

    if fault_free:
        st.success(
            "Selected recording is a fault-free reference recording."
        )
    else:
        st.warning(
            "Selected recording carries a fault scenario label. "
            "This does not mean that an AI classifier has confirmed "
            "the fault."
        )

    st.markdown("#### Subsystem Monitoring Indicators")

    metric_columns = st.columns(3)

    for column, subsystem in zip(metric_columns, SUBSYSTEMS):
        item = score_summary[subsystem]

        with column:
            st.markdown(f"**{SUBSYSTEM_LABELS[subsystem]}**")

            if np.isfinite(item["latest"]):
                st.metric(
                    "Latest anomaly score",
                    f"{item['latest']:.3f}",
                )

                st.metric(
                    "Threshold exceedance",
                    f"{item['exceedance_pct']:.1f}%",
                )

                if item["latest"] > item["threshold"]:
                    st.warning("Latest score above preliminary threshold")
                else:
                    st.success("Latest score below preliminary threshold")
            else:
                st.info("No valid score available.")

    st.markdown("### Subsystem Score Trends")

    for subsystem in SUBSYSTEMS:
        make_subsystem_chart(subsystem)

    st.info(
        "These indicators use preliminary reference thresholds. "
        "They are exploratory and are not validated protection alarms."
    )


# ============================================================
# SIGNAL MONITORING
# ============================================================

elif page == "Signal Monitoring":

    st.markdown("### Electrical Signal Monitoring")

    selected_group = st.selectbox(
        "Select subsystem",
        options=list(SIGNAL_GROUPS.keys()),
    )

    available_signals = [
        signal for signal in SIGNAL_GROUPS[selected_group]
        if signal in raw.columns
    ]

    selected_signals = st.multiselect(
        "Select signals to visualize",
        options=available_signals,
        default=available_signals[:2],
    )

    max_points = st.slider(
        "Maximum plotted samples",
        min_value=2000,
        max_value=20000,
        value=10000,
        step=1000,
    )

    if not selected_signals:
        st.info("Select at least one signal.")
    else:
        plot_df = raw[["Time"] + selected_signals].copy()

        step = max(1, int(np.ceil(len(plot_df) / max_points)))
        plot_df = plot_df.iloc[::step].copy()

        fig = go.Figure()

        for signal in selected_signals:
            fig.add_trace(
                go.Scatter(
                    x=plot_df["Time"],
                    y=plot_df[signal],
                    mode="lines",
                    name=signal,
                )
            )

        fig.update_layout(
            title=f"{selected_group} Electrical Measurements",
            xaxis_title="Time (seconds)",
            yaxis_title="Measured value",
            template="plotly_dark",
            height=550,
            hovermode="x unified",
            margin=dict(l=25, r=25, t=55, b=35),
        )

        st.plotly_chart(fig, use_container_width=True, theme=None)

        st.caption(
            f"Displaying {len(plot_df):,} of {len(raw):,} samples "
            "for visualization. Original CSV data remains unchanged."
        )

        st.markdown("#### Signal Statistics")

        stats = raw[selected_signals].agg(
            ["mean", "std", "min", "max"]
        ).T

        stats.index.name = "Signal"
        st.dataframe(stats, use_container_width=True)


# ============================================================
# FAULT DETECTION
# ============================================================

elif page == "Fault Detection":

    st.markdown("### Anomaly Detection Analysis")

    st.write(
        "Subsystem anomaly scores are calculated using the common "
        "fault-free reference for the selected operating mode."
    )

    st.markdown("#### Preliminary Threshold Results")

    rows = []

    for subsystem in SUBSYSTEMS:
        item = score_summary[subsystem]

        rows.append({
            "Subsystem": SUBSYSTEM_LABELS[subsystem],
            "Latest score": item["latest"],
            "Maximum score": item["maximum"],
            "Threshold": item["threshold"],
            "Exceedance (%)": item["exceedance_pct"],
            "Latest status": (
                "Above threshold"
                if np.isfinite(item["latest"])
                and item["latest"] > item["threshold"]
                else "Below threshold"
            ),
        })

    st.dataframe(
        pd.DataFrame(rows).round(4),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("#### Detection Score Timeline")

    for subsystem in SUBSYSTEMS:
        make_subsystem_chart(subsystem)

    st.warning(
        "Anomaly threshold exceedance is not equivalent to a confirmed "
        "physical fault. Fault onset times have not yet been verified."
    )


# ============================================================
# FAULT LOCALIZATION
# ============================================================

elif page == "Fault Localization":

    st.markdown("### Subsystem-Level Anomaly Evidence")

    st.write(
        "This section compares anomaly evidence across the PV side, "
        "DC link and grid side."
    )

    localization_rows = []

    for subsystem in SUBSYSTEMS:
        item = score_summary[subsystem]

        localization_rows.append({
            "Subsystem": SUBSYSTEM_LABELS[subsystem],
            "Latest score": item["latest"],
            "Maximum score": item["maximum"],
            "Threshold": item["threshold"],
            "Exceedance (%)": item["exceedance_pct"],
        })

    localization_df = pd.DataFrame(localization_rows)

    st.dataframe(
        localization_df.round(4),
        use_container_width=True,
        hide_index=True,
    )

    if localization_df["Maximum score"].notna().any():
        fig = px.bar(
            localization_df,
            x="Subsystem",
            y="Maximum score",
            title="Maximum Subsystem Anomaly Scores",
            template="plotly_dark",
        )

        st.plotly_chart(fig, use_container_width=True, theme=None)

    st.info(
        "This is preliminary subsystem-level evidence, not a trained "
        "fault-localization prediction. The subsystems contain different "
        "numbers of input signals, so score magnitudes should be interpreted "
        "with care."
    )


# ============================================================
# AI MODEL PERFORMANCE
# ============================================================

elif page == "AI Model Performance":

    st.markdown("### AI Model Performance")

    st.info(
        "AI classification models have not yet been trained and validated. "
        "This page is reserved for the model evaluation results."
    )

    st.markdown("#### Planned Evaluation Metrics")

    metric_columns = st.columns(4)

    metric_columns[0].metric("Accuracy", "Pending")
    metric_columns[1].metric("Precision", "Pending")
    metric_columns[2].metric("Recall", "Pending")
    metric_columns[3].metric("F1-score", "Pending")

    st.markdown("#### Planned Model Evaluation Components")

    st.markdown(
        """
        - Fault classification across F0–F7.
        - Confusion matrix.
        - Per-class precision, recall and F1-score.
        - Recording-level grouped validation.
        - Fault detection delay and false-alarm evaluation.
        - Subsystem localization assessment.
        """
    )

    st.caption(
        "Evaluation results will be populated after model training "
        "and independent validation."
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center; color:#94a3b8; font-size:0.8rem;">
        Renewable Energy Intelligence Platform |
        AI-Based Monitoring and Fault Analysis
    </div>
    """,
    unsafe_allow_html=True,
)
