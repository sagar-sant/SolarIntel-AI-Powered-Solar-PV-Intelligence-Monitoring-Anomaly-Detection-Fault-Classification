from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import HTTPException

from backend.app.core.config import UPLOAD_DIR
from backend.app.services.dataset_service import get_dataset


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

BIN_WIDTH_SECONDS = 0.02
MIN_SAMPLES_PER_BIN = 190

REFERENCE_START_SECONDS = 1.0
REFERENCE_END_SECONDS = 5.0

SIGNALS = [
    "Ipv", "Vpv", "Vdc",
    "ia", "ib", "ic",
    "va", "vb", "vc",
    "Iabc", "If", "Vabc", "Vf",
]

PV_SIGNALS = ["Ipv", "Vpv"]
DC_SIGNALS = ["Vdc"]

GRID_SIGNALS = [
    "ia", "ib", "ic",
    "va", "vb", "vc",
    "Iabc", "If", "Vabc", "Vf",
]

GRID_THRESHOLDS = {
    "L": {
        "median": 0.833651,
        "maximum": 8.657391,
        "percentile_75": 2.165179,
    },
    "M": {
        "median": 0.878717,
        "maximum": 7.313373,
        "percentile_75": 1.271723,
    },
}


# ---------------------------------------------------------
# Load and validate a stored recording
# ---------------------------------------------------------

def _load_recording(dataset_id: str):

    metadata = get_dataset(dataset_id)

    time_column = metadata["time_column"]

    available = metadata.get(
        "numeric_signal_columns", []
    )

    missing = [
        signal for signal in SIGNALS
        if signal not in available
    ]

    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"Dataset is missing required signals: {missing}",
        )

    path = UPLOAD_DIR / metadata["stored_filename"]

    try:
        df = pd.read_csv(
            path,
            usecols=[time_column, *SIGNALS],
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to read recording: {exc}",
        )

    for column in [time_column, *SIGNALS]:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    values = df[[time_column, *SIGNALS]].to_numpy(
        dtype=float
    )

    if not np.isfinite(values).all():
        raise HTTPException(
            status_code=422,
            detail="Recording contains missing or non-finite measurements.",
        )

    time_values = df[time_column].to_numpy(dtype=float)

    if len(time_values) < 2:
        raise HTTPException(
            status_code=422,
            detail="Recording must contain at least two samples.",
        )

    if np.any(np.diff(time_values) <= 0):
        raise HTTPException(
            status_code=422,
            detail="Timestamps must be strictly increasing.",
        )

    return metadata, df, time_column


# ---------------------------------------------------------
# Extract 20 ms mean and RMS features
# ---------------------------------------------------------

def _extract_features(df: pd.DataFrame, time_column: str):

    work = df[[time_column, *SIGNALS]].copy()

    work["bin_id"] = np.floor(
        work[time_column] / BIN_WIDTH_SECONDS
    ).astype(int)

    grouped = work.groupby("bin_id", sort=True)

    counts = grouped.size()

    features = pd.DataFrame(index=counts.index)
    features.index.name = "bin_id"

    features["sample_count"] = counts

    for signal in SIGNALS:

        features[f"{signal}_mean"] = grouped[signal].mean()

        features[f"{signal}_std"] = grouped[signal].std(ddof=0)

        features[f"{signal}_rms"] = grouped[signal].apply(
            lambda values: np.sqrt(
                np.mean(np.square(values.to_numpy(dtype=float)))
            )
        )

    features = features.reset_index()

    features = features[
        features["sample_count"] >= MIN_SAMPLES_PER_BIN
    ].copy()

    features["time_s"] = (
        features["bin_id"] + 0.5
    ) * BIN_WIDTH_SECONDS

    if features.empty:
        raise HTTPException(
            status_code=422,
            detail="No sufficiently complete 20 ms windows were found.",
        )

    return features


# ---------------------------------------------------------
# Calibrate robust reference parameters
# ---------------------------------------------------------

