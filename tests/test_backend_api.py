import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import dataset_service, signal_service


@pytest.fixture
def isolated_storage(monkeypatch, tmp_path):
    """Redirect all dataset storage to temporary test directories."""
    upload_dir = tmp_path / "uploads"
    metadata_dir = tmp_path / "metadata"
    processed_dir = tmp_path / "processed"

    monkeypatch.setattr(dataset_service, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(dataset_service, "METADATA_DIR", metadata_dir)
    monkeypatch.setattr(dataset_service, "PROCESSED_DIR", processed_dir)
    monkeypatch.setattr(signal_service, "UPLOAD_DIR", upload_dir)

    return {
        "uploads": upload_dir,
        "metadata": metadata_dir,
        "processed": processed_dir,
    }


@pytest.fixture
def client(isolated_storage):
    """Use the application without starting its production lifespan."""
    return TestClient(app)


def upload_csv(client, filename="synthetic.csv", content=None):
    if content is None:
        content = (
            "Time,Ipv,Vpv\n"
            "0.0,1.0,100.0\n"
            "0.1,1.2,101.0\n"
            "0.2,1.4,102.0\n"
            "0.3,1.6,103.0\n"
        )

    return client.post(
        "/api/v1/datasets/upload",
        files={"file": (filename, content, "text/csv")},
    )


def test_health_endpoint(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_valid_csv_upload_and_metadata(client, isolated_storage):
    response = upload_csv(client)

    assert response.status_code == 200

    data = response.json()

    assert data["filename"] == "synthetic.csv"
    assert data["status"] == "uploaded"
    assert data["rows"] == 4
    assert data["time_column"] == "Time"
    assert data["columns"] == ["Time", "Ipv", "Vpv"]
    assert data["start_time"] == 0.0
    assert data["end_time"] == 0.3
    assert data["duration_seconds"] == pytest.approx(0.3)

    dataset_id = data["dataset_id"]

    assert (isolated_storage["uploads"] / f"{dataset_id}.csv").is_file()
    assert (isolated_storage["metadata"] / f"{dataset_id}.json").is_file()


def test_unsupported_file_type_is_rejected(client):
    response = upload_csv(client, filename="synthetic.txt")

    assert response.status_code == 415
    assert response.json()["detail"] == "Only CSV files are currently supported."


def test_missing_time_column_is_rejected(client):
    response = upload_csv(
        client,
        content=(
            "Ipv,Vpv\n"
            "1.0,100.0\n"
            "1.2,101.0\n"
        ),
    )

    assert response.status_code == 422
    assert "Time" in response.json()["detail"]


def test_non_monotonic_timestamps_are_rejected(client):
    response = upload_csv(
        client,
        content=(
            "Time,Ipv,Vpv\n"
            "0.0,1.0,100.0\n"
            "0.2,1.2,101.0\n"
            "0.1,1.4,102.0\n"
        ),
    )

    assert response.status_code == 422
    assert "non-decreasing order" in response.json()["detail"]


def test_dataset_listing_and_retrieval(client):
    upload_response = upload_csv(client)

    assert upload_response.status_code == 200
    dataset_id = upload_response.json()["dataset_id"]

    list_response = client.get("/api/v1/datasets")

    assert list_response.status_code == 200
    assert list_response.json()["count"] == 1
    assert list_response.json()["datasets"][0]["dataset_id"] == dataset_id

    detail_response = client.get(f"/api/v1/datasets/{dataset_id}")

    assert detail_response.status_code == 200
    assert detail_response.json()["dataset_id"] == dataset_id


def test_signal_retrieval_and_statistics(client):
    upload_response = upload_csv(client)

    assert upload_response.status_code == 200
    dataset_id = upload_response.json()["dataset_id"]

    response = client.get(
        f"/api/v1/datasets/{dataset_id}/signals",
        params={"columns": "Ipv"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["dataset_id"] == dataset_id
    assert data["window_rows"] == 4
    assert data["returned_points"] == 4
    assert data["downsampled"] is False
    assert data["signals"]["Ipv"] == [1.0, 1.2, 1.4, 1.6]

    assert data["statistics"]["Ipv"]["valid_samples"] == 4
    assert data["statistics"]["Ipv"]["minimum"] == pytest.approx(1.0)
    assert data["statistics"]["Ipv"]["maximum"] == pytest.approx(1.6)
    assert data["statistics"]["Ipv"]["mean"] == pytest.approx(1.3)
