import io
import time

from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# Force the MTO service to use MockPipeline for isolated endpoint testing
from app.services import mto_service
from app.pipeline import MockPipeline
mto_service.pipeline = MockPipeline()


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] == "healthy"


def test_mto_not_found():
    response = client.get("/api/mto/invalid_job_id")
    assert response.status_code == 404


def test_excel_not_found():
    response = client.get("/api/mto/invalid_job_id/excel")
    assert response.status_code == 404


def test_upload_no_file():
    response = client.post("/api/upload")
    assert response.status_code == 422


def _create_test_png() -> bytes:
    """Create a minimal valid PNG image in memory."""
    img = Image.new("RGB", (100, 100), color=(255, 255, 255))
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer.read()


def test_upload_happy_path_with_mock_pipeline():
    """Upload a valid PNG and verify the mock pipeline returns a complete MTO."""
    png_bytes = _create_test_png()

    # Step 1: Upload
    response = client.post(
        "/api/upload",
        files={"file": ("test_isometric.png", png_bytes, "image/png")},
    )
    assert response.status_code == 200
    upload_data = response.json()
    assert "job_id" in upload_data
    assert upload_data["status"] in ("pending", "processing", "completed")
    job_id = upload_data["job_id"]

    # Step 2: Poll for results (mock pipeline has a 1.5s delay)
    for _ in range(10):
        result = client.get(f"/api/mto/{job_id}")
        assert result.status_code == 200
        result_data = result.json()
        if result_data["status"] == "completed":
            break
        time.sleep(0.5)

    assert result_data["status"] == "completed"
    assert result_data["result"] is not None

    # Step 3: Verify MTO structure
    mto = result_data["result"]
    assert "drawing_meta" in mto
    assert "items" in mto
    assert "summary" in mto
    assert len(mto["items"]) > 0

    # Verify items have required fields
    first_item = mto["items"][0]
    assert "item_no" in first_item
    assert "category" in first_item
    assert "description" in first_item
    assert "size_nps" in first_item
    assert "quantity" in first_item
    assert "unit" in first_item

    # Verify summary has expected keys
    summary = mto["summary"]
    assert "total_pipe_length_m" in summary
    assert "fittings" in summary
    assert "flanges" in summary
    assert "valves" in summary
    assert "gaskets" in summary
    assert "bolt_sets" in summary
    assert "field_welds" in summary
    assert summary["total_pipe_length_m"] > 0


def test_csv_export_happy_path():
    """Upload, wait for completion, then download CSV and verify format."""
    png_bytes = _create_test_png()

    # Upload and wait
    upload_resp = client.post(
        "/api/upload",
        files={"file": ("test.png", png_bytes, "image/png")},
    )
    job_id = upload_resp.json()["job_id"]

    for _ in range(20):
        result = client.get(f"/api/mto/{job_id}")
        assert result.status_code == 200
        if result.json()["status"] == "completed":
            break
        time.sleep(0.5)

    assert result.json()["status"] == "completed"

    # Download CSV
    csv_resp = client.get(f"/api/mto/{job_id}/csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]

    csv_text = csv_resp.text
    lines = csv_text.strip().split("\n")
    assert len(lines) > 1  # Header + at least 1 data row
    assert "item_no" in lines[0]  # Header present

