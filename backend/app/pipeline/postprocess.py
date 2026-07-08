"""Post-processing and validation for MTO extraction results.

Handles:
  - Pydantic validation of raw LLM output
  - Unit normalization (NPS in inches, length in metres)
  - Derivation of gaskets and bolt sets from flanged joints
  - Summary recomputation (never trust LLM math)
  - Sequential item re-numbering
"""

import logging
from typing import Any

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


def postprocess_mto(raw_data: dict[str, Any]) -> MTOResult:
    """Validate, normalize, and enrich raw MTO data from the LLM.

    Args:
        raw_data: Raw JSON dict from the LLM response.

    Returns:
        Validated and enriched MTOResult.
    """
    # Step 1: Parse drawing metadata
    meta_data = raw_data.get("drawing_meta", {})
    drawing_meta = _parse_drawing_meta(meta_data)

    # Step 2: Parse and validate items
    raw_items = raw_data.get("items", [])
    items = _parse_items(raw_items)

    # Step 3: Derive gaskets and bolt sets if missing
    items = _derive_joint_consumables(items)

    # Step 4: Re-number items sequentially
    for idx, item in enumerate(items, start=1):
        item.item_no = idx

    # Step 5: Recompute summary from actual items (don't trust LLM math)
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
            # Normalize category
            category = raw.get("category", "").upper().strip()
            if category not in [c.value for c in ComponentCategory]:
                logger.warning(f"Unknown category '{category}' in item {i+1}, skipping.")
                continue

            # Normalize unit
            unit = raw.get("unit", "EA").upper().strip()
            if unit not in [u.value for u in UnitType]:
                # Default: M for pipe, EA for others, SET for bolts
                if category == "PIPE":
                    unit = "M"
                elif category == "BOLT":
                    unit = "SET"
                else:
                    unit = "EA"

            # Normalize end_type
            end_type = raw.get("end_type")
            if end_type and isinstance(end_type, str):
                end_type = end_type.upper().strip()
                if end_type not in [e.value for e in EndType]:
                    end_type = None

            # Build the item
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
    """Derive gasket and bolt set entries from flanged joints.

    Convention: 1 gasket + 1 bolt set per flanged joint.
    Flanged joints can be derived from:
      - Flange pairs (total flanges / 2)
      - Flanged valve connections (2 flanged joints per flanged valve)
    """
    total_flanges = sum(
        int(item.quantity) for item in items if item.category == ComponentCategory.FLANGE
    )
    flanged_valves = sum(
        int(item.quantity) for item in items
        if item.category == ComponentCategory.VALVE and item.end_type == EndType.FLGD
    )

    # Calculate flanged joints:
    # Each flanged valve creates 2 joints (one per side, mating with pipe flanges).
    # Remaining pipe flanges (not mating with valves) pair with each other.
    valve_joints = flanged_valves * 2
    remaining_flanges = max(0, total_flanges - valve_joints)
    pipe_to_pipe_joints = remaining_flanges // 2
    total_joints = valve_joints + pipe_to_pipe_joints

    if total_joints == 0:
        return items

    # Find representative size and rating
    flange_items = [i for i in items if i.category == ComponentCategory.FLANGE]
    valve_items = [i for i in items if i.category == ComponentCategory.VALVE]
    rep_size = flange_items[0].size_nps if flange_items else (valve_items[0].size_nps if valve_items else "6\"")
    rep_rating = flange_items[0].schedule_rating if flange_items else (valve_items[0].schedule_rating if valve_items else "CL150")

    # Locate existing gaskets / bolts in the list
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
            description="Stud Bolt Set, ASTM A193 Gr.B7 / A194 Gr.2H",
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
    """Recompute summary totals from actual items. Never trust the LLM's math.

    Field welds are derived from item remarks mentioning 'field weld' or 'FW',
    with the LLM's raw summary field_welds count used as a fallback.
    """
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

    # Derive field welds from item remarks (look for "field weld" or "FW")
    field_welds = 0
    for item in items:
        remarks = (item.remarks or "").upper()
        if "FIELD WELD" in remarks or "FW" in remarks:
            field_welds += int(item.quantity)

    # Fallback: use LLM's raw summary if it reported field welds and we found none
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
