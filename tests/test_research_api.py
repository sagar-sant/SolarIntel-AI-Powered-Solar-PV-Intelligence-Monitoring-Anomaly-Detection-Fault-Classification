import pytest
from fastapi import HTTPException

from backend.app.api.routes import research


@pytest.fixture
def valid_research_files(monkeypatch):
    recording_rows = [
        {
            "filename": "F0L.csv",
            "status": "SUCCESS",
            "total_events": "1",
            "pv_events": "1",
            "dc_events": "0",
            "grid_events": "0",
        },
        {
            "filename": "F0M.csv",
            "status": "SUCCESS",
            "total_events": "0",
            "pv_events": "0",
            "dc_events": "0",
            "grid_events": "0",
        },
    ]

    event_rows = [
        {"filename": "F0L.csv", "subsystem": "PV_side"},
    ]

    model_rows = [
        {
            "model": "Random Forest",
            "window_accuracy": "0.75",
            "window_balanced_accuracy": "0.70",
            "window_macro_f1": "0.68",
            "recording_accuracy": "0.80",
        },
    ]

    metadata = {
        "windows": 100,
        "recordings": 2,
        "scenarios": ["F0", "F1"],
        "folds": 2,
        "validation": "Leave-One-Recording-Out",
        "warning": "Synthetic test metadata.",
    }

    def fake_read_csv(path):
        name = path.name

        if name == "recording_summary.csv":
            return recording_rows

        if name == "detected_events.csv":
            return event_rows

        if name == "model_comparison.csv":
            return model_rows

        raise AssertionError(f"Unexpected CSV path: {path}")

    def fake_read_json(path):
        assert path.name == "experiment_metadata.json"
        return metadata

    monkeypatch.setattr(research, "read_csv_rows", fake_read_csv)
    monkeypatch.setattr(research, "read_json", fake_read_json)

    return recording_rows, event_rows, model_rows, metadata


def test_research_summary_returns_valid_integrity_result(
    valid_research_files,
):
    result = research.get_research_summary()

    assert result["status"] == "success"

    temporal = result["temporal_validation"]

    assert temporal["total_recordings"] == 2
    assert temporal["successful_recordings"] == 2
    assert temporal["failed_recordings"] == 0
    assert temporal["total_events"] == 1
    assert temporal["subsystem_events"]["PV_side"] == 1
    assert temporal["integrity_check"] == "passed"

    evaluation = result["model_evaluation"]

    assert evaluation["windows"] == 100
    assert evaluation["recordings"] == 2
    assert evaluation["folds"] == 2
    assert evaluation["models"][0]["name"] == "Random Forest"
    assert evaluation["models"][0]["window_accuracy"] == pytest.approx(0.75)


def test_research_summary_rejects_event_total_mismatch(
    valid_research_files,
):
    recording_rows, event_rows, _, _ = valid_research_files

    recording_rows[0]["total_events"] = "2"

    with pytest.raises(HTTPException) as error:
        research.get_research_summary()

    assert error.value.status_code == 500
    assert "recording summary total" in error.value.detail


def test_research_summary_rejects_missing_recording_columns(
    valid_research_files,
):
    recording_rows, _, _, _ = valid_research_files

    recording_rows[0].pop("pv_events")

    with pytest.raises(HTTPException) as error:
        research.get_research_summary()

    assert error.value.status_code == 500
    assert "missing required columns" in error.value.detail


def test_research_summary_handles_missing_result_file(
    monkeypatch,
):
    def missing_file(path):
        raise FileNotFoundError("Synthetic missing file")

    monkeypatch.setattr(research, "read_csv_rows", missing_file)

    with pytest.raises(HTTPException) as error:
        research.get_research_summary()

    assert error.value.status_code == 500
    assert "could not be loaded" in error.value.detail


def test_research_summary_rejects_invalid_model_metric(
    valid_research_files,
):
    _, _, model_rows, _ = valid_research_files

    model_rows[0]["window_accuracy"] = "not-a-number"

    with pytest.raises(HTTPException) as error:
        research.get_research_summary()

    assert error.value.status_code == 500
    assert "could not be loaded" in error.value.detail
