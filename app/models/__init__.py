# Models package - pure Pydantic models for cache-only architecture

# Core domain models
from .truck import Truck, TruckCreate, TruckRead, TruckUpdate
from .order import Order, OrderCreate, OrderRead, OrderUpdate

# API request/response models
from .optimization import OptimizationRequest, OptimizationResponse, ErrorResponse, OptimizationResult

__all__ = [
    "Truck",
    "TruckCreate",
    "TruckRead", 
    "TruckUpdate",
    "Order",
    "OrderCreate",
    "OrderRead",
    "OrderUpdate",
    "OptimizationRequest",
    "OptimizationResponse",
    "ErrorResponse",
    "OptimizationResult"
]