def _calibrate_reference(reference_features):

    baseline = reference_features[
        (
            reference_features["time_s"]
            >= REFERENCE_START_SECONDS
        )
        &
        (
            reference_features["time_s"]
            < REFERENCE_END_SECONDS
        )
    ]

    expected_bins = int(
        (
            REFERENCE_END_SECONDS
            - REFERENCE_START_SECONDS
        ) / BIN_WIDTH_SECONDS
    )

    minimum_bins = int(np.ceil(expected_bins * 0.95))

    if len(baseline) < minimum_bins:
        raise HTTPException(
            status_code=422,
            detail=(
                "Reference recording has insufficient complete "
                "windows in the 1–5 second calibration interval."
            ),
        )

    parameters = {}

    for signal in SIGNALS:

        for statistic in ["mean", "std", "rms"]:

            feature = f"{signal}_{statistic}"

            values = baseline[feature].to_numpy(dtype=float)

            center = float(np.median(values))

            mad = float(
                np.median(np.abs(values - center))
            )

            robust_scale = 1.4826 * mad

            standard_deviation = float(
                np.std(values, ddof=1)
            )

            scale = max(
                robust_scale,
                0.1 * standard_deviation,
                0.01 * abs(center),
                1e-9,
            )

            parameters[feature] = {
                "center": center,
                "scale": scale,
            }

    return parameters, len(baseline)


# ---------------------------------------------------------
# Calculate subsystem anomaly scores
# ---------------------------------------------------------

def _aggregate(values, method):

    if method == "median":
        return float(np.median(values))

    if method == "maximum":
        return float(np.max(values))

    if method == "percentile_75":
        return float(np.percentile(values, 75))

    raise HTTPException(
        status_code=422,
        detail="Aggregation must be median, maximum or percentile_75.",
    )


