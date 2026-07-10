"""Consolidated extraction pipelines and post-processing.

This module houses the abstract base pipeline, concrete pipelines (native Gemini,
OpenRouter, Mock, and Fallback), prompts, and validation logic.
"""

import abc
import asyncio
import base64
import io
import json
import logging
from pathlib import Path
from typing import Any
from PIL import Image
import google.generativeai as genai
import httpx

from ..config import Settings
from ..models import (
    ComponentCategory,
    DrawingMeta,
    EndType,
    MTOItem,
    MTOResult,
    MTOSummary,
    UnitType,
)
from .schemas import MTO_JSON_SCHEMA

logger = logging.getLogger(__name__)

# ==========================================
# Extraction Prompt
# ==========================================

EXTRACTION_PROMPT = """You are an expert piping engineer and QA/QC inspector specializing in reading piping isometric drawings and generating Material Take-Off (MTO) reports.

## YOUR GOAL
Analyze the piping isometric drawing image and extract a complete, accurate Material Take-Off (MTO) as a single JSON object containing "drawing_meta", "items", and "summary".

## IMPORTANT: CRITICAL PRIORITIES & DOMAIN RULES
1. FOCUS ON BLUEPRINT ROUTES & PIPING SYMBOLS:
   - Identify the main geometric line routes representing pipes. Sum their lengths in meters (M) using explicitly written dimensions (in mm, e.g. 12000 mm -> 12.00 m).
   - Identify Fittings: elbows (90° / 45° sharp direction changes), branches (tees joining the route), and reducers (trapezoid shapes where the route line thickness or tag size changes).
   - Identify Flanges: tick marks or perpendicular lines on the route.
   - Identify Valves: bowtie symbols (two triangles touching at their tips). Read standard types (gate, globe, ball, check, butterfly).
   
2. IGNORE INSPECTION TEST STAMPS / CML / TML CIRCLES:
   - DO NOT extract circles containing numbers or thickness measurement locations (e.g., S.No.304, TML, CML, UT thickness test tags) as line items. Ignore these entirely. They do NOT represent physical piping components and must not be reported in the MTO items list or summary.
   - Ignore structural comments, unit names, flow arrows, or "OPERATOR NORTH" stamps as piping items.

3. PARSE NOMINAL PIPE SIZES (NPS) ACCURATELY:
   - Scan the handwritten or printed route annotations for sizes such as "12\"", "2\"", "1.5\"", etc.
   - Map these sizes to the corresponding pipe segments, elbows, tees, valves, and flanges. If a header line is 12" and branches off to 2", make sure the components on the 12" route are marked as 12" and the components on the 2" route are marked as 2".

4. END CONNECTION TYPE VERIFICATION:
   - BW (Butt-Weld): Standard for larger sizes (e.g., 2" and above).
   - SW (Socket-Weld) / THD (Threaded): Standard for small-bore piping (e.g., 1.5" and below) where noted in weld specifications or drawing details.
   - FLGD (Flanged): Standard connection type for flanges and flanged valves.

## DATA FORMAT & SCHEMA DEFINITIONS

- Category Enum: "PIPE", "FITTING", "FLANGE", "VALVE", "GASKET", "BOLT", "SUPPORT".
- Quantify PIPE by total length in meters (unit: M).
- Quantify FITTING, FLANGE, VALVE, GASKET by count (unit: EA).
- Quantify BOLT by count of sets (unit: SET).
- Consolidate identical items by size, class, and spec into a single row, summing their quantities.
- Assign a confidence score (0.0 to 1.0) for each item depending on legibility.

Return ONLY a single valid JSON object following the schema layout.
"""


# ==========================================
# Post-processing & Validation
# ==========================================

def postprocess_mto(raw_data: dict[str, Any]) -> MTOResult:
    """Validate, normalize, and enrich raw MTO data from the LLM."""
    meta_data = raw_data.get("drawing_meta", {})
    drawing_meta = _parse_drawing_meta(meta_data)

    raw_items = raw_data.get("items", [])
    items = _parse_items(raw_items)

    items = _derive_joint_consumables(items)

    for idx, item in enumerate(items, start=1):
        item.item_no = idx

    raw_summary = raw_data.get("summary", {})
    summary = _compute_summary(items, raw_summary)

    return MTOResult(
        drawing_meta=drawing_meta,
        items=items,
        summary=summary,
    )


