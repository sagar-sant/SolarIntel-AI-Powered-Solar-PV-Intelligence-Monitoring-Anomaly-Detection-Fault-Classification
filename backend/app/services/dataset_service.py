import json
import uuid
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd

from fastapi import HTTPException, UploadFile

from backend.app.core.config import (
    UPLOAD_DIR,
    METADATA_DIR,
    PROCESSED_DIR,
    MAX_UPLOAD_SIZE_BYTES,
)

def initialize_storage():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


async def process_csv_upload(file: UploadFile):
    initialize_storage()

    filename = Path(file.filename or "").name

    if not filename:
        raise HTTPException(400, "A filename is required.")

    if Path(filename).suffix.lower() != ".csv":
        raise HTTPException(415, "Only CSV files are currently supported.")

    content = await file.read(MAX_UPLOAD_SIZE_BYTES + 1)

    if not content:
        raise HTTPException(400, "The uploaded file is empty.")

    if len(content) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            413,
            "The file exceeds the 200 MB upload limit."
        )

    try:
        df = pd.read_csv(BytesIO(content))
    except Exception as exc:
        raise HTTPException(
            400,
            f"Unable to parse CSV file: {str(exc)}"
        )

    if df.empty:
        raise HTTPException(400, "The CSV contains no data rows.")

    if len(df.columns) < 2:
        raise HTTPException(
            400,
            "The CSV must contain a time column and at least one signal."
        )

    if df.columns.duplicated().any():
        raise HTTPException(
            400,
            "The CSV contains duplicate column names."
        )

    time_matches = [
        col for col in df.columns
        if str(col).strip().lower() == "time"
    ]

    if not time_matches:
        raise HTTPException(
            422,
            "A 'Time' column is required for time-series analysis."
        )

    time_column = time_matches[0]

    time_values = pd.to_numeric(
        df[time_column],
        errors="coerce"
    )

    if time_values.isna().any():
        raise HTTPException(
            422,
            "The Time column contains missing or non-numeric values."
        )

    if not np.isfinite(time_values.to_numpy(dtype=float)).all():
        raise HTTPException(
            422,
            "The Time column contains infinite values."
        )

    if not time_values.is_monotonic_increasing:
        raise HTTPException(
            422,
            "Time values must be in non-decreasing order."
        )

    signal_columns = [
        col for col in df.columns if col != time_column
    ]

    numeric_signals = []
    non_numeric_signals = []

    for col in signal_columns:
        converted = pd.to_numeric(df[col], errors="coerce")

        if converted.notna().any():
            numeric_signals.append(col)
        else:
            non_numeric_signals.append(col)

    if not numeric_signals:
        raise HTTPException(
            422,
            "No numeric measurement columns were found."
        )

    missing_values = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())

    warnings = []

    if missing_values:
        warnings.append(
            f"{missing_values} missing values detected."
        )

    if duplicate_rows:
        warnings.append(
            f"{duplicate_rows} duplicate rows detected."
        )

    if non_numeric_signals:
        warnings.append(
            "Non-numeric columns excluded from measurement analysis: "
            + ", ".join(non_numeric_signals)
        )

    if time_values.duplicated().any():
        warnings.append(
            "Duplicate timestamps detected. Check sampling consistency."
        )

    if (time_values.diff().dropna() < 0).any():
        warnings.append("Time ordering requires investigation.")

    start_time = float(time_values.min())
    end_time = float(time_values.max())

    dataset_id = str(uuid.uuid4())
    uploaded_at = datetime.now(timezone.utc)

    stored_filename = f"{dataset_id}.csv"
    stored_path = UPLOAD_DIR / stored_filename

    metadata = {
        "dataset_id": dataset_id,
        "filename": filename,
        "status": "uploaded",
        "stored_filename": stored_filename,
        "rows": int(len(df)),
        "columns": [str(c) for c in df.columns],
        "numeric_signal_columns": [
            str(c) for c in numeric_signals
        ],
        "time_column": str(time_column),
        "start_time": start_time,
        "end_time": end_time,
        "duration_seconds": end_time - start_time,
        "missing_values": missing_values,
        "duplicate_rows": duplicate_rows,
        "warnings": warnings,
        "uploaded_at": uploaded_at.isoformat(),
    }

    metadata_path = METADATA_DIR / f"{dataset_id}.json"

    try:
        stored_path.write_bytes(content)
        metadata_path.write_text(
            json.dumps(metadata, indent=2),
            encoding="utf-8"
        )
    except Exception:
        stored_path.unlink(missing_ok=True)
        metadata_path.unlink(missing_ok=True)
        raise HTTPException(
            500,
            "Unable to store the uploaded dataset."
        )

    return metadata


def list_datasets():
    initialize_storage()

    datasets = []

    for path in METADATA_DIR.glob("*.json"):
        try:
            metadata = json.loads(path.read_text(encoding="utf-8"))
            datasets.append(metadata)
        except Exception:
            continue

    return sorted(
        datasets,
        key=lambda item: item.get("uploaded_at", ""),
        reverse=True
    )


def get_dataset(dataset_id: str):
    initialize_storage()

    metadata_path = METADATA_DIR / f"{dataset_id}.json"

    if not metadata_path.exists():
        raise HTTPException(404, "Dataset not found.")

    metadata = json.loads(
        metadata_path.read_text(encoding="utf-8")
    )

    data_path = UPLOAD_DIR / metadata["stored_filename"]

    if not data_path.exists():
        raise HTTPException(
            500,
            "Dataset metadata exists, but the CSV file is missing."
        )

    return metadata