def run_anomaly_analysis(
    dataset_id: str,
    reference_dataset_id: str,
    grid_aggregation: str = "percentile_75",
    min_consecutive_bins: int = 3,
):

    if min_consecutive_bins < 1 or min_consecutive_bins > 50:
        raise HTTPException(
            status_code=422,
            detail="min_consecutive_bins must be between 1 and 50.",
        )

    if grid_aggregation not in ["median", "maximum", "percentile_75"]:
        raise HTTPException(
            status_code=422,
            detail="Aggregation must be median, maximum or percentile_75.",
        )

    target_metadata, target_df, target_time_column = (
        _load_recording(dataset_id)
    )

    reference_metadata, reference_df, reference_time_column = (
        _load_recording(reference_dataset_id)
    )

    target_mode = Path(
        target_metadata["filename"]
    ).stem[-1:].upper()

    reference_mode = Path(
        reference_metadata["filename"]
    ).stem[-1:].upper()

    if target_mode not in ["L", "M"]:
        raise HTTPException(
            status_code=422,
            detail="Target filename must identify an L or M operating mode.",
        )

    reference_stem = Path(
        reference_metadata["filename"]
    ).stem.upper()

    if not reference_stem.startswith("F0"):
        raise HTTPException(
            status_code=422,
            detail="Reference dataset must be an F0 fault-free recording.",
        )

    if reference_mode != target_mode:
        raise HTTPException(
            status_code=422,
            detail="Target and reference must use the same operating mode.",
        )

    target_features = _extract_features(
        target_df, target_time_column
    )

    reference_features = _extract_features(
        reference_df, reference_time_column
    )

    parameters, reference_bin_count = _calibrate_reference(
        reference_features
    )

    # Calculate absolute robust deviations.
    result = target_features[
        ["bin_id", "time_s", "sample_count"]
    ].copy()

    for feature, parameter in parameters.items():

        result[f"{feature}_deviation"] = (
            (
                target_features[feature]
                - parameter["center"]
            ).abs()
            / parameter["scale"]
        )

    # Calculate PV-side and DC-link scores using median aggregation.
    for subsystem, signals in [
        ("PV_side", PV_SIGNALS),
        ("DC_link", DC_SIGNALS),
    ]:

        columns = [
            f"{signal}_{stat}_deviation"
            for signal in signals
            for stat in ["mean", "rms"]
        ]

        result[f"{subsystem}_score"] = np.median(
            result[columns].to_numpy(dtype=float),
            axis=1,
        )

    # Grid-side score with selectable aggregation.
    grid_columns = [
        f"{signal}_{stat}_deviation"
        for signal in GRID_SIGNALS
        for stat in ["mean", "rms"]
    ]

    grid_values = result[grid_columns].to_numpy(dtype=float)

    result["Grid_side_score"] = [
        _aggregate(row, grid_aggregation)
        for row in grid_values
    ]

    # Preliminary threshold comparison.
    threshold = GRID_THRESHOLDS[target_mode][grid_aggregation]

    result["Grid_side_threshold"] = threshold

    result["Grid_side_exceeds_threshold"] = (
        result["Grid_side_score"] > threshold
    )

    # Require consecutive above-threshold bins.
    flags = result[
        "Grid_side_exceeds_threshold"
    ].to_numpy(dtype=bool)

    active = np.zeros(len(flags), dtype=bool)

    run_start = None

    for index, flag in enumerate(flags):

        if flag and run_start is None:
            run_start = index

        if not flag and run_start is not None:

            if index - run_start >= min_consecutive_bins:
                active[run_start:index] = True

            run_start = None

    if run_start is not None:

        if len(flags) - run_start >= min_consecutive_bins:
            active[run_start:] = True

    result["Grid_side_anomaly"] = active

    # Identify the strongest individual Grid-side contributors.
    feature_deviation_columns = [
        f"{signal}_{stat}_deviation"
        for signal in GRID_SIGNALS
        for stat in ["mean", "rms"]
    ]

    events = []

    event_flags = result["Grid_side_anomaly"].to_numpy(dtype=bool)

    event_start = None

    for index, flag in enumerate(event_flags):

        if flag and event_start is None:
            event_start = index

        if not flag and event_start is not None:

            events.append((event_start, index - 1))
            event_start = None

    if event_start is not None:
        events.append((event_start, len(event_flags) - 1))

    event_results = []

    for start_index, end_index in events:

        section = result.iloc[start_index:end_index + 1]

        feature_maxima = section[
            feature_deviation_columns
        ].max()

        top_features = [
            {
                "feature": feature,
                "maximum_deviation": float(value),
            }
            for feature, value in feature_maxima.nlargest(5).items()
        ]

        event_results.append({
            "start_time_s": float(
                section["time_s"].iloc[0]
                - BIN_WIDTH_SECONDS / 2
            ),
            "end_time_s": float(
                section["time_s"].iloc[-1]
                + BIN_WIDTH_SECONDS / 2
            ),
            "number_of_bins": len(section),
            "maximum_grid_score": float(
                section["Grid_side_score"].max()
            ),
            "top_contributing_features": top_features,
        })

    records = []

    for _, row in result.iterrows():

        records.append({
            "time_s": float(row["time_s"]),
            "pv_side_score": float(row["PV_side_score"]),
            "dc_link_score": float(row["DC_link_score"]),
            "grid_side_score": float(row["Grid_side_score"]),
            "grid_side_anomaly": bool(row["Grid_side_anomaly"]),
        })

    return {
        "dataset_id": dataset_id,
        "filename": target_metadata["filename"],
        "reference_dataset_id": reference_dataset_id,
        "reference_filename": reference_metadata["filename"],
        "operating_mode": "IPPT" if target_mode == "L" else "MPPT",
        "method": {
            "window_seconds": BIN_WIDTH_SECONDS,
            "minimum_samples_per_window": MIN_SAMPLES_PER_BIN,
            "reference_interval_seconds": [
                REFERENCE_START_SECONDS,
                REFERENCE_END_SECONDS,
            ],
            "grid_aggregation": grid_aggregation,
            "grid_threshold": threshold,
            "minimum_consecutive_bins": min_consecutive_bins,
            "detection_persistence_seconds": (
                min_consecutive_bins * BIN_WIDTH_SECONDS
            ),
            "threshold_status": "Preliminary; requires independent validation",
        },
        "reference_calibration_bins": reference_bin_count,
        "processed_windows": len(result),
        "detected_grid_anomaly_windows": int(active.sum()),
        "detected_events": len(event_results),
        "events": event_results,
        "time_series": records,
    }
