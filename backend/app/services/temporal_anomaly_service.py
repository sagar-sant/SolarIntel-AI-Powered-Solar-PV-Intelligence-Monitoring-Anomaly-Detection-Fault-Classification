from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import HTTPException

from backend.app.core.config import UPLOAD_DIR
from backend.app.services.dataset_service import get_dataset


# ---------------------------------------------------------
# Selected methodology configuration
# ---------------------------------------------------------

BIN_WIDTH_SECONDS = 0.02
MIN_SAMPLES_PER_BIN = 190

BASELINE_START_SECONDS = 1.0
BASELINE_END_SECONDS = 3.0

CALIBRATION_START_SECONDS = 3.0
CALIBRATION_END_SECONDS = 5.0

MONITORING_START_SECONDS = 5.0

THRESHOLD_PERCENTILE = 99.0
SUBSYSTEM_PERCENTILE = 75.0
MIN_CONSECUTIVE_BINS = 3

SIGNALS = [
    "Ipv", "Vpv", "Vdc",
    "ia", "ib", "ic",
    "va", "vb", "vc",
    "Iabc", "If", "Vabc", "Vf",
]

SUBSYSTEMS = {
    "PV_side": ["Ipv", "Vpv"],
    "DC_link": ["Vdc"],
    "Grid_side": [
        "ia", "ib", "ic",
        "va", "vb", "vc",
        "Iabc", "If", "Vabc", "Vf",
    ],
}

STATISTICS = ["mean", "std", "rms"]


# ---------------------------------------------------------
# Load and validate recording
# ---------------------------------------------------------

def _load_recording(dataset_id: str):

    metadata = get_dataset(dataset_id)
    time_column = metadata["time_column"]

    missing = [
        signal
        for signal in SIGNALS
        if signal not in metadata.get("numeric_signal_columns", [])
    ]

    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"Dataset is missing required signals: {missing}",
        )

    path = UPLOAD_DIR / metadata["stored_filename"]

    try:
        df = pd.read_csv(path, usecols=[time_column, *SIGNALS])
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to read recording: {exc}",
        )

    for column in [time_column, *SIGNALS]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    values = df[[time_column, *SIGNALS]].to_numpy(dtype=float)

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

    if time_values[0] > BASELINE_START_SECONDS:
        raise HTTPException(
            status_code=422,
            detail="Recording does not cover the required baseline interval.",
        )

    if time_values[-1] < MONITORING_START_SECONDS:
        raise HTTPException(
            status_code=422,
            detail="Recording does not extend into the monitoring interval.",
        )

    return metadata, df, time_column


# ---------------------------------------------------------
# Extract 20 ms bin features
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
# Estimate baseline feature parameters
# ---------------------------------------------------------

def _estimate_baseline(features):

    baseline = features[
        (features["time_s"] >= BASELINE_START_SECONDS)
        & (features["time_s"] < BASELINE_END_SECONDS)
    ].copy()

    expected_bins = int(
        (BASELINE_END_SECONDS - BASELINE_START_SECONDS)
        / BIN_WIDTH_SECONDS
    )

    minimum_bins = int(np.ceil(expected_bins * 0.95))

    if len(baseline) < minimum_bins:
        raise HTTPException(
            status_code=422,
            detail=(
                "Recording has insufficient complete windows "
                "in the 1-3 second baseline interval."
            ),
        )

    parameters = {}

    for signal in SIGNALS:
        for statistic in STATISTICS:

            feature = f"{signal}_{statistic}"

            values = baseline[feature].to_numpy(dtype=float)

            center = float(np.median(values))

            mad = float(np.median(np.abs(values - center)))

            robust_scale = 1.4826 * mad

            standard_deviation = float(np.std(values, ddof=1))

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

    return parameters, baseline


# ---------------------------------------------------------
# Calculate normalized deviations and subsystem scores
# ---------------------------------------------------------

