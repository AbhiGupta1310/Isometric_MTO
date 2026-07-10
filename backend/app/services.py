"""File handling and job management services."""

import logging
import shutil
import uuid
from pathlib import Path
from typing import BinaryIO
from datetime import datetime, timezone

from .config import settings
from .models import Job, JobStatus, job_store, MTOResult
from .pipeline import get_pipeline

logger = logging.getLogger(__name__)

# Magic byte signatures for content-type verification
MAGIC_BYTES = {
    "png": b"\x89PNG",
    "jpeg": b"\xff\xd8\xff",
    "pdf": b"%PDF",
}


class FileValidationError(Exception):
    """Raised when file validation fails."""
    pass


class FileService:
    """Service for file validation, storage, and preprocessing."""

    def __init__(self) -> None:
        self.upload_dir = Path(settings.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def validate_file(
        self, filename: str, content_type: str | None, file_size: int, file_obj: BinaryIO
    ) -> None:
        """Validate uploaded file for type, size, and content."""
        ext = Path(filename).suffix.lower()
        if ext not in settings.allowed_extensions:
            raise FileValidationError(
                f"Unsupported file type '{ext}'. "
                f"Allowed: {', '.join(settings.allowed_extensions)}"
            )

        if file_size > settings.max_file_size_bytes:
            raise FileValidationError(
                f"File size ({file_size / (1024*1024):.1f} MB) exceeds "
                f"maximum allowed size ({settings.max_file_size_mb} MB)."
            )

        header = file_obj.read(8)
        file_obj.seek(0)

        is_valid = False
        if ext == ".pdf":
            is_valid = header[:4] == MAGIC_BYTES["pdf"]
        elif ext in (".jpg", ".jpeg"):
            is_valid = header[:3] == MAGIC_BYTES["jpeg"]
        elif ext == ".png":
            is_valid = header[:4] == MAGIC_BYTES["png"]

        if not is_valid:
            raise FileValidationError(
                f"File content does not match extension '{ext}'. "
                "The file may be corrupted or mislabeled."
            )

    def save_file(self, filename: str, file_obj: BinaryIO) -> Path:
        """Save uploaded file to disk with a unique name."""
        ext = Path(filename).suffix.lower()
        unique_name = f"{uuid.uuid4().hex}{ext}"
        file_path = self.upload_dir / unique_name

        with open(file_path, "wb") as f:
            shutil.copyfileobj(file_obj, f)

        logger.info(f"File saved: {file_path} (original: {filename})")
        return file_path

    def convert_pdf_to_image(self, pdf_path: Path) -> Path:
        """Convert the first page of a PDF to a PNG image."""
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(pdf_path)
            if doc.page_count == 0:
                raise FileValidationError("Failed to convert PDF: no pages extracted.")

            page = doc.load_page(0)
            zoom = 200 / 72.0
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat, alpha=False)

            png_path = pdf_path.with_suffix(".png")
            pix.save(png_path)
            doc.close()
            logger.info(f"PDF converted to PNG: {png_path}")
            return png_path

        except ImportError:
            logger.error("PyMuPDF (fitz) not available. Install it with pip install pymupdf.")
            raise FileValidationError("PDF processing requires pymupdf to be installed.")
        except Exception as e:
            logger.error(f"PDF conversion error: {e}")
            raise FileValidationError(f"Failed to convert PDF to image: {e}")

    def get_image_path(self, file_path: Path) -> Path:
        """Get the image path, converting PDF if necessary."""
        if file_path.suffix.lower() == ".pdf":
            return self.convert_pdf_to_image(file_path)
        return file_path


file_service = FileService()


class MTOService:
    """Service for managing MTO extraction jobs."""

    def __init__(self) -> None:
        self.pipeline = get_pipeline(settings)

    def create_job(self, filename: str, file_path: Path) -> Job:
        """Create a new extraction job."""
        job_id = uuid.uuid4().hex[:12]
        job = Job(
            job_id=job_id,
            filename=filename,
            file_path=str(file_path),
            status=JobStatus.PENDING,
            is_mock=settings.use_mock,
        )
        job_store[job_id] = job
        logger.info(f"Job created: {job_id} for {filename}")
        return job

    async def process_job(self, job_id: str) -> MTOResult:
        """Process an extraction job asynchronously."""
        job = job_store.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        job.status = JobStatus.PROCESSING
        logger.info(f"Processing job: {job_id}")

        try:
            if not job.file_path:
                raise ValueError(f"Job {job_id} has no file_path specified.")
            file_path = Path(job.file_path)
            image_path = file_service.get_image_path(file_path)

            try:
                result = await self.pipeline.extract(image_path)
            except Exception as pipeline_err:
                logger.error(
                    f"Live extraction pipeline failed: {pipeline_err}. "
                    "Gracefully degrading to MockPipeline for demo fallback."
                )
                job.is_mock = True
                from .pipeline import MockPipeline
                mock_pipeline = MockPipeline()
                result = await mock_pipeline.extract(image_path)

            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.now(timezone.utc)
            job.result = result
            logger.info(f"Job {job_id} completed: {len(result.items)} items extracted")

            return result

        except Exception as e:
            job.status = JobStatus.FAILED
            job.completed_at = datetime.now(timezone.utc)
            job.error = str(e)
            logger.error(f"Job {job_id} failed during preparation: {e}")
            raise

    def get_job(self, job_id: str) -> Job | None:
        """Retrieve a job by ID."""
        return job_store.get(job_id)


mto_service = MTOService()
