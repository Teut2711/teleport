from sqlmodel import SQLModel, Field
from datetime import date
from typing import Optional


class OrderBase(SQLModel, table=False):
    """Base order model with common fields."""

    id: str = Field(primary_key=True)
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


class Order(OrderBase, table=True):
    """Order model for database storage."""

    __tablename__ = "orders"


class OrderCreate(OrderBase):
    """Schema for creating a new order."""

    pass


class OrderRead(OrderBase):
    """Schema for reading order data."""

    pass


class OrderUpdate(SQLModel):
    """Schema for updating order data."""

    payout_cents: Optional[int] = Field(default=None, ge=0)
    weight_lbs: Optional[int] = Field(default=None, gt=0)
    volume_cuft: Optional[int] = Field(default=None, gt=0)
    origin: Optional[str] = Field(default=None, min_length=1)
    destination: Optional[str] = Field(default=None, min_length=1)
    pickup_date: Optional[date] = Field(default=None)
    delivery_date: Optional[date] = Field(default=None)
    is_hazmat: Optional[bool] = Field(default=None)
