from sqlmodel import SQLModel, Field
from typing import List, Optional
from .truck import Truck
from .order import Order


class ErrorResponse(SQLModel):
    """Error response model for API exceptions."""
    
    error: str
    details: Optional[str] = None


class OptimizationRequest(SQLModel):
    """Request model for load optimization API."""
    
    truck: Truck
    orders: List[Order] = Field(max_length=22, description="List of orders to optimize (max 22 orders)")


class OptimizationResponse(SQLModel):
    """Response model for load optimization API."""
    
    truck_id: str
    selected_order_ids: List[str]
    total_payout_cents: int
    total_weight_lbs: int
    total_volume_cuft: int
    utilization_weight_percent: float
    utilization_volume_percent: float


class OptimizationResult(SQLModel, table=True):
    """Database model for storing optimization results."""
    
    id: Optional[int] = Field(default=None, primary_key=True)
    truck_id: str
    selected_order_ids: str  # JSON string of selected order IDs
    total_payout_cents: int
    total_weight_lbs: int
    total_volume_cuft: int
    utilization_weight_percent: float
    utilization_volume_percent: float
    created_at: Optional[str] = Field(default=None)
    
    __tablename__ = "optimization_results"