def _parse_drawing_meta(data: dict[str, Any]) -> DrawingMeta:
    """Parse drawing metadata, handling missing/null fields gracefully."""
    try:
        return DrawingMeta(**{k: v for k, v in data.items() if v is not None and v != ""})
    except Exception as e:
        logger.warning(f"Error parsing drawing meta: {e}. Using defaults.")
        return DrawingMeta()


def _parse_items(raw_items: list[dict[str, Any]]) -> list[MTOItem]:
    """Parse raw item dicts into validated MTOItem models."""
    items: list[MTOItem] = []
    for i, raw in enumerate(raw_items):
        try:
            category = raw.get("category", "").upper().strip()
            if category not in [c.value for c in ComponentCategory]:
                logger.warning(f"Unknown category '{category}' in item {i+1}, skipping.")
                continue

            unit = raw.get("unit", "EA").upper().strip()
            if unit not in [u.value for u in UnitType]:
                if category == "PIPE":
                    unit = "M"
                elif category == "BOLT":
                    unit = "SET"
                else:
                    unit = "EA"

            end_type = raw.get("end_type")
            if end_type and isinstance(end_type, str):
                end_type = end_type.upper().strip()
                if end_type not in [e.value for e in EndType]:
                    end_type = None

            item = MTOItem(
                item_no=raw.get("item_no", i + 1),
                category=ComponentCategory(category),
                description=raw.get("description", ""),
                size_nps=str(raw.get("size_nps", "")),
                schedule_rating=raw.get("schedule_rating"),
                material_spec=raw.get("material_spec"),
                end_type=EndType(end_type) if end_type else None,
                quantity=float(raw.get("quantity", 1)),
                unit=UnitType(unit),
                length_m=float(raw["length_m"]) if raw.get("length_m") else None,
                confidence=float(raw["confidence"]) if raw.get("confidence") is not None else None,
                remarks=raw.get("remarks", ""),
            )
            items.append(item)

        except Exception as e:
            logger.warning(f"Error parsing item {i+1}: {e}. Skipping.")
            continue

    return items


def _derive_joint_consumables(items: list[MTOItem]) -> list[MTOItem]:
    """Derive gasket and bolt set entries from flanged joints."""
    total_flanges = sum(
        int(item.quantity) for item in items if item.category == ComponentCategory.FLANGE
    )
    flanged_valves = sum(
        int(item.quantity) for item in items
        if item.category == ComponentCategory.VALVE and item.end_type == EndType.FLGD
    )

    valve_joints = flanged_valves * 2
    remaining_flanges = max(0, total_flanges - valve_joints)
    pipe_to_pipe_joints = remaining_flanges // 2
    total_joints = valve_joints + pipe_to_pipe_joints

    if total_joints == 0:
        return items

    flange_items = [i for i in items if i.category == ComponentCategory.FLANGE]
    valve_items = [i for i in items if i.category == ComponentCategory.VALVE]
    rep_size = flange_items[0].size_nps if flange_items else (valve_items[0].size_nps if valve_items else "6\"")
    rep_rating = flange_items[0].schedule_rating if flange_items else (valve_items[0].schedule_rating if valve_items else "CL150")

    gasket_item = next((i for i in items if i.category == ComponentCategory.GASKET), None)
    bolt_item = next((i for i in items if i.category == ComponentCategory.BOLT), None)

    if not gasket_item:
        items.append(MTOItem(
            item_no=0,
            category=ComponentCategory.GASKET,
            description="Gasket, Spiral Wound, SS316/Graphite Fill, ASME B16.20",
            size_nps=rep_size,
            schedule_rating=rep_rating,
            material_spec="SS316/Graphite",
            end_type=None,
            quantity=total_joints,
            unit=UnitType.EA,
            confidence=0.7,
            remarks="Derived: 1 per flanged joint",
        ))
    else:
        gasket_item.quantity = max(gasket_item.quantity, total_joints)
        if not gasket_item.remarks:
            gasket_item.remarks = "Derived/verified from flanged connections"

    if not bolt_item:
        items.append(MTOItem(
            item_no=0,
            category=ComponentCategory.BOLT,
            description="Stud Bolt with Two Hex Nuts, ASTM A193 Gr. B7 / A194 Gr. 2H",
            size_nps=rep_size,
            schedule_rating=rep_rating,
            material_spec="ASTM A193 B7 / A194 2H",
            end_type=None,
            quantity=total_joints,
            unit=UnitType.SET,
            confidence=0.7,
            remarks="Derived: 1 set per flanged joint",
        ))
    else:
        bolt_item.quantity = max(bolt_item.quantity, total_joints)
        if not bolt_item.remarks:
            bolt_item.remarks = "Derived/verified from flanged connections"

    return items


