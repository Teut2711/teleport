from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import date
from app.config import truck_settings


class Truck(BaseModel):
    id: str = Field(..., description="Truck identifier")
    max_weight_lbs: int = Field(default=truck_settings.default_max_weight_lbs, gt=0, description="Maximum weight capacity in pounds")
    max_volume_cuft: int = Field(default=truck_settings.default_max_volume_cuft, gt=0, description="Maximum volume capacity in cubic feet")


class Order(BaseModel):
    id: str = Field(..., description="Order identifier")
    payout_cents: int = Field(..., ge=0, description="Payout to carrier in cents")
    weight_lbs: int = Field(..., gt=0, description="Order weight in pounds")
    volume_cuft: int = Field(..., gt=0, description="Order volume in cubic feet")
    origin: str = Field(..., description="Origin city")
    destination: str = Field(..., description="Destination city")
    pickup_date: date = Field(..., description="Pickup date")
    delivery_date: date = Field(..., description="Delivery date")
    is_hazmat: bool = Field(default=False, description="Whether order contains hazardous materials")


class OptimizationRequest(BaseModel):
    truck: Truck
    orders: List[Order] = Field(..., max_length=truck_settings.max_orders_per_truck, description=f"List of available orders (max {truck_settings.max_orders_per_truck})")
    strategy: str = Field(default=truck_settings.default_strategy, description="Optimization strategy to use")
    weight_config: Dict[str, float] = Field(default=None, description="Weight configuration for multi-objective optimization")


class OptimizationResponse(BaseModel):
    truck_id: str
    selected_order_ids: List[str]
    total_payout_cents: int
    total_weight_lbs: int
    total_volume_cuft: int
    utilization_weight_percent: float
    utilization_volume_percent: float


class ErrorResponse(BaseModel):
    error: str
    details: Optional[str] = None
