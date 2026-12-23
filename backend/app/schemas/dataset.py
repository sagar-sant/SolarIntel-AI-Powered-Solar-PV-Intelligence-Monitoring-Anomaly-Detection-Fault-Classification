from datetime import datetime
from pydantic import BaseModel


class DatasetUploadResponse(BaseModel):
    dataset_id: str
    filename: str
    status: str
    rows: int
    columns: list[str]
    time_column: str
    start_time: float
    end_time: float
    duration_seconds: float
    missing_values: int
    duplicate_rows: int
    warnings: list[str]
    uploaded_at: datetime


class DatasetListItem(BaseModel):
    dataset_id: str
    filename: str
    rows: int
    columns: list[str]
    uploaded_at: datetime
