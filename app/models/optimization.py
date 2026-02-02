from pydantic import Field, BaseModel, field_validator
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

    @field_validator('orders')
    def validate_max_orders(cls, orders):
        """Validate that the number of orders does not exceed the maximum limit."""
        max_orders = 22
        if len(orders) > max_orders:
            raise ValueError(f'Maximum {max_orders} orders allowed per request, got {len(orders)}')
        return orders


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
