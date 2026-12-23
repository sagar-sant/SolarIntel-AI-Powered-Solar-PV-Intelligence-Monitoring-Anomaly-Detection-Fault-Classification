import numpy as np
import pandas as pd
import pytest

from fastapi import HTTPException

from backend.app.services import temporal_anomaly_service as temporal


@pytest.fixture
def synthetic_recording(tmp_path, monkeypatch):
    """Create an isolated synthetic recording for input-validation tests."""
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True)

    filename = "synthetic.csv"
    csv_path = upload_dir / filename

    metadata = {
        "dataset_id": "synthetic-test-id",
        "filename": filename,
        "stored_filename": filename,
        "time_column": "Time",
        "numeric_signal_columns": list(temporal.SIGNALS),
    }

    monkeypatch.setattr(temporal, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(temporal, "get_dataset", lambda dataset_id: metadata)

    def write_recording(times, overrides=None):
        data = {"Time": times}

        for signal in temporal.SIGNALS:
            data[signal] = np.ones(len(times), dtype=float)

        if overrides:
            data.update(overrides)

        pd.DataFrame(data).to_csv(csv_path, index=False)

    return metadata, write_recording


def test_load_recording_accepts_valid_synthetic_input(synthetic_recording):
    metadata, write_recording = synthetic_recording
    write_recording([0.0, 5.0])

    loaded_metadata, dataframe, time_column = temporal._load_recording(
        metadata["dataset_id"]
    )

    assert loaded_metadata["dataset_id"] == metadata["dataset_id"]
    assert time_column == "Time"
    assert len(dataframe) == 2
    assert dataframe["Time"].iloc[-1] == 5.0


def test_load_recording_rejects_missing_required_signal(
    synthetic_recording, monkeypatch
):
    metadata, write_recording = synthetic_recording
    write_recording([0.0, 5.0])

    incomplete_signals = [
        signal for signal in temporal.SIGNALS if signal != "Vdc"
    ]

    incomplete_metadata = {
        **metadata,
        "numeric_signal_columns": incomplete_signals,
    }

    monkeypatch.setattr(
        temporal,
        "get_dataset",
        lambda dataset_id: incomplete_metadata,
    )

    with pytest.raises(HTTPException) as error:
        temporal._load_recording(metadata["dataset_id"])

    assert error.value.status_code == 422
    assert "Vdc" in str(error.value.detail)


def test_load_recording_rejects_non_finite_measurements(synthetic_recording):
    metadata, write_recording = synthetic_recording

    write_recording(
        [0.0, 5.0],
        {"Vdc": [1.0, np.inf]},
    )

    with pytest.raises(HTTPException) as error:
        temporal._load_recording(metadata["dataset_id"])

    assert error.value.status_code == 422
    assert "non-finite" in error.value.detail


def test_load_recording_rejects_non_increasing_timestamps(
    synthetic_recording
):
    metadata, write_recording = synthetic_recording
    write_recording([0.0, 5.0, 5.0])

    with pytest.raises(HTTPException) as error:
        temporal._load_recording(metadata["dataset_id"])

    assert error.value.status_code == 422
    assert "strictly increasing" in error.value.detail


def test_load_recording_rejects_recording_without_monitoring_interval(
    synthetic_recording
):
    metadata, write_recording = synthetic_recording
    write_recording([0.0, 4.9])

    with pytest.raises(HTTPException) as error:
        temporal._load_recording(metadata["dataset_id"])

    assert error.value.status_code == 422
    assert "monitoring interval" in error.value.detail


def test_baseline_requires_sufficient_complete_windows():
    features = pd.DataFrame({
        "time_s": [],
    })

    with pytest.raises(HTTPException) as error:
        temporal._estimate_baseline(features)

    assert error.value.status_code == 422
    assert "baseline interval" in error.value.detail


def test_calibration_requires_sufficient_complete_windows():
    scores = pd.DataFrame({
        "time_s": [],
    })

    with pytest.raises(HTTPException) as error:
        temporal._calibrate_thresholds(scores)

    assert error.value.status_code == 422
    assert "calibration interval" in error.value.detail


def make_dc_link_monitoring(flags):
    rows = []

    for index, flag in enumerate(flags):
        rows.append({
            "bin_id": 250 + index,
            "time_s": 5.01 + index * temporal.BIN_WIDTH_SECONDS,
            "sample_count": 200,
            "DC_link_score": 5.0 if flag else 0.5,
            "Vdc_mean_deviation": 4.0 if flag else 0.2,
            "Vdc_std_deviation": 3.0 if flag else 0.1,
            "Vdc_rms_deviation": 2.0 if flag else 0.1,
        })

    return pd.DataFrame(rows)


def test_short_threshold_excursion_is_not_qualified_as_event():
    monitoring = make_dc_link_monitoring([True, True])

    result, active, events = temporal._detect_events(
        monitoring,
        "DC_link",
        threshold=1.0,
    )

    assert int(result["raw_threshold_exceedance"].sum()) == 2
    assert int(active.sum()) == 0
    assert events == []


def test_three_consecutive_threshold_exceedances_form_event():
    monitoring = make_dc_link_monitoring([True, True, True])

    result, active, events = temporal._detect_events(
        monitoring,
        "DC_link",
        threshold=1.0,
    )

    assert int(result["raw_threshold_exceedance"].sum()) == 3
    assert int(active.sum()) == 3
    assert len(events) == 1

    event = events[0]

    assert event["number_of_bins"] == 3
    assert event["start_time_s"] == pytest.approx(5.0)
    assert event["end_time_s"] == pytest.approx(5.06)
    assert event["maximum_score"] == pytest.approx(5.0)
    assert len(event["top_contributing_features"]) == 3
