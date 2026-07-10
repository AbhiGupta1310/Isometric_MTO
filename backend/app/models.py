"""MTO and Job Pydantic models.

Defines the structures for the isometric-to-MTO extraction pipeline,
following piping industry conventions and API job tracking schemas.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# ==========================================
# MTO Models and Enums
# ==========================================

class ComponentCategory(str, Enum):
    """Piping component categories per industry standard MTO classification."""
    PIPE = "PIPE"
    FITTING = "FITTING"
    FLANGE = "FLANGE"
    VALVE = "VALVE"
    GASKET = "GASKET"
    BOLT = "BOLT"
    SUPPORT = "SUPPORT"


class EndType(str, Enum):
    """Pipe end connection types."""
    BW = "BW"       # Butt-Weld
    SW = "SW"       # Socket-Weld
    THD = "THD"     # Threaded
    FLGD = "FLGD"   # Flanged


class UnitType(str, Enum):
    """Quantity unit types for MTO items."""
    M = "M"         # Metres (for pipe length)
    EA = "EA"       # Each (fittings, flanges, valves, gaskets)
    SET = "SET"     # Set (bolt sets)
    NO = "NO"       # Number


class DrawingMeta(BaseModel):
    """Metadata extracted from the isometric drawing title block."""
    drawing_no: Optional[str] = Field(None, description="Drawing number identifier")
    revision: Optional[str] = Field(None, description="Revision number")
    line_number: Optional[str] = Field(
        None,
        description="Pipeline identifier, e.g. 6\"-P-1501-A1A-IH"
    )
    nps: Optional[str] = Field(None, description="Nominal Pipe Size in inches")
    material_class: Optional[str] = Field(None, description="Piping material class/spec")
    service: Optional[str] = Field(None, description="Service type (Process, Utility, etc.)")
    design_pressure: Optional[str] = Field(None, description="Design pressure")
    design_temperature: Optional[str] = Field(None, description="Design temperature")


class MTOItem(BaseModel):
    """A single line item in the Material Take-Off."""
    item_no: int = Field(..., description="Sequential item/piece mark number")
    category: ComponentCategory = Field(..., description="Component category")
    description: str = Field(..., description="Full engineering description")
    size_nps: str = Field(..., description="Nominal Pipe Size (inches), e.g. 6\" or 6\"x4\"")
    schedule_rating: Optional[str] = Field(
        None,
        description="Wall thickness schedule or pressure class, e.g. SCH 40, CL150"
    )
    material_spec: Optional[str] = Field(
        None,
        description="ASTM/ASME material grade, e.g. ASTM A106 Gr.B"
    )
    end_type: Optional[EndType] = Field(None, description="Connection type")
    quantity: float = Field(..., ge=0, description="Item quantity")
    unit: UnitType = Field(..., description="Unit of measure")
    length_m: Optional[float] = Field(
        None,
        ge=0,
        description="Total cut length in metres (pipes only)"
    )
    confidence: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="AI extraction confidence score (0.0 to 1.0)"
    )
    remarks: Optional[str] = Field("", description="Additional remarks")


class MTOSummary(BaseModel):
    """Aggregated summary of all MTO items."""
    total_pipe_length_m: float = Field(0.0, description="Total pipe length in metres")
    fittings: int = Field(0, description="Total fitting count")
    flanges: int = Field(0, description="Total flange count")
    valves: int = Field(0, description="Total valve count")
    gaskets: int = Field(0, description="Total gasket count")
    bolt_sets: int = Field(0, description="Total bolt set count")
    field_welds: int = Field(0, description="Field weld count")


class MTOResult(BaseModel):
    """Complete MTO extraction result including metadata, items, and summary."""
    drawing_meta: DrawingMeta = Field(default_factory=DrawingMeta)
    items: list[MTOItem] = Field(default_factory=list)
    summary: MTOSummary = Field(default_factory=MTOSummary)


# ==========================================
# Job Models and Store
# ==========================================

class JobStatus(str, Enum):
    """Processing status of an upload job."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Job(BaseModel):
    """Represents an upload processing job."""
    job_id: str = Field(..., description="Unique job identifier")
    status: JobStatus = Field(default=JobStatus.PENDING)
    filename: str = Field(..., description="Original uploaded filename")
    file_path: Optional[str] = Field(None, description="Server-side file path")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    result: Optional[MTOResult] = None
    error: Optional[str] = None
    is_mock: bool = Field(default=False, description="Whether mock pipeline was used")


class JobResponse(BaseModel):
    """API response for job status queries."""
    job_id: str
    status: JobStatus
    filename: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    result: Optional[MTOResult] = None
    error: Optional[str] = None
    is_mock: bool = False


# In-memory job store
job_store: dict[str, Job] = {}
