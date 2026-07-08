"""File handling service.

Handles file validation (type, size, magic bytes), storage, and PDF-to-image
conversion for the upload pipeline.
"""

import logging
import shutil
import uuid
from pathlib import Path
from typing import BinaryIO

from PIL import Image

from ..config import settings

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
        """Validate uploaded file for type, size, and content.

        Args:
            filename: Original filename.
            content_type: MIME type from the upload.
            file_size: File size in bytes.
            file_obj: File-like object for magic byte checking.

        Raises:
            FileValidationError: If validation fails.
        """
        # Check extension
        ext = Path(filename).suffix.lower()
        if ext not in settings.allowed_extensions:
            raise FileValidationError(
                f"Unsupported file type '{ext}'. "
                f"Allowed: {', '.join(settings.allowed_extensions)}"
            )

        # Check file size
        if file_size > settings.max_file_size_bytes:
            raise FileValidationError(
                f"File size ({file_size / (1024*1024):.1f} MB) exceeds "
                f"maximum allowed size ({settings.max_file_size_mb} MB)."
            )

        # Verify magic bytes (don't trust client content-type)
        header = file_obj.read(8)
        file_obj.seek(0)  # Reset for later reading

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
        """Save uploaded file to disk with a unique name.

        Args:
            filename: Original filename (used for extension).
            file_obj: File-like object to save.

        Returns:
            Path to the saved file.
        """
        ext = Path(filename).suffix.lower()
        unique_name = f"{uuid.uuid4().hex}{ext}"
        file_path = self.upload_dir / unique_name

        with open(file_path, "wb") as f:
            shutil.copyfileobj(file_obj, f)

        logger.info(f"File saved: {file_path} (original: {filename})")
        return file_path

    def convert_pdf_to_image(self, pdf_path: Path) -> Path:
        """Convert the first page of a PDF to a PNG image.

        Uses PyMuPDF (fitz) which is fully self-contained and does not
        require external system dependencies like poppler.

        Args:
            pdf_path: Path to the PDF file.

        Returns:
            Path to the converted PNG image.
        """
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(pdf_path)
            if doc.page_count == 0:
                raise FileValidationError("Failed to convert PDF: no pages extracted.")

            # Load the first page
            page = doc.load_page(0)
            
            # Render page to an image (pixmap) at ~200 DPI
            zoom = 200 / 72.0
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat, alpha=False)

            # Save first page as PNG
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
        """Get the image path, converting PDF if necessary.

        Args:
            file_path: Path to the uploaded file.

        Returns:
            Path to an image file (PNG/JPG).
        """
        if file_path.suffix.lower() == ".pdf":
            return self.convert_pdf_to_image(file_path)
        return file_path


file_service = FileService()
