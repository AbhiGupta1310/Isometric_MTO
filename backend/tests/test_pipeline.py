import pytest
from app.pipeline.postprocess import postprocess_mto
from app.models.mto import ComponentCategory, EndType, UnitType

def test_postprocess_derives_gaskets_and_bolts():
    raw_data = {
        "drawing_meta": {},
        "items": [
            {
                "item_no": 1,
                "category": "FLANGE",
                "description": "Weld Neck Flange",
                "size_nps": "2\"",
                "quantity": 2,
                "unit": "EA",
                "end_type": "FLGD"
            }
        ],
        "summary": {}
    }
    
    result = postprocess_mto(raw_data)
    
    # Check that items were added (gasket and bolt)
    assert len(result.items) == 3
    
    categories = [item.category for item in result.items]
    assert ComponentCategory.GASKET in categories
    assert ComponentCategory.BOLT in categories
    
    # 2 flanges = 1 pair = 1 gasket, 1 bolt set
    gasket = next(i for i in result.items if i.category == ComponentCategory.GASKET)
    assert gasket.quantity == 1
    
    bolt = next(i for i in result.items if i.category == ComponentCategory.BOLT)
    assert bolt.quantity == 1

def test_postprocess_summary_recalculation():
    raw_data = {
        "drawing_meta": {},
        "items": [
            {
                "item_no": 1,
                "category": "PIPE",
                "description": "Pipe A",
                "size_nps": "2\"",
                "quantity": 5.5,
                "unit": "M",
                "length_m": 5.5
            },
            {
                "item_no": 2,
                "category": "PIPE",
                "description": "Pipe B",
                "size_nps": "2\"",
                "quantity": 4.5,
                "unit": "M",
                "length_m": 4.5
            }
        ],
        "summary": {}
    }
    
    result = postprocess_mto(raw_data)
    
    assert result.summary.total_pipe_length_m == 10.0


from unittest.mock import AsyncMock
from pathlib import Path
from app.pipeline.base import FallbackPipeline
from app.models.mto import MTOResult

@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest.mark.anyio
async def test_fallback_pipeline_success_first_try():
    fallback = FallbackPipeline(gemini_key="test_g", openrouter_key="test_o")
    
    mock_result = MTOResult()
    fallback.gemini_pipeline.extract = AsyncMock(return_value=mock_result)
    fallback.openrouter_pipeline.extract = AsyncMock()
    
    res = await fallback.extract(Path("dummy.png"))
    assert res == mock_result
    fallback.gemini_pipeline.extract.assert_called_once()
    fallback.openrouter_pipeline.extract.assert_not_called()

@pytest.mark.anyio
async def test_fallback_pipeline_fallback_on_failure():
    fallback = FallbackPipeline(gemini_key="test_g", openrouter_key="test_o")
    
    mock_result = MTOResult()
    fallback.gemini_pipeline.extract = AsyncMock(side_effect=Exception("API Error"))
    fallback.openrouter_pipeline.extract = AsyncMock(return_value=mock_result)
    
    res = await fallback.extract(Path("dummy.png"))
    assert res == mock_result
    fallback.gemini_pipeline.extract.assert_called_once()
    fallback.openrouter_pipeline.extract.assert_called_once()
