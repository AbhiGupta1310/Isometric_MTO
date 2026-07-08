"""Gemini Vision AI extraction pipeline.

Uses Google AI Studio's Gemini 3.5 Flash model with vision input and
structured JSON output to extract MTO data from piping isometric drawings.
"""

import json
import logging
from pathlib import Path

import google.generativeai as genai

from .base import BasePipeline
from .postprocess import postprocess_mto
from .prompts import EXTRACTION_PROMPT
from ..models.mto import MTOResult

logger = logging.getLogger(__name__)


class GeminiPipeline(BasePipeline):
    """Real extraction pipeline using Google Gemini Vision API."""

    def __init__(self, api_key: str) -> None:
        """Initialize Gemini pipeline with API key.

        Args:
            api_key: Google AI Studio API key.
        """
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel("gemini-3.5-flash")
        logger.info("Gemini pipeline initialized with model: gemini-3.5-flash")

    async def extract(self, image_path: Path) -> MTOResult:
        """Extract MTO data from an isometric drawing using Gemini Vision.

        Args:
            image_path: Path to the preprocessed image file.

        Returns:
            Validated and post-processed MTOResult.

        Raises:
            Exception: If Gemini API call fails or response parsing fails.
        """
        logger.info(f"Starting Gemini extraction for: {image_path.name}")

        # Step 1: Pre-process the image
        image = self._preprocess_image(image_path)

        from .schemas import MTO_JSON_SCHEMA
        # Step 2: Build the prompt
        prompt = EXTRACTION_PROMPT + "\n\nCRITICAL: You MUST return a single valid JSON object following this schema. Do NOT include markdown blocks like ```json. Just raw JSON.\n\n" + json.dumps(MTO_JSON_SCHEMA, indent=2)

        # Step 3: Call Gemini with vision input
        try:
            # Use native async method to avoid thread-pool deadlocks in FastAPI BackgroundTasks
            response = await self.model.generate_content_async(
                [prompt, image],
                generation_config=genai.GenerationConfig(
                    response_mime_type="application/json",
                    temperature=0.1,  # Low temperature for factual extraction
                    max_output_tokens=8192,
                )
            )

            if not response.text:
                raise ValueError("Empty response from Gemini API")

            logger.info(f"Gemini API raw response text: {response.text}")
            logger.info("Gemini API response received, parsing JSON...")

            # Step 4: Parse the JSON response
            raw_data = json.loads(response.text)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {e}")
            logger.error(f"Raw response: {response.text[:500]}")
            raise ValueError(f"Gemini returned invalid JSON: {e}") from e
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise

        # Step 5: Post-process and validate
        result = postprocess_mto(raw_data)
        logger.info(
            f"Extraction complete: {len(result.items)} items, "
            f"{result.summary.total_pipe_length_m}m pipe"
        )

        return result
