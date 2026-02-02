from pydantic import Field, BaseModel
from typing import Optional
from datetime import date


class Order(BaseModel):
    """Order model for API requests and cache storage."""

    id: str = Field(description="Order identifier")
    payout_cents: int = Field(ge=0, description="Payout in cents")
    weight_lbs: int = Field(gt=0, description="Weight in pounds")
    volume_cuft: int = Field(gt=0, description="Volume in cubic feet")
    origin: str = Field(min_length=1, description="Origin city")
    destination: str = Field(min_length=1, description="Destination city")
    pickup_date: date = Field(description="Pickup date")
    delivery_date: date = Field(description="Delivery date")
    is_hazmat: bool = Field(
        default=False, description="Whether the order contains hazardous materials"
    )


class OrderCreate(Order):
    """Schema for creating a new order."""
    pass


class OrderRead(Order):
    """Schema for reading order data."""
    pass


class OrderUpdate(BaseModel):
    """Schema for updating order data."""

    payout_cents: Optional[int] = Field(default=None, ge=0)
    weight_lbs: Optional[int] = Field(default=None, gt=0)
    volume_cuft: Optional[int] = Field(default=None, gt=0)
    origin: Optional[str] = Field(default=None, min_length=1)
    destination: Optional[str] = Field(default=None, min_length=1)
    pickup_date: Optional[date] = Field(default=None)
    delivery_date: Optional[date] = Field(default=None)
    is_hazmat: Optional[bool] = Field(default=None)
