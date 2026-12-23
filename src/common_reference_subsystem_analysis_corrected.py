from pathlib import Path
import numpy as np
import pandas as pd

# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------
RAW_DIR = Path("dataset/raw")
OUT_DIR = Path("results/metrics/common_reference_analysis_corrected")
BIN_WIDTH = 0.02
ROLLING_BINS = 10
MIN_SAMPLES_PER_BIN = 190
REFERENCE_START = 1.0
REFERENCE_END = 5.0

SIGNALS = [
    "Ipv", "Vpv", "Vdc",
    "ia", "ib", "ic",
    "va", "vb", "vc",
    "Iabc", "If", "Vabc", "Vf"
]

GROUPS = {
    "PV_side": ["Ipv", "Vpv"],
    "DC_link": ["Vdc"],
    "Grid_side": [
        "ia", "ib", "ic",
        "va", "vb", "vc",
        "Iabc", "If", "Vabc", "Vf"
    ]
}

RECORDINGS = [
    f"F{i}{mode}"
    for i in range(8)
    for mode in ["L", "M"]
]

OUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------
# Create 20 ms mean and RMS features
# ---------------------------------------------------------
excluded_bins_by_recording = {}

def create_features(recording):
    path = RAW_DIR / f"{recording}.csv"

    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

    df = pd.read_csv(path)

    required = ["Time"] + SIGNALS
    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"{recording}: missing columns {missing}")

    df = df[required].copy()

    for col in required:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["Time"])

    if df[SIGNALS].isna().any().any():
        raise ValueError(f"{recording}: missing signal values detected")

    if not np.isfinite(df[required].to_numpy()).all():
        raise ValueError(f"{recording}: non-finite values detected")

    df["bin_id"] = np.floor(df["Time"] / BIN_WIDTH).astype(int)

    grouped = df.groupby("bin_id", sort=True)

    sample_counts = grouped.size()

    features = pd.DataFrame(index=sample_counts.index)
    features.index.name = "bin_id"
    features["sample_count"] = sample_counts

    for signal in SIGNALS:
        features[f"{signal}_mean"] = grouped[signal].mean()
        features[f"{signal}_rms"] = grouped[signal].apply(
            lambda x: np.sqrt(np.mean(np.square(x.to_numpy())))
        )

    features = features.reset_index()

    # Identify substantially incomplete bins.
    excluded = features[
        features["sample_count"] < MIN_SAMPLES_PER_BIN
    ].copy()

    excluded_time_ranges = (
        df.groupby("bin_id")["Time"]
        .agg(observed_start_s="min", observed_end_s="max")
    )

    excluded = excluded.join(
        excluded_time_ranges,
        on="bin_id"
    )

    excluded_bins_by_recording[recording] = [
        {
            "recording": recording,
            "bin_id": int(row["bin_id"]),
            "bin_start_s": row["bin_id"] * BIN_WIDTH,
            "bin_end_s": (row["bin_id"] + 1) * BIN_WIDTH,
            "observed_start_s": row["observed_start_s"],
            "observed_end_s": row["observed_end_s"],
            "sample_count": int(row["sample_count"]),
            "minimum_required_samples": MIN_SAMPLES_PER_BIN
        }
        for _, row in excluded.iterrows()
    ]

    # Keep only sufficiently complete bins.
    features = features[
        features["sample_count"] >= MIN_SAMPLES_PER_BIN
    ].copy()

    features["time_s"] = (
        features["bin_id"] + 0.5
    ) * BIN_WIDTH

    return features

# ---------------------------------------------------------
# Build mode-specific fault-free reference parameters
# ---------------------------------------------------------
reference_parameters = {}
reference_rows = []

for mode in ["L", "M"]:
    reference_recording = f"F0{mode}"
    reference_features = create_features(reference_recording)

    baseline = reference_features[
        (reference_features["time_s"] >= REFERENCE_START) &
        (reference_features["time_s"] < REFERENCE_END)
    ]

    expected_bins = int(
        (REFERENCE_END - REFERENCE_START) / BIN_WIDTH
    )

    if len(baseline) < expected_bins * 0.95:
        raise ValueError(
            f"{reference_recording}: insufficient reference bins "
            f"({len(baseline)}; expected approximately {expected_bins})"
        )

    reference_parameters[mode] = {}

    feature_columns = [
        c for c in reference_features.columns
        if c.endswith("_mean") or c.endswith("_rms")
    ]

    for feature in feature_columns:
        values = baseline[feature].dropna()

        center = values.median()
        mad = (values - center).abs().median()
        robust_scale = 1.4826 * mad
        std_scale = values.std(ddof=1)
        magnitude_scale = abs(center)

        scale = max(
            robust_scale,
            0.1 * std_scale if np.isfinite(std_scale) else 0.0,
            0.01 * magnitude_scale,
            1e-9
        )

        reference_parameters[mode][feature] = {
            "center": center,
            "scale": scale
        }

        reference_rows.append({
            "mode": "IPPT" if mode == "L" else "MPPT",
            "reference_recording": reference_recording,
            "reference_interval_start_s": REFERENCE_START,
            "reference_interval_end_s": REFERENCE_END,
            "feature": feature,
            "reference_median": center,
            "robust_scale": robust_scale,
            "standard_deviation": std_scale,
            "scale_used": scale
        })

