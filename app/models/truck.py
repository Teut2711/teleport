from sqlmodel import SQLModel, Field
from typing import Optional


class TruckBase(SQLModel):
    """Base truck model with common fields."""

    id: str = Field(primary_key=True)
    max_weight_lbs: int = Field(gt=0, description="Maximum weight capacity in pounds")
    max_volume_cuft: int = Field(
        gt=0, description="Maximum volume capacity in cubic feet"
    )


class Truck(TruckBase, table=True):
    """Truck model for database storage."""

    __tablename__ = "trucks"


class TruckCreate(TruckBase):
    """Schema for creating a new truck."""

    pass


class TruckRead(TruckBase):
    """Schema for reading truck data."""

    pass


class TruckUpdate(SQLModel):
    """Schema for updating truck data."""

    max_weight_lbs: Optional[int] = Field(default=None, gt=0)
    max_volume_cuft: Optional[int] = Field(default=None, gt=0)
