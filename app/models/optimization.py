from pydantic import Field, BaseModel
from typing import List, Optional
from .truck import Truck
from .order import Order


class ErrorResponse(BaseModel):
    """Error response model for API exceptions."""

    error: str
    details: Optional[str] = None


class OptimizationRequest(BaseModel):
    """Request model for load optimization API."""

    truck: Truck
    orders: List[Order]


class OptimizationResponse(BaseModel):
    """Response model for load optimization API."""

    truck_id: str

    selected_order_ids: List[str]

    total_payout_cents: int

    total_weight_lbs: int

    total_volume_cuft: int

    utilization_weight_percent: float

    utilization_volume_percent: float


class OptimizationResult(BaseModel):
    """Model for storing optimization results in cache."""

    id: Optional[str] = Field(default=None)

    truck_id: str

    selected_order_ids: List[str]

    total_payout_cents: int

    total_weight_lbs: int

    total_volume_cuft: int

    utilization_weight_percent: float

    utilization_volume_percent: float

    created_at: Optional[str] = Field(default=None)
