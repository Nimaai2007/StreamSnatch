from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, field_validator

from config import ALLOWED_SCHEMES


class DetectRequest(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def must_be_http(cls, v: str) -> str:
        v = v.strip()
        if not v.startswith(ALLOWED_SCHEMES):
            raise ValueError("URL must start with http:// or https://")
        return v


class QualityOption(BaseModel):
    format_id: str
    resolution: str
    ext: str
    note: Optional[str] = None
    filesize_approx: Optional[int] = None


class DetectResponse(BaseModel):
    title: Optional[str] = None
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    uploader: Optional[str] = None
    source_url: str
    qualities: List[QualityOption] = []


class DownloadRequest(BaseModel):
    url: str
    format_id: str
    title: Optional[str] = None
    resolution: Optional[str] = None
    ext: Optional[str] = None

    @field_validator("url")
    @classmethod
    def must_be_http(cls, v: str) -> str:
        v = v.strip()
        if not v.startswith(ALLOWED_SCHEMES):
            raise ValueError("URL must start with http:// or https://")
        return v


class DownloadStartResponse(BaseModel):
    download_id: str
    message: str


class ProgressStatus(BaseModel):
    download_id: str
    title: Optional[str] = None
    status: str
    progress: float
    speed: str
    eta: str
    error_message: Optional[str] = ""


class HistoryItem(BaseModel):
    id: int
    download_id: str
    title: str
    url: str
    resolution: str
    ext: str
    file_path: str
    status: str
    progress: float
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
