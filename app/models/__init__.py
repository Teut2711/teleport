# Models package - separated by domain concerns

# Core domain models
from .truck import Truck
from .order import Order, OrderBase, OrderCreate, OrderRead

# API request/response models
from .optimization import OptimizationRequest, OptimizationResponse, ErrorResponse

__all__ = [
    "Truck",
    "Order",
    "OrderBase",
    "OrderCreate",
    "OrderRead",
    "OptimizationRequest",
    "OptimizationResponse",
    "ErrorResponse",
]
