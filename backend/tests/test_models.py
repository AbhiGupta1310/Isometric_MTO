import pytest
from pydantic import ValidationError
from app.models.mto import (
    ComponentCategory,
    DrawingMeta,
    EndType,
    MTOItem,
    MTOResult,
    MTOSummary,
    UnitType,
)

def test_mto_item_valid():
    item = MTOItem(
        item_no=1,
        category=ComponentCategory.PIPE,
        description="Pipe",
        size_nps="2\"",
        quantity=10.5,
        unit=UnitType.M,
        length_m=10.5,
        confidence=0.8
    )
    assert item.item_no == 1
    assert item.unit == "M"

def test_mto_item_invalid_confidence():
    with pytest.raises(ValidationError):
        MTOItem(
            item_no=1,
            category=ComponentCategory.PIPE,
            description="Pipe",
            size_nps="2\"",
            quantity=10.5,
            unit=UnitType.M,
            confidence=1.5  # Invalid, must be <= 1.0
        )

def test_mto_item_invalid_unit():
    with pytest.raises(ValidationError):
        MTOItem(
            item_no=1,
            category=ComponentCategory.PIPE,
            description="Pipe",
            size_nps="2\"",
            quantity=10.5,
            unit="INVALID"  # Not in UnitType enum
        )

def test_mto_summary():
    summary = MTOSummary(
        total_pipe_length_m=100.5,
        fittings=10,
        flanges=4
    )
    assert summary.total_pipe_length_m == 100.5
    assert summary.valves == 0  # Default value
