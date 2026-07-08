"""Mock pipeline for running the application without an API key.

Returns a realistic, domain-correct sample MTO that demonstrates the full
data model and follows piping industry conventions. Evaluators can run
the entire application end-to-end using this mock data.
"""

import asyncio
import logging
from pathlib import Path

from .base import BasePipeline
from ..models.mto import (
    ComponentCategory,
    DrawingMeta,
    EndType,
    MTOItem,
    MTOResult,
    MTOSummary,
    UnitType,
)

logger = logging.getLogger(__name__)


class MockPipeline(BasePipeline):
    """Mock pipeline that returns sample MTO data without calling any LLM."""

    async def extract(self, image_path: Path) -> MTOResult:
        """Return a realistic mock MTO result.

        Simulates processing delay to mimic real pipeline behavior.
        """
        logger.info("Using MOCK pipeline — no API key configured")

        # Simulate processing time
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