def _calculate_scores(features, parameters):

    result = features[
        ["bin_id", "time_s", "sample_count"]
    ].copy()

    for feature, parameter in parameters.items():

        result[f"{feature}_deviation"] = (
            features[feature] - parameter["center"]
        ).abs() / parameter["scale"]

    for subsystem, signals in SUBSYSTEMS.items():

        columns = [
            f"{signal}_{statistic}_deviation"
            for signal in signals
            for statistic in STATISTICS
        ]

        result[f"{subsystem}_score"] = np.percentile(
            result[columns].to_numpy(dtype=float),
            SUBSYSTEM_PERCENTILE,
            axis=1,
        )

    return result


# ---------------------------------------------------------
# Calibrate subsystem thresholds using 3-5 seconds
# ---------------------------------------------------------

def _calibrate_thresholds(scores):

    calibration = scores[
        (scores["time_s"] >= CALIBRATION_START_SECONDS)
        & (scores["time_s"] < CALIBRATION_END_SECONDS)
    ].copy()

    expected_bins = int(
        (CALIBRATION_END_SECONDS - CALIBRATION_START_SECONDS)
        / BIN_WIDTH_SECONDS
    )

    minimum_bins = int(np.ceil(expected_bins * 0.95))

    if len(calibration) < minimum_bins:
        raise HTTPException(
            status_code=422,
            detail=(
                "Recording has insufficient complete windows "
                "in the 3-5 second calibration interval."
            ),
        )

    thresholds = {}

    for subsystem in SUBSYSTEMS:

        score_column = f"{subsystem}_score"

        thresholds[subsystem] = float(
            np.percentile(
                calibration[score_column].to_numpy(dtype=float),
                THRESHOLD_PERCENTILE,
            )
        )

    return thresholds, calibration


# ---------------------------------------------------------
# Detect persistence-qualified events
# ---------------------------------------------------------

def _detect_events(result, subsystem, threshold):

    score_column = f"{subsystem}_score"

    monitoring = result[
        result["time_s"] >= MONITORING_START_SECONDS
    ].copy().reset_index(drop=True)

    flags = (
        monitoring[score_column].to_numpy(dtype=float) > threshold
    )

    bin_ids = monitoring["bin_id"].to_numpy(dtype=int)

    active = np.zeros(len(flags), dtype=bool)

    run_start = None

    for index in range(len(flags)):

        continues = (
            index > 0
            and bin_ids[index] == bin_ids[index - 1] + 1
        )

        if flags[index]:

            if run_start is None:
                run_start = index

            elif not continues:

                if index - run_start >= MIN_CONSECUTIVE_BINS:
                    active[run_start:index] = True

                run_start = index

        elif run_start is not None:

            if index - run_start >= MIN_CONSECUTIVE_BINS:
                active[run_start:index] = True

            run_start = None

    if run_start is not None:

        if len(flags) - run_start >= MIN_CONSECUTIVE_BINS:
            active[run_start:] = True

    # Extract contiguous persistence-qualified intervals.
    events = []
    event_start = None

    for index, flag in enumerate(active):

        continues = (
            index > 0
            and bin_ids[index] == bin_ids[index - 1] + 1
        )

        if flag:

            if event_start is None:
                event_start = index

            elif not continues:
                events.append((event_start, index - 1))
                event_start = index

        elif event_start is not None:

            events.append((event_start, index - 1))
            event_start = None

    if event_start is not None:
        events.append((event_start, len(active) - 1))

    feature_columns = [
        f"{signal}_{statistic}_deviation"
        for signal in SUBSYSTEMS[subsystem]
        for statistic in STATISTICS
    ]

    event_results = []

    for start_index, end_index in events:

        section = monitoring.iloc[start_index:end_index + 1]

        maxima = section[feature_columns].max()

        top_features = [
            {
                "feature": feature,
                "maximum_deviation": float(value),
            }
            for feature, value in maxima.nlargest(5).items()
        ]

        event_results.append({
            "start_time_s": float(
                int(section["bin_id"].iloc[0]) * BIN_WIDTH_SECONDS
            ),
            "end_time_s": float(
                (int(section["bin_id"].iloc[-1]) + 1)
                * BIN_WIDTH_SECONDS
            ),
            "number_of_bins": int(len(section)),
            "maximum_score": float(section[score_column].max()),
            "top_contributing_features": top_features,
        })

    monitoring["raw_threshold_exceedance"] = flags
    monitoring["persistence_qualified_anomaly"] = active

    return monitoring, active, event_results


