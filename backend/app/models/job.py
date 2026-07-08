"""Job model for tracking upload processing status."""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from .mto import MTOResult


class JobStatus(str, Enum):
    """Processing status of an upload job."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Job(BaseModel):
    """Represents an upload processing job."""
    job_id: str = Field(..., description="Unique job identifier")
    status: JobStatus = Field(default=JobStatus.PENDING)
    filename: str = Field(..., description="Original uploaded filename")
    file_path: Optional[str] = Field(None, description="Server-side file path")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    result: Optional[MTOResult] = None
    error: Optional[str] = None
    is_mock: bool = Field(default=False, description="Whether mock pipeline was used")


class JobResponse(BaseModel):
    """API response for job status queries."""
    job_id: str
    status: JobStatus
    filename: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    result: Optional[MTOResult] = None
    error: Optional[str] = None
    is_mock: bool = False


# In-memory job store (no database required for this assessment)
job_store: dict[str, Job] = {}
