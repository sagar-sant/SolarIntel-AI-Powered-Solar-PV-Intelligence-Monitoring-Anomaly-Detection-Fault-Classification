from fastapi import APIRouter, File, UploadFile, Query, HTTPException

from backend.app.schemas.dataset import DatasetUploadResponse
from backend.app.services.signal_service import get_dataset_signals

from backend.app.services.dataset_service import (
    process_csv_upload,
    list_datasets,
    get_dataset,
)

router = APIRouter(prefix="/datasets", tags=["Dataset Management"])


@router.post("/upload", response_model=DatasetUploadResponse)
async def upload_dataset(file: UploadFile = File(...)):
    return await process_csv_upload(file)


@router.get("")
def get_all_datasets():
    return {
        "count": len(list_datasets()),
        "datasets": list_datasets()
    }


@router.get("/{dataset_id}")
def get_dataset_details(dataset_id: str):
    return get_dataset(dataset_id)


@router.get("/{dataset_id}/signals")
def get_dataset_signal_data(
    dataset_id: str,
    columns: list[str] | None = Query(default=None),
    max_points: int = 10000,
    start_time: float | None = None,
    end_time: float | None = None,
):
    if max_points < 100 or max_points > 10000:
        raise HTTPException(
            422,
            "max_points must be between 100 and 10000."
        )

    return get_dataset_signals(
        dataset_id=dataset_id,
        requested_columns=columns,
        max_points=max_points,
        start_time=start_time,
        end_time=end_time,
    )
