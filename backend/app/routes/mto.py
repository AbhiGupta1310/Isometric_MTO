"""MTO retrieval and export endpoints."""

import csv
import io
import logging
import urllib.parse
from openpyxl import Workbook
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, StreamingResponse

from ..models.job import Job, JobResponse, JobStatus
from ..models.mto import MTOItem
from ..services.mto_service import mto_service

logger = logging.getLogger(__name__)

router = APIRouter()

# Shared column definitions for CSV and Excel exports
_MTO_HEADERS = [
    "item_no", "category", "description", "size_nps", "schedule_rating",
    "material_spec", "end_type", "quantity", "unit", "length_m",
    "confidence", "remarks",
]


def _build_item_row(item: MTOItem) -> list[Any]:
    """Convert an MTOItem into a flat row for export."""
    return [
        item.item_no,
        item.category.value,
        item.description,
        item.size_nps,
        item.schedule_rating or "",
        item.material_spec or "",
        item.end_type.value if item.end_type else "",
        item.quantity,
        item.unit.value,
        item.length_m if item.length_m is not None else "",
        f"{item.confidence:.2f}" if item.confidence is not None else "",
        item.remarks or "",
    ]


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


@router.get("/api/mto/{job_id}", response_model=JobResponse)
async def get_mto(job_id: str) -> JobResponse:
    """Get the MTO extraction result for a job.

    Returns the current job status. If processing is complete,
    the result field contains the full MTO data.

    - **job_id**: The job identifier returned by the upload endpoint.
    """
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


@router.get("/api/mto/{job_id}/csv")
async def get_mto_csv(job_id: str) -> StreamingResponse:
    """Download the MTO as a CSV file.

    - **job_id**: The job identifier.
    """
    job = _get_completed_job(job_id)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(_MTO_HEADERS)
    for item in job.result.items:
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


@router.get("/api/mto/{job_id}/excel")
async def get_mto_excel(job_id: str) -> StreamingResponse:
    """Download the MTO as an Excel (XLSX) file.

    - **job_id**: The job identifier.
    """
    job = _get_completed_job(job_id)

    wb = Workbook()
    ws = wb.active
    ws.title = "MTO Export"
    ws.append(_MTO_HEADERS)
    for item in job.result.items:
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


@router.get("/api/mto/{job_id}/image")
async def get_uploaded_image(job_id: str) -> FileResponse:
    """Get the original uploaded drawing image for preview.

    - **job_id**: The job identifier.
    """
    job = mto_service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    if job.is_mock:
        # Search path candidates for Marked_isometric.pdf
        base_dir = Path(__file__).resolve().parent.parent.parent.parent
        backend_dir = Path(__file__).resolve().parent.parent.parent
        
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
                    from ..services.file_service import file_service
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