def _compute_summary(items: list[MTOItem], raw_summary: dict[str, Any] | None = None) -> MTOSummary:
    """Recompute summary totals from actual items."""
    total_pipe_length = sum(
        item.length_m or 0.0 for item in items if item.category == ComponentCategory.PIPE
    )
    fittings = sum(
        int(item.quantity) for item in items if item.category == ComponentCategory.FITTING
    )
    flanges = sum(
        int(item.quantity) for item in items if item.category == ComponentCategory.FLANGE
    )
    valves = sum(
        int(item.quantity) for item in items if item.category == ComponentCategory.VALVE
    )
    gaskets = sum(
        int(item.quantity) for item in items if item.category == ComponentCategory.GASKET
    )
    bolt_sets = sum(
        int(item.quantity) for item in items if item.category == ComponentCategory.BOLT
    )

    field_welds = 0
    for item in items:
        remarks = (item.remarks or "").upper()
        if "FIELD WELD" in remarks or "FW" in remarks:
            field_welds += int(item.quantity)

    if field_welds == 0 and raw_summary:
        field_welds = int(raw_summary.get("field_welds", 0))

    return MTOSummary(
        total_pipe_length_m=round(total_pipe_length, 2),
        fittings=fittings,
        flanges=flanges,
        valves=valves,
        gaskets=gaskets,
        bolt_sets=bolt_sets,
        field_welds=field_welds,
    )


# ==========================================
# Extraction Pipelines
# ==========================================

class BasePipeline(abc.ABC):
    """Abstract base class for MTO extraction pipelines."""

    @abc.abstractmethod
    async def extract(self, image_path: Path) -> MTOResult:
        """Extract MTO data from an isometric drawing image."""
        ...

    def _preprocess_image(self, image_path: Path) -> Image.Image:
        """Load and preprocess the image for API submission."""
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


class GeminiPipeline(BasePipeline):
    """Real extraction pipeline using Google Gemini Vision API."""

    def __init__(self, api_key: str) -> None:
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel("gemini-3.5-flash")
        logger.info("Gemini pipeline initialized with model: gemini-3.5-flash")

    async def extract(self, image_path: Path) -> MTOResult:
        logger.info(f"Starting Gemini extraction for: {image_path.name}")
        image = self._preprocess_image(image_path)

        # Build prompt incorporating structured JSON schema
        prompt = (
            EXTRACTION_PROMPT
            + "\n\nCRITICAL: You MUST return a single valid JSON object following this schema. Do NOT include markdown blocks. Just raw JSON.\n\n"
            + json.dumps(MTO_JSON_SCHEMA, indent=2)
        )

        try:
            # Call Gemini using structured JSON output configurations
            response = await self.model.generate_content_async(
                [prompt, image],
                generation_config=genai.GenerationConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                    max_output_tokens=8192,
                )
            )

            if not response.text:
                raise ValueError("Empty response from Gemini API")

            logger.info("Gemini API response received, parsing JSON...")
            raw_data = json.loads(response.text)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {e}")
            raise ValueError(f"Gemini returned invalid JSON: {e}") from e
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise

        return postprocess_mto(raw_data)