reference_table = pd.DataFrame(reference_rows)
reference_table.to_csv(
    OUT_DIR / "common_reference_parameters.csv",
    index=False
)

# ---------------------------------------------------------
# Score all recordings using the common reference
# ---------------------------------------------------------
all_long = []
status_rows = []

for recording in RECORDINGS:
    mode = recording[-1]

    try:
        features = create_features(recording)
        feature_columns = [
            c for c in features.columns
            if c.endswith("_mean") or c.endswith("_rms")
        ]

        result = features[["bin_id", "time_s"]].copy()

        # Apply the appropriate fault-free reference parameters
        for feature in feature_columns:
            params = reference_parameters[mode][feature]

            result[f"{feature}_deviation"] = (
                (features[feature] - params["center"]).abs()
                / params["scale"]
            )

        # Calculate subsystem scores from feature deviations
        for subsystem, signals in GROUPS.items():
            deviation_columns = []

            for signal in signals:
                deviation_columns.extend([
                    f"{signal}_mean_deviation",
                    f"{signal}_rms_deviation"
                ])

            raw_score = result[deviation_columns].median(axis=1)

            result[f"{subsystem}_raw_score"] = raw_score

            result[f"{subsystem}_score"] = (
                raw_score.rolling(
                    window=ROLLING_BINS,
                    min_periods=ROLLING_BINS
                ).median()
            )

            valid = result[
                ["time_s", f"{subsystem}_score"]
            ].dropna()

            for _, row in valid.iterrows():
                all_long.append({
                    "recording": recording,
                    "mode": "IPPT" if mode == "L" else "MPPT",
                    "time_s": row["time_s"],
                    "subsystem": subsystem,
                    "subsystem_score": row[f"{subsystem}_score"]
                })

        result.to_csv(
            OUT_DIR / f"{recording}_common_reference_scores.csv",
            index=False
        )

        status_rows.append({
            "recording": recording,
            "status": "SUCCESS",
            "mode": "IPPT" if mode == "L" else "MPPT",
            "number_of_bins": len(result),
            "first_time_s": result["time_s"].min(),
            "last_time_s": result["time_s"].max(),
            "valid_score_rows": int(
                result[
                    ["PV_side_score", "DC_link_score", "Grid_side_score"]
                ].notna().all(axis=1).sum()
            )
        })

        print(
            f"SUCCESS: {recording} | "
            f"{len(result)} bins | "
            f"{result['time_s'].min():.3f}–"
            f"{result['time_s'].max():.3f} s"
        )

    except Exception as exc:
        status_rows.append({
            "recording": recording,
            "status": "FAILED",
            "error": str(exc)
        })
        print(f"FAILED: {recording} | {exc}")

# ---------------------------------------------------------
# Save combined outputs and processing status
# ---------------------------------------------------------
long_df = pd.DataFrame(all_long)

if not long_df.empty:
    long_df.to_csv(
        OUT_DIR / "all_subsystem_time_series_common_reference.csv",
        index=False
    )

status_df = pd.DataFrame(status_rows)
status_df.to_csv(
    OUT_DIR / "recording_processing_status.csv",
    index=False
)

excluded_rows = [
    row
    for recording_rows in excluded_bins_by_recording.values()
    for row in recording_rows
]

excluded_df = pd.DataFrame(
    excluded_rows,
    columns=[
        "recording",
        "bin_id",
        "bin_start_s",
        "bin_end_s",
        "observed_start_s",
        "observed_end_s",
        "sample_count",
        "minimum_required_samples"
    ]
)

excluded_df.to_csv(
    OUT_DIR / "excluded_incomplete_bins.csv",
    index=False
)

print("\n" + "=" * 65)
print("COMMON-REFERENCE ANALYSIS COMPLETE")
print("=" * 65)
print(f"Successful recordings: {(status_df['status'] == 'SUCCESS').sum()}")
print(f"Failed recordings: {(status_df['status'] == 'FAILED').sum()}")
print(f"Combined score rows: {len(long_df)}")
print(f"Output folder: {OUT_DIR.resolve()}")

print("\nProcessing status:")
print(status_df.to_string(index=False))