# ---------------------------------------------------------
# Main temporal anomaly analysis
# ---------------------------------------------------------

def run_temporal_anomaly_analysis(dataset_id: str):

    metadata, df, time_column = _load_recording(dataset_id)

    features = _extract_features(df, time_column)

    parameters, baseline = _estimate_baseline(features)

    scores = _calculate_scores(features, parameters)

    thresholds, calibration = _calibrate_thresholds(scores)

    subsystem_results = {}

    monitoring_results = {}

    for subsystem in SUBSYSTEMS:

        monitoring, active, events = _detect_events(
            scores,
            subsystem,
            thresholds[subsystem],
        )

        monitoring_results[subsystem] = monitoring

        raw_exceedances = int(
            monitoring["raw_threshold_exceedance"].sum()
        )

        subsystem_results[subsystem] = {
            "threshold": thresholds[subsystem],
            "threshold_percentile": THRESHOLD_PERCENTILE,
            "aggregation_percentile": SUBSYSTEM_PERCENTILE,
            "raw_threshold_exceedance_windows": raw_exceedances,
            "persistence_qualified_anomaly_windows": int(active.sum()),
            "detected_events": len(events),
            "events": events,
            "threshold_status": (
                "Experimental; requires independent validation"
            ),
        }

    # Combine the three subsystem outputs on their common bin IDs.
    time_series = []

    for index, row in scores.iterrows():

        if row["time_s"] < MONITORING_START_SECONDS:
            continue

        record = {
            "time_s": float(row["time_s"]),
            "sample_count": int(row["sample_count"]),
        }

        for subsystem in SUBSYSTEMS:

            monitoring = monitoring_results[subsystem]

            match = monitoring[
                monitoring["bin_id"] == row["bin_id"]
            ]

            if match.empty:
                record[f"{subsystem.lower()}_score"] = float(
                    row[f"{subsystem}_score"]
                )
                record[f"{subsystem.lower()}_raw_exceedance"] = False
                record[f"{subsystem.lower()}_anomaly"] = False
            else:
                item = match.iloc[0]

                record[f"{subsystem.lower()}_score"] = float(
                    item[f"{subsystem}_score"]
                )

                record[f"{subsystem.lower()}_raw_exceedance"] = bool(
                    item["raw_threshold_exceedance"]
                )

                record[f"{subsystem.lower()}_anomaly"] = bool(
                    item["persistence_qualified_anomaly"]
                )

        time_series.append(record)

    return {
        "dataset_id": dataset_id,
        "filename": metadata["filename"],
        "method": {
            "name": "Within-recording multi-subsystem temporal change detection",
            "window_seconds": BIN_WIDTH_SECONDS,
            "minimum_samples_per_window": MIN_SAMPLES_PER_BIN,
            "signals": SIGNALS,
            "features": STATISTICS,
            "baseline_interval_seconds": [
                BASELINE_START_SECONDS,
                BASELINE_END_SECONDS,
            ],
            "calibration_interval_seconds": [
                CALIBRATION_START_SECONDS,
                CALIBRATION_END_SECONDS,
            ],
            "monitoring_start_seconds": MONITORING_START_SECONDS,
            "feature_normalization": "Median and robust MAD-based scale",
            "subsystem_aggregation": "75th percentile",
            "threshold_method": "99th percentile of within-recording calibration scores",
            "minimum_consecutive_bins": MIN_CONSECUTIVE_BINS,
            "detection_persistence_seconds": (
                MIN_CONSECUTIVE_BINS * BIN_WIDTH_SECONDS
            ),
            "score_smoothing": False,
            "event_gap_consolidation": False,
            "threshold_status": (
                "Experimental; requires independent validation"
            ),
        },
        "baseline_windows": int(len(baseline)),
        "calibration_windows": int(len(calibration)),
        "processed_windows": int(len(features)),
        "monitoring_windows": int(len(time_series)),
        "subsystems": subsystem_results,
        "time_series": time_series,
    }
