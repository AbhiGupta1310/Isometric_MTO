"""FastAPI router endpoints for health, upload, and MTO management."""

import csv
import io
import logging
import urllib.parse
from enum import Enum
from pathlib import Path
from typing import Any
from openpyxl import Workbook

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from .config import settings
from .models import (
    Job,
    JobResponse,
    JobStatus,
    MTOItem,
)
from .services import FileValidationError, file_service, mto_service

logger = logging.getLogger(__name__)

# Define routers
health_router = APIRouter()
upload_router = APIRouter()
mto_router = APIRouter()


# ==========================================
# Health Check Endpoint
# ==========================================

@health_router.get("/api/health")
async def health_check() -> dict:
    """Liveness check endpoint.

    Returns server status and whether the mock pipeline is active.
    """
    return {
        "status": "healthy",
        "mock_mode": settings.use_mock,
        "version": "1.0.0",
    }


# ==========================================
# Upload Endpoints
# ==========================================

async def _run_extraction(job_id: str) -> None:
    """Background task to run the MTO extraction pipeline."""
    try:
        await mto_service.process_job(job_id)
    except Exception as e:
        logger.error(f"Background extraction failed for job {job_id}: {e}")


@upload_router.post("/api/upload", response_model=JobResponse)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Isometric drawing (PNG, JPG, or PDF)"),
) -> JobResponse:
    """Upload an isometric drawing for MTO extraction.

    Accepts a single PNG, JPG, or PDF file. Returns a job_id immediately,
    and the extraction runs asynchronously in the background.
    """
    if not file.filename:
        raise HTTPException(status_code=422, detail="No filename provided.")

    content = await file.read()
    file_size = len(content)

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

    file_obj = io.BytesIO(content)
    file_path = file_service.save_file(file.filename, file_obj)

    job = mto_service.create_job(filename=file.filename, file_path=file_path)
    background_tasks.add_task(_run_extraction, job.job_id)

    logger.info(f"Upload accepted: {file.filename} -> job {job.job_id}")

    return JobResponse(
        job_id=job.job_id,
        status=job.status,
        filename=job.filename,
        created_at=job.created_at,
        is_mock=job.is_mock,
    )


# ==========================================
# MTO Retrieval & Export Endpoints
# ==========================================

# Headers dynamically introspected from the Pydantic model fields to ensure DRY compliance
_MTO_HEADERS = list(MTOItem.model_fields.keys())


def _build_item_row(item: MTOItem) -> list[Any]:
    """Convert an MTOItem into a flat list of values for export using model introspection."""
    row = []
    for field_name in _MTO_HEADERS:
        val = getattr(item, field_name)
        if val is None:
            row.append("")
        elif isinstance(val, Enum):
            row.append(val.value)
        elif field_name == "confidence" and isinstance(val, float):
            row.append(f"{val:.2f}")
        else:
            row.append(val)
    return row


def _get_completed_job(job_id: str) -> Job:
    """Retrieve a job and verify it is completed. Raises HTTPException if not."""
    job = mto_service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    if job.status != JobStatus.COMPLETED or not job.result:
        raise HTTPException(
            status_code=400,
            detail=f"Job is not yet completed. Current status: {job.status.value}",
        )
    return job


@mto_router.get("/api/mto/{job_id}", response_model=JobResponse)
async def get_mto(job_id: str) -> JobResponse:
    """Get the MTO extraction result for a job."""
    job = mto_service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    return JobResponse(
        job_id=job.job_id,
        status=job.status,
        filename=job.filename,
        created_at=job.created_at,
        completed_at=job.completed_at,
        result=job.result,
        error=job.error,
        is_mock=job.is_mock,
    )


@mto_router.get("/api/mto/{job_id}/csv")
async def get_mto_csv(job_id: str) -> StreamingResponse:
    """Download the MTO as a CSV file."""
    job = _get_completed_job(job_id)
    result = job.result
    if not result:
        raise HTTPException(status_code=400, detail="Job has no extraction result.")

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(_MTO_HEADERS)
    for item in result.items:
        writer.writerow(_build_item_row(item))

    output.seek(0)
    safe_filename = urllib.parse.quote(job.filename.rsplit('.', 1)[0] + f"_{job_id}")

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{safe_filename}.csv"
        }
    )


@mto_router.get("/api/mto/{job_id}/excel")
async def get_mto_excel(job_id: str) -> StreamingResponse:
    """Download the MTO as an Excel (XLSX) file."""
    job = _get_completed_job(job_id)
    result = job.result
    if not result:
        raise HTTPException(status_code=400, detail="Job has no extraction result.")

    wb = Workbook()
    ws = wb.active
    if ws is None:
        raise HTTPException(status_code=500, detail="Failed to create Excel worksheet.")

    ws.title = "MTO Export"
    ws.append(_MTO_HEADERS)
    for item in result.items:
        ws.append(_build_item_row(item))

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    safe_filename = urllib.parse.quote(job.filename.rsplit('.', 1)[0] + f"_{job_id}")

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{safe_filename}.xlsx"
        }
    )


@mto_router.get("/api/mto/{job_id}/image")
async def get_uploaded_image(job_id: str) -> FileResponse:
    """Get the original uploaded drawing image for preview."""
    job = mto_service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    if job.is_mock:
        # Search path candidates for Marked_isometric.pdf
        base_dir = Path(__file__).resolve().parent.parent.parent
        backend_dir = Path(__file__).resolve().parent.parent
        
        candidates = [
            base_dir / "sample_drawings" / "Marked_isometric.pdf",
            backend_dir / "sample_drawings" / "Marked_isometric.pdf",
        ]
        
        sample_pdf = None
        for candidate in candidates:
            if candidate.exists():
                sample_pdf = candidate
                break

        if sample_pdf:
            sample_png = sample_pdf.with_suffix(".png")

            if not sample_png.exists():
                try:
                    file_service.convert_pdf_to_image(sample_pdf)
                except Exception as e:
                    logger.error(f"Failed to convert sample PDF to image: {e}")

            if sample_png.exists():
                return FileResponse(
                    path=str(sample_png),
                    filename="Marked_isometric.png",
                    media_type="image/png",
                )
            else:
                return FileResponse(
                    path=str(sample_pdf),
                    filename="Marked_isometric.pdf",
                    media_type="application/pdf",
                )

    if not job.file_path:
        raise HTTPException(status_code=404, detail="Uploaded file path is missing.")

    file_path = Path(job.file_path)

    # If PDF, serve the converted PNG
    png_path = file_path.with_suffix(".png")
    if file_path.suffix.lower() == ".pdf" and png_path.exists():
        file_path = png_path

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Uploaded file not found on disk.")

    return FileResponse(
        path=str(file_path),
        filename=job.filename,
        media_type="image/png" if file_path.suffix.lower() == ".png" else "image/jpeg",
    )
