"""MTO service — orchestrates the extraction pipeline and job management."""

import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from ..config import settings
from ..models.job import Job, JobStatus, job_store
from ..models.mto import MTOResult
from ..pipeline.base import get_pipeline
from .file_service import file_service

logger = logging.getLogger(__name__)


class MTOService:
    """Service for managing MTO extraction jobs."""

    def __init__(self) -> None:
        self.pipeline = get_pipeline(settings)

    def create_job(self, filename: str, file_path: Path) -> Job:
        """Create a new extraction job.

        Args:
            filename: Original filename.
            file_path: Path to the saved file.

        Returns:
            The created Job instance.
        """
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
        """Process an extraction job asynchronously.

        Args:
            job_id: The job identifier.

        Returns:
            The extracted MTOResult.

        Raises:
            ValueError: If job not found.
            Exception: If extraction fails.
        """
        job = job_store.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        job.status = JobStatus.PROCESSING
        logger.info(f"Processing job: {job_id}")

        try:
            # Get image path (convert PDF if needed)
            file_path = Path(job.file_path)  # type: ignore
            image_path = file_service.get_image_path(file_path)

            try:
                # Run the extraction pipeline
                result = await self.pipeline.extract(image_path)
            except Exception as pipeline_err:
                logger.error(
                    f"Live extraction pipeline failed: {pipeline_err}. "
                    "Gracefully degrading to MockPipeline for demo fallback."
                )
                # Flag the job as a mock/demo run so the UI labels it and shows preview
                job.is_mock = True
                from ..pipeline.mock import MockPipeline
                mock_pipeline = MockPipeline()
                result = await mock_pipeline.extract(image_path)

            # Update job with results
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
