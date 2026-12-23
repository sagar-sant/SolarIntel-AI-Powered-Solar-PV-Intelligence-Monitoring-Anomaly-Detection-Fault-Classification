import csv
import json
from collections import Counter
from pathlib import Path

from fastapi import APIRouter, HTTPException

from backend.app.core.config import PROJECT_ROOT


router = APIRouter(tags=["research"])

TEMPORAL_RUN = (
    PROJECT_ROOT
    / "results"
    / "metrics"
    / "temporal_validation_20261219_142834"
)

MODEL_RESULTS = (
    PROJECT_ROOT
    / "results"
    / "model_evaluation"
)


def read_csv_rows(path: Path):
    if not path.is_file():
        raise FileNotFoundError(f"Required results file not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def read_json(path: Path):
    if not path.is_file():
        raise FileNotFoundError(f"Required metadata file not found: {path}")

    with path.open("r", encoding="utf-8-sig") as file:
        return json.load(file)


@router.get("/research/summary")
def get_research_summary():
    try:
        recording_rows = read_csv_rows(
            TEMPORAL_RUN / "recording_summary.csv"
        )

        event_rows = read_csv_rows(
            TEMPORAL_RUN / "detected_events.csv"
        )

        model_rows = read_csv_rows(
            MODEL_RESULTS / "model_comparison.csv"
        )

        metadata = read_json(
            MODEL_RESULTS / "experiment_metadata.json"
        )

        if not recording_rows:
            raise ValueError("Recording summary contains no rows.")

        if not model_rows:
            raise ValueError("Model comparison contains no rows.")

        required_recording_columns = {
            "filename", "status", "total_events",
            "pv_events", "dc_events", "grid_events"
        }

        if not required_recording_columns.issubset(recording_rows[0]):
            raise ValueError("Recording summary is missing required columns.")

        required_event_columns = {"filename", "subsystem"}

        if not event_rows or not required_event_columns.issubset(event_rows[0]):
            raise ValueError("Event log is empty or missing required columns.")

        required_model_columns = {
            "model",
            "window_accuracy",
            "window_balanced_accuracy",
            "window_macro_f1",
            "recording_accuracy",
        }

        if not required_model_columns.issubset(model_rows[0]):
            raise ValueError("Model comparison is missing required columns.")

        successful_rows = [
            row for row in recording_rows
            if row["status"].strip().upper() == "SUCCESS"
        ]

        failed_rows = [
            row for row in recording_rows
            if row["status"].strip().upper() != "SUCCESS"
        ]

        event_counts = Counter(
            row["subsystem"] for row in event_rows
        )

        subsystem_counts = {
            "PV_side": event_counts.get("PV_side", 0),
            "DC_link": event_counts.get("DC_link", 0),
            "Grid_side": event_counts.get("Grid_side", 0),
        }

        event_total = len(event_rows)

        summary_total = sum(
            int(row["total_events"]) for row in successful_rows
        )

        if summary_total != event_total:
            raise ValueError(
                "Integrity check failed: recording summary total "
                "does not match the event log."
            )

        if sum(subsystem_counts.values()) != event_total:
            raise ValueError(
                "Integrity check failed: subsystem totals do not "
                "match the event log."
            )

        models = []

        for row in model_rows:
            models.append({
                "name": row["model"],
                "window_accuracy": float(row["window_accuracy"]),
                "window_balanced_accuracy": float(
                    row["window_balanced_accuracy"]
                ),
                "window_macro_f1": float(row["window_macro_f1"]),
                "recording_accuracy": float(row["recording_accuracy"]),
            })

        return {
            "status": "success",
            "temporal_validation": {
                "source_run": TEMPORAL_RUN.name,
                "total_recordings": len(recording_rows),
                "successful_recordings": len(successful_rows),
                "failed_recordings": len(failed_rows),
                "total_events": event_total,
                "subsystem_events": subsystem_counts,
                "integrity_check": "passed",
            },
            "model_evaluation": {
                "source_directory": "results/model_evaluation",
                "windows": metadata["windows"],
                "recordings": metadata["recordings"],
                "scenarios": len(metadata["scenarios"]),
                "folds": metadata["folds"],
                "validation": metadata["validation"],
                "models": models,
                "warning": metadata.get("warning", ""),
            },
        }

    except (FileNotFoundError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Research results could not be loaded: {exc}",
        ) from exc

    except (OSError, csv.Error, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Research results could not be read: {exc}",
        ) from exc
