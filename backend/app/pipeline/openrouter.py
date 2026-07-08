"""OpenRouter Vision AI extraction pipeline."""

import base64
import io
import json
import logging
from pathlib import Path

import httpx

from .base import BasePipeline
from .postprocess import postprocess_mto
from .prompts import EXTRACTION_PROMPT
from .schemas import MTO_JSON_SCHEMA
from ..models.mto import MTOResult

logger = logging.getLogger(__name__)


class OpenRouterPipeline(BasePipeline):
    """Extraction pipeline using OpenRouter API."""

    def __init__(self, api_key: str) -> None:
        """Initialize OpenRouter pipeline with API key."""
        self.api_key = api_key
        # Default to a highly capable vision model on OpenRouter
        self.model = "google/gemini-3.5-flash"
        self.url = "https://openrouter.ai/api/v1/chat/completions"
        logger.info(f"OpenRouter pipeline initialized with model: {self.model}")

    async def extract(self, image_path: Path) -> MTOResult:
        """Extract MTO data from an isometric drawing using OpenRouter."""
        logger.info(f"Starting OpenRouter extraction for: {image_path.name}")
        image = self._preprocess_image(image_path)

        # Convert image to base64
        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")

        prompt = (
            EXTRACTION_PROMPT
            + "\n\nCRITICAL: You MUST return a single valid JSON object following this schema. "
            + "Do NOT include markdown blocks like ```json. Just raw JSON.\n\n"
            + json.dumps(MTO_JSON_SCHEMA, indent=2)
        )

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{img_str}"},
                        },
                    ],
                }
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1,
            "max_tokens": 8192,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "http://localhost:3000",
            "X-Title": "Isometric MTO Generator",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(self.url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()

            content = data["choices"][0]["message"]["content"]
            if not content:
                raise ValueError("Empty response from OpenRouter API")

            logger.info("OpenRouter API response received, parsing JSON...")
            # Strip markdown json blocks if present despite instructions
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()

            raw_data = json.loads(content)

        except httpx.HTTPError as e:
            logger.error(f"OpenRouter HTTP error: {e}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse OpenRouter response as JSON: {e}")
            raise ValueError(f"OpenRouter returned invalid JSON: {e}") from e
        except Exception as e:
            logger.error(f"OpenRouter API error: {e}")
            raise

        # Post-process and validate
        result = postprocess_mto(raw_data)
        logger.info(
            f"Extraction complete: {len(result.items)} items, "
            f"{result.summary.total_pipe_length_m}m pipe"
        )
        return result
