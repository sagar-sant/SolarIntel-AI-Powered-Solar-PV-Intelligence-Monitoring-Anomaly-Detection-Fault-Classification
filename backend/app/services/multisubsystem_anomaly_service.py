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

THRESHOLD_PERCENTILE = 99.0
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
        signal for signal in SIGNALS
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

    return metadata, df, time_column


# ---------------------------------------------------------
# Extract window features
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
# Reference calibration
# ---------------------------------------------------------

def _calibrate_reference(reference_features):

    baseline = reference_features[
        (reference_features["time_s"] >= REFERENCE_START_SECONDS)
        & (reference_features["time_s"] < REFERENCE_END_SECONDS)
    ].copy()

    expected_bins = int(
        (REFERENCE_END_SECONDS - REFERENCE_START_SECONDS)
        / BIN_WIDTH_SECONDS
    )

    minimum_bins = int(np.ceil(expected_bins * 0.95))

    if len(baseline) < minimum_bins:
        raise HTTPException(
            status_code=422,
            detail=(
                "Reference recording has insufficient complete "
                "windows in the 1-5 second calibration interval."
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
# Calculate normalized feature deviations and scores
# ---------------------------------------------------------

def _calculate_scores(features, parameters):

    result = features[
        ["bin_id", "time_s", "sample_count"]
    ].copy()

    for feature, parameter in parameters.items():

        result[f"{feature}_deviation"] = (
            (
                features[feature] - parameter["center"]
            ).abs() / parameter["scale"]
        )

    for subsystem, signals in SUBSYSTEMS.items():

        columns = [
            f"{signal}_{statistic}_deviation"
            for signal in signals
            for statistic in STATISTICS
        ]

        result[f"{subsystem}_score"] = np.percentile(
            result[columns].to_numpy(dtype=float),
            75,
            axis=1,
        )

    return result


# ---------------------------------------------------------
# Persistence and event extraction
# ---------------------------------------------------------

def _detect_events(result, subsystem, threshold):

    score_column = f"{subsystem}_score"

    flags = (
        result[score_column].to_numpy(dtype=float) > threshold
    )

    bin_ids = result["bin_id"].to_numpy(dtype=int)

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

        section = result.iloc[start_index:end_index + 1]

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
                (int(section["bin_id"].iloc[0]))
                * BIN_WIDTH_SECONDS
            ),
            "end_time_s": float(
                (int(section["bin_id"].iloc[-1]) + 1)
                * BIN_WIDTH_SECONDS
            ),
            "number_of_bins": int(len(section)),
            "maximum_score": float(section[score_column].max()),
            "top_contributing_features": top_features,
        })

    return active, event_results


# ---------------------------------------------------------
# Main multi-subsystem analysis
# ---------------------------------------------------------

def run_multisubsystem_analysis(
    dataset_id: str,
    reference_dataset_id: str,
):

    target_metadata, target_df, target_time_column = (
        _load_recording(dataset_id)
    )

    reference_metadata, reference_df, reference_time_column = (
        _load_recording(reference_dataset_id)
    )

    target_stem = Path(target_metadata["filename"]).stem.upper()
    reference_stem = Path(reference_metadata["filename"]).stem.upper()

    target_mode = target_stem[-1:]
    reference_mode = reference_stem[-1:]

    if target_mode not in ["L", "M"]:
        raise HTTPException(
            status_code=422,
            detail="Target filename must identify L or M operating mode.",
        )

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

    parameters, calibration_baseline = _calibrate_reference(
        reference_features
    )

    reference_scores = _calculate_scores(
        calibration_baseline,
        parameters,
    )

    target_scores = _calculate_scores(
        target_features,
        parameters,
    )

    subsystem_results = {}

    for subsystem in SUBSYSTEMS:

        score_column = f"{subsystem}_score"

        threshold = float(
            np.percentile(
                reference_scores[score_column].to_numpy(dtype=float),
                THRESHOLD_PERCENTILE,
            )
        )

        active, events = _detect_events(
            target_scores,
            subsystem,
            threshold,
        )

        target_scores[f"{subsystem}_anomaly"] = active

        subsystem_results[subsystem] = {
            "threshold": threshold,
            "threshold_percentile": THRESHOLD_PERCENTILE,
            "threshold_status": (
                "Experimental; requires independent validation"
            ),
            "anomaly_windows": int(active.sum()),
            "detected_events": len(events),
            "events": events,
        }

    time_series = []

    for _, row in target_scores.iterrows():

        record = {
            "time_s": float(row["time_s"]),
        }

        for subsystem in SUBSYSTEMS:

            record[f"{subsystem.lower()}_score"] = float(
                row[f"{subsystem}_score"]
            )

            record[f"{subsystem.lower()}_anomaly"] = bool(
                row[f"{subsystem}_anomaly"]
            )

        time_series.append(record)

    return {
        "dataset_id": dataset_id,
        "filename": target_metadata["filename"],
        "reference_dataset_id": reference_dataset_id,
        "reference_filename": reference_metadata["filename"],
        "operating_mode": "IPPT" if target_mode == "L" else "MPPT",
        "method": {
            "window_seconds": BIN_WIDTH_SECONDS,
            "minimum_samples_per_window": MIN_SAMPLES_PER_BIN,
            "features": STATISTICS,
            "reference_interval_seconds": [
                REFERENCE_START_SECONDS,
                REFERENCE_END_SECONDS,
            ],
            "subsystem_aggregation": "75th percentile",
            "threshold_method": (
                "99th percentile of reference calibration scores"
            ),
            "minimum_consecutive_bins": MIN_CONSECUTIVE_BINS,
            "detection_persistence_seconds": (
                MIN_CONSECUTIVE_BINS * BIN_WIDTH_SECONDS
            ),
            "threshold_status": (
                "Experimental; requires independent validation"
            ),
        },
        "reference_calibration_bins": int(len(calibration_baseline)),
        "processed_windows": int(len(target_scores)),
        "subsystems": subsystem_results,
        "time_series": time_series,
    }
