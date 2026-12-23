
from pathlib import Path

import numpy as np
import pandas as pd

from fastapi import HTTPException

from backend.app.core.config import UPLOAD_DIR


def validate_signal_data(
    dataset_id: str,
    selected_columns: list[str] | None = None,
):
    """
    Load and validate numerical signal measurements
    from an uploaded historical CSV recording.

    Original uploaded files are never modified.
    """

    from backend.app.services.dataset_service import get_dataset

    metadata = get_dataset(dataset_id)

    time_column = metadata["time_column"]
    available_columns = metadata.get(
        "numeric_signal_columns", []
    )

    if selected_columns:
        invalid_columns = [
            column
            for column in selected_columns
            if column not in available_columns
        ]

        if invalid_columns:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid signal columns: {invalid_columns}",
            )

        columns = list(dict.fromkeys(selected_columns))
    else:
        columns = available_columns

    if not columns:
        raise HTTPException(
            status_code=422,
            detail="No numerical signal columns are available.",
        )

    csv_path = UPLOAD_DIR / metadata["stored_filename"]

    if not csv_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Original dataset file not found.",
        )

    try:
        dataframe = pd.read_csv(
            csv_path,
            usecols=[time_column, *columns],
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to read dataset: {exc}",
        )

    time_values = pd.to_numeric(
        dataframe[time_column],
        errors="coerce",
    ).to_numpy(dtype=float)

    if len(time_values) < 2:
        raise HTTPException(
            status_code=422,
            detail="At least two time samples are required.",
        )

    if not np.isfinite(time_values).all():
        raise HTTPException(
            status_code=422,
            detail="Invalid values detected in the time column.",
        )

    if np.any(np.diff(time_values) <= 0):
        raise HTTPException(
            status_code=422,
            detail="Time values must be strictly increasing.",
        )

    signal_data = {}

    for column in columns:
        values = pd.to_numeric(
            dataframe[column],
            errors="coerce",
        ).to_numpy(dtype=float)

        signal_data[column] = values

    return {
        "dataset_id": dataset_id,
        "filename": metadata["filename"],
        "time_column": time_column,
        "time": time_values,
        "signals": signal_data,
        "rows": len(time_values),
        "columns": columns,
        "duration_seconds": float(
            time_values[-1] - time_values[0]
        ),
    }
