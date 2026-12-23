import numpy as np
import pandas as pd
from fastapi import HTTPException

from backend.app.core.config import UPLOAD_DIR
from backend.app.services.dataset_service import get_dataset


def get_dataset_signals(
    dataset_id: str,
    requested_columns: list[str] | None = None,
    max_points: int = 10000,
    start_time: float | None = None,
    end_time: float | None = None,
):
    metadata = get_dataset(dataset_id)

    time_column = metadata["time_column"]
    available_columns = metadata.get("numeric_signal_columns", [])

    if requested_columns:
        invalid = [
            column for column in requested_columns
            if column not in available_columns
        ]
        if invalid:
            raise HTTPException(
                422,
                f"Unknown or non-numeric signal columns: {invalid}"
            )
        signal_columns = list(dict.fromkeys(requested_columns))
    else:
        signal_columns = available_columns

    if not signal_columns:
        raise HTTPException(
            422,
            "No numeric signal columns are available."
        )

    csv_path = UPLOAD_DIR / metadata["stored_filename"]

    try:
        df = pd.read_csv(
            csv_path,
            usecols=[time_column, *signal_columns]
        )
    except Exception as exc:
        raise HTTPException(
            500,
            f"Unable to read the stored CSV: {exc}"
        )

    time_values = pd.to_numeric(
        df[time_column], errors="coerce"
    ).to_numpy(dtype=float)

    if not np.isfinite(time_values).all():
        raise HTTPException(
            422,
            "The stored time column contains invalid values."
        )

    if len(time_values) < 2:
        raise HTTPException(
            422,
            "At least two time samples are required."
        )

    recording_start = float(time_values[0])
    recording_end = float(time_values[-1])

    window_start = recording_start if start_time is None else start_time
    window_end = recording_end if end_time is None else end_time

    if not np.isfinite(window_start) or not np.isfinite(window_end):
        raise HTTPException(422, "Time-window values must be finite.")

    if window_start >= window_end:
        raise HTTPException(
            422,
            "The end time must be greater than the start time."
        )

    if window_end < recording_start or window_start > recording_end:
        raise HTTPException(
            422,
            "The selected time window does not overlap the recording."
        )

    mask = (time_values >= window_start) & (time_values <= window_end)
    df = df.loc[mask].reset_index(drop=True)
    time_values = time_values[mask]

    if len(time_values) < 2:
        raise HTTPException(
            422,
            "The selected time window must contain at least two samples."
        )

    differences = np.diff(time_values)
    positive_differences = differences[differences > 0]

    if len(positive_differences) == 0:
        raise HTTPException(
            422,
            "No positive sampling intervals were found."
        )

    median_interval = float(np.median(positive_differences))
    sampling_frequency = 1.0 / median_interval

    irregular_threshold = max(
        median_interval * 0.01,
        np.finfo(float).eps
    )

    irregular_count = int(
        np.sum(
            np.abs(positive_differences - median_interval)
            > irregular_threshold
        )
    )

    if len(time_values) > max_points:
        indices = np.linspace(
            0,
            len(time_values) - 1,
            num=max_points,
            dtype=int
        )
    else:
        indices = np.arange(len(time_values))

    plotted_time = time_values[indices]

    signals = {}
    statistics = {}

    for column in signal_columns:
        values = pd.to_numeric(
            df[column], errors="coerce"
        ).to_numpy(dtype=float)

        finite_values = values[np.isfinite(values)]

        if len(finite_values) == 0:
            statistics[column] = {
                "valid_samples": 0,
                "missing_or_invalid_samples": int(len(values)),
                "minimum": None,
                "maximum": None,
                "mean": None,
                "standard_deviation": None,
                "rms": None,
            }
        else:
            statistics[column] = {
                "valid_samples": int(len(finite_values)),
                "missing_or_invalid_samples": int(
                    len(values) - len(finite_values)
                ),
                "minimum": float(np.min(finite_values)),
                "maximum": float(np.max(finite_values)),
                "mean": float(np.mean(finite_values)),
                "standard_deviation": float(
                    np.std(finite_values, ddof=0)
                ),
                "rms": float(
                    np.sqrt(np.mean(np.square(finite_values)))
                ),
            }

        plotted_values = values[indices]
        signals[column] = [
            float(value) if np.isfinite(value) else None
            for value in plotted_values
        ]

    return {
        "dataset_id": dataset_id,
        "filename": metadata["filename"],
        "time_column": time_column,
        "total_rows": int(metadata.get("rows", len(time_values))),
        "window_rows": int(len(time_values)),
        "returned_points": int(len(indices)),
        "downsampled": bool(len(indices) < len(time_values)),
        "recording_start_time": recording_start,
        "recording_end_time": recording_end,
        "start_time": float(time_values[0]),
        "end_time": float(time_values[-1]),
        "duration_seconds": float(time_values[-1] - time_values[0]),
        "sampling": {
            "median_interval_seconds": median_interval,
            "estimated_frequency_hz": sampling_frequency,
            "positive_interval_count": int(len(positive_differences)),
            "duplicate_timestamp_count": int(np.sum(differences == 0)),
            "irregular_interval_count": irregular_count,
            "irregular_interval_percentage": float(
                100 * irregular_count / len(positive_differences)
            ),
            "frequency_note": (
                "Estimated from the reciprocal of the median positive "
                "timestamp difference. Verify timestamp units and "
                "sampling consistency before interpreting it."
            ),
        },
        "time": [float(value) for value in plotted_time],
        "signals": signals,
        "statistics": statistics,
    }
