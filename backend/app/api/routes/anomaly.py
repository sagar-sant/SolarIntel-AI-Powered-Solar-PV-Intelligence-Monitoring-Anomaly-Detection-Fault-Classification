from typing import Literal

from fastapi import APIRouter, Query

from backend.app.services.anomaly_service import run_anomaly_analysis


router = APIRouter(
    prefix="/datasets",
    tags=["Anomaly Detection"],
)


@router.post("/{dataset_id}/anomaly-analysis")
def analyze_dataset(
    dataset_id: str,
    reference_dataset_id: str = Query(...),
    grid_aggregation: Literal[
        "median", "maximum", "percentile_75"
    ] = Query("percentile_75"),
    min_consecutive_bins: int = Query(3, ge=1, le=50),
):
    return run_anomaly_analysis(
        dataset_id=dataset_id,
        reference_dataset_id=reference_dataset_id,
        grid_aggregation=grid_aggregation,
        min_consecutive_bins=min_consecutive_bins,
    )
