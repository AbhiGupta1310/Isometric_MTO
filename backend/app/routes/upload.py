"""File upload endpoint.

Handles multipart file upload, validation, and triggers async MTO extraction.
Uses BackgroundTasks to process the extraction asynchronously so the client
gets an immediate job_id response and can poll for results.
"""

import io
import logging

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile

from ..models.job import JobResponse
from ..services.file_service import FileValidationError, file_service
from ..services.mto_service import mto_service

logger = logging.getLogger(__name__)

router = APIRouter()


async def _run_extraction(job_id: str) -> None:
    """Background task to run the MTO extraction pipeline."""
    try:
        await mto_service.process_job(job_id)
    except Exception as e:
        logger.error(f"Background extraction failed for job {job_id}: {e}")


@router.post("/api/upload", response_model=JobResponse)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Isometric drawing (PNG, JPG, or PDF)"),
) -> JobResponse:
    """Upload an isometric drawing for MTO extraction.

    Accepts a single PNG, JPG, or PDF file. Returns a job_id immediately,
    and the extraction runs asynchronously in the background.

    - **file**: The isometric drawing to process (max 20 MB).
    """
    if not file.filename:
        raise HTTPException(status_code=422, detail="No filename provided.")

    # Read file content for validation
    content = await file.read()
    file_size = len(content)

    # Validate the file
    try:
        file_obj = io.BytesIO(content)
        file_service.validate_file(
            filename=file.filename,
            content_type=file.content_type,
            file_size=file_size,
            file_obj=file_obj,
        )
    except FileValidationError as e:
        error_msg = str(e)
        if "exceeds" in error_msg:
            raise HTTPException(status_code=413, detail=error_msg)
        raise HTTPException(status_code=422, detail=error_msg)

    # Save the file
    file_obj = io.BytesIO(content)
    file_path = file_service.save_file(file.filename, file_obj)

    # Create a job
    job = mto_service.create_job(filename=file.filename, file_path=file_path)

    # Start extraction in background
    background_tasks.add_task(_run_extraction, job.job_id)

    logger.info(f"Upload accepted: {file.filename} -> job {job.job_id}")

    return JobResponse(
        job_id=job.job_id,
        status=job.status,
        filename=job.filename,
        created_at=job.created_at,
        is_mock=job.is_mock,
    )
