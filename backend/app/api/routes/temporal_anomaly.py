from fastapi import APIRouter

from backend.app.services.temporal_anomaly_service import (
    run_temporal_anomaly_analysis,
)


router = APIRouter(
    prefix="/datasets",
    tags=["Temporal Anomaly Detection"],
)


@router.post("/{dataset_id}/temporal-anomaly-analysis")
def analyze_temporal_changes(dataset_id: str):
    return run_temporal_anomaly_analysis(
        dataset_id=dataset_id,
    )
