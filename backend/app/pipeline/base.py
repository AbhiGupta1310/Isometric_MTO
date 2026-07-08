"""Abstract base pipeline and factory function."""

from abc import ABC, abstractmethod
from pathlib import Path

import logging

from PIL import Image

from ..config import Settings
from ..models.mto import MTOResult

logger = logging.getLogger(__name__)


class BasePipeline(ABC):
    """Abstract base class for MTO extraction pipelines."""

    @abstractmethod
    async def extract(self, image_path: Path) -> MTOResult:
        """Extract MTO data from an isometric drawing image.

        Args:
            image_path: Path to the preprocessed image file.

        Returns:
            Validated MTOResult.
        """
        ...

    def _preprocess_image(self, image_path: Path) -> Image.Image:
        """Load and preprocess the image for API submission.

        - Convert to RGB if needed (handles RGBA, P mode, etc.)
        - Resize if too large (> 1MP) to stay within API limits

        Args:
            image_path: Path to the image file.

        Returns:
            Preprocessed PIL Image.
        """
        image = Image.open(image_path)

        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")

        max_pixels = 1_000_000
        current_pixels = image.width * image.height
        if current_pixels > max_pixels:
            scale = (max_pixels / current_pixels) ** 0.5
            new_width = int(image.width * scale)
            new_height = int(image.height * scale)
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            logger.info(f"Image resized to {new_width}x{new_height}")

        return image


class FallbackPipeline(BasePipeline):
    """Pipeline that tries native Gemini first and falls back to OpenRouter on failure."""

    def __init__(self, gemini_key: str, openrouter_key: str) -> None:
        from .gemini import GeminiPipeline
        from .openrouter import OpenRouterPipeline
        self.gemini_pipeline = GeminiPipeline(api_key=gemini_key)
        self.openrouter_pipeline = OpenRouterPipeline(api_key=openrouter_key)

    async def extract(self, image_path: Path) -> MTOResult:
        try:
            logger.info("Attempting extraction with native Gemini API...")
            return await self.gemini_pipeline.extract(image_path)
        except Exception as e:
            logger.warning(
                f"Native Gemini API failed (out of credits or quota limit?): {e}. "
                "Falling back to OpenRouter pipeline..."
            )
            return await self.openrouter_pipeline.extract(image_path)


def get_pipeline(settings: Settings) -> BasePipeline:
    """Factory function to create the appropriate pipeline.

    Returns MockPipeline if no API key is configured.
    Returns FallbackPipeline if both Gemini and OpenRouter keys are configured.
    Returns GeminiPipeline if gemini_api_key is configured.
    Returns OpenRouterPipeline if openrouter_api_key is configured.
    """
    if settings.use_mock:
        from .mock import MockPipeline
        return MockPipeline()

    gemini_key = settings.gemini_api_key.strip()
    openrouter_key = settings.openrouter_api_key.strip()

    if gemini_key and openrouter_key:
        logger.info("Configuring Fallback pipeline (native Gemini -> OpenRouter).")
        return FallbackPipeline(gemini_key=gemini_key, openrouter_key=openrouter_key)

    if gemini_key:
        from .gemini import GeminiPipeline
        return GeminiPipeline(api_key=gemini_key)

    from .openrouter import OpenRouterPipeline
    return OpenRouterPipeline(api_key=openrouter_key)
