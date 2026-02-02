from pydantic import Field, BaseModel
from typing import Optional


class Truck(BaseModel):
    """Truck model for API requests and cache storage."""

    id: str = Field(description="Truck identifier")
    max_weight_lbs: int = Field(gt=0, description="Maximum weight capacity in pounds")
    max_volume_cuft: int = Field(
        gt=0, description="Maximum volume capacity in cubic feet"
    )


class TruckCreate(Truck):
    """Schema for creating a new truck."""
    pass


class TruckRead(Truck):
    """Schema for reading truck data."""
    pass


class TruckUpdate(BaseModel):
    """Schema for updating truck data."""

    max_weight_lbs: Optional[int] = Field(default=None, gt=0)
    max_volume_cuft: Optional[int] = Field(default=None, gt=0)