class OpenRouterPipeline(BasePipeline):
    """Extraction pipeline using OpenRouter API."""

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.model = "google/gemini-3.5-flash"
        self.url = "https://openrouter.ai/api/v1/chat/completions"
        logger.info(f"OpenRouter pipeline initialized with model: {self.model}")

    async def extract(self, image_path: Path) -> MTOResult:
        logger.info(f"Starting OpenRouter extraction for: {image_path.name}")
        image = self._preprocess_image(image_path)

        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")

        prompt = (
            EXTRACTION_PROMPT
            + "\n\nCRITICAL: You MUST return a single valid JSON object following this schema. Do NOT include markdown blocks. Just raw JSON.\n\n"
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

        return postprocess_mto(raw_data)


class MockPipeline(BasePipeline):
    """Mock pipeline that returns sample MTO data without calling any LLM."""

    async def extract(self, image_path: Path) -> MTOResult:
        logger.info("Using MOCK pipeline — no API key configured")
        await asyncio.sleep(1.5)

        return MTOResult(
            drawing_meta=DrawingMeta(
                drawing_no="XTPL/F 17",
                revision="0",
                line_number="loop-3",
                nps='2", 1.5", 12"',
                material_class="CS",
                service="CDU-III",
                design_pressure="N/A",
                design_temperature="N/A",
            ),
            items=[
                MTOItem(
                    item_no=1,
                    category=ComponentCategory.PIPE,
                    description="Seamless Carbon Steel Pipe, ASTM A106 Gr. B",
                    size_nps='12"',
                    schedule_rating="STD",
                    material_spec="ASTM A106 Gr. B",
                    end_type=EndType.BW,
                    quantity=12.5,
                    unit=UnitType.M,
                    length_m=12.5,
                    confidence=0.85,
                    remarks="Main header line",
                ),
                MTOItem(
                    item_no=2,
                    category=ComponentCategory.PIPE,
                    description="Seamless Carbon Steel Pipe, ASTM A106 Gr. B",
                    size_nps='2"',
                    schedule_rating="Sch 80",
                    material_spec="ASTM A106 Gr. B",
                    end_type=EndType.BW,
                    quantity=18.2,
                    unit=UnitType.M,
                    length_m=18.2,
                    confidence=0.85,
                    remarks="Branch and bypass lines",
                ),
                MTOItem(
                    item_no=3,
                    category=ComponentCategory.PIPE,
                    description="Seamless Carbon Steel Pipe, ASTM A106 Gr. B",
                    size_nps='1.5"',
                    schedule_rating="Sch 80",
                    material_spec="ASTM A106 Gr. B",
                    end_type=EndType.SW,
                    quantity=4.5,
                    unit=UnitType.M,
                    length_m=4.5,
                    confidence=0.8,
                    remarks="Small bore connections",
                ),
                MTOItem(
                    item_no=4,
                    category=ComponentCategory.FITTING,
                    description="90 Degree Elbow, BW, Long Radius",
                    size_nps='12"',
                    schedule_rating="STD",
                    material_spec="ASTM A234 Gr. WPB",
                    end_type=EndType.BW,
                    quantity=4,
                    unit=UnitType.EA,
                    confidence=0.9,
                    remarks="Header direction changes",
                ),
                MTOItem(
                    item_no=5,
                    category=ComponentCategory.FITTING,
                    description="90 Degree Elbow, BW, Long Radius",
                    size_nps='2"',
                    schedule_rating="Sch 80",
                    material_spec="ASTM A234 Gr. WPB",
                    end_type=EndType.BW,
                    quantity=8,
                    unit=UnitType.EA,
                    confidence=0.9,
                    remarks="Branch direction changes",
                ),
                MTOItem(
                    item_no=6,
                    category=ComponentCategory.FITTING,
                    description="Equal Tee, BW",
                    size_nps='2"',
                    schedule_rating="Sch 80",
                    material_spec="ASTM A234 Gr. WPB",
                    end_type=EndType.BW,
                    quantity=3,
                    unit=UnitType.EA,
                    confidence=0.85,
                    remarks="Branch connections",
                ),
                MTOItem(
                    item_no=7,
                    category=ComponentCategory.FITTING,
                    description="Reducing Tee, BW",
                    size_nps='12" x 2"',
                    schedule_rating="STD x Sch 80",
                    material_spec="ASTM A234 Gr. WPB",
                    end_type=EndType.BW,
                    quantity=2,
                    unit=UnitType.EA,
                    confidence=0.85,
                    remarks="Header to branch connections",
                ),
                MTOItem(
                    item_no=8,
                    category=ComponentCategory.VALVE,
                    description="Gate Valve, Flanged, Class 150, RF",
                    size_nps='2"',
                    schedule_rating="Class 150",
                    material_spec="ASTM A216 Gr. WCB",
                    end_type=EndType.FLGD,
                    quantity=6,
                    unit=UnitType.EA,
                    confidence=0.9,
                    remarks="Isolation valves on 2 inch lines",
                ),
                MTOItem(
                    item_no=9,
                    category=ComponentCategory.VALVE,
                    description="Globe Valve, Flanged, Class 150, RF",
                    size_nps='2"',
                    schedule_rating="Class 150",
                    material_spec="ASTM A216 Gr. WCB",
                    end_type=EndType.FLGD,
                    quantity=2,
                    unit=UnitType.EA,
                    confidence=0.85,
                    remarks="Control/bypass service",
                ),
                MTOItem(
                    item_no=10,
                    category=ComponentCategory.FLANGE,
                    description="Weld Neck Flange, Raised Face, Class 150",
                    size_nps='2"',
                    schedule_rating="Sch 80",
                    material_spec="ASTM A105",
                    end_type=EndType.FLGD,
                    quantity=16,
                    unit=UnitType.EA,
                    confidence=0.9,
                    remarks="Mating flanges for valves",
                ),
                MTOItem(
                    item_no=11,
                    category=ComponentCategory.GASKET,
                    description="Spiral Wound Gasket, Class 150, SS316L with Graphite Filler",
                    size_nps='2"',
                    schedule_rating="Class 150",
                    material_spec="SS316L/Graphite",
                    end_type=EndType.FLGD,
                    quantity=16,
                    unit=UnitType.EA,
                    confidence=0.9,
                    remarks="Flange connection sealing",
                ),
                MTOItem(
                    item_no=12,
                    category=ComponentCategory.BOLT,
                    description="Stud Bolt with Two Hex Nuts, ASTM A193 Gr. B7 / A194 Gr. 2H",
                    size_nps='5/8" x 3.1/2"',
                    schedule_rating="N/A",
                    material_spec="A193 B7 / A194 2H",
                    end_type=EndType.FLGD,
                    quantity=16,
                    unit=UnitType.SET,
                    confidence=0.85,
                    remarks="Sets for 2 inch Class 150 flanges",
                ),
            ],
            summary=MTOSummary(
                total_pipe_length_m=35.2,
                fittings=17,
                flanges=16,
                valves=8,
                gaskets=16,
                bolt_sets=16,
                field_welds=0,
            ),
        )


class FallbackPipeline(BasePipeline):
    """Pipeline that tries native Gemini first and falls back to OpenRouter on failure."""

    def __init__(self, gemini_key: str, openrouter_key: str) -> None:
        self.gemini_pipeline = GeminiPipeline(api_key=gemini_key)
        self.openrouter_pipeline = OpenRouterPipeline(api_key=openrouter_key)

    async def extract(self, image_path: Path) -> MTOResult:
        try:
            logger.info("Attempting extraction with native Gemini API...")
            return await self.gemini_pipeline.extract(image_path)
        except Exception as e:
            logger.warning(
                f"Native Gemini API failed: {e}. Falling back to OpenRouter pipeline..."
            )
            return await self.openrouter_pipeline.extract(image_path)


def get_pipeline(settings: Settings) -> BasePipeline:
    """Factory function to create the appropriate pipeline."""
    if settings.use_mock:
        return MockPipeline()

    gemini_key = settings.gemini_api_key.strip()
    openrouter_key = settings.openrouter_api_key.strip()

    if gemini_key and openrouter_key:
        logger.info("Configuring Fallback pipeline (native Gemini -> OpenRouter).")
        return FallbackPipeline(gemini_key=gemini_key, openrouter_key=openrouter_key)

    if gemini_key:
        return GeminiPipeline(api_key=gemini_key)

    return OpenRouterPipeline(api_key=openrouter_key)
