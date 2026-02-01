# Models package - separated by domain concerns

# Core domain models
from .truck import Truck
from .order import Order

# API request/response models
from .optimization import OptimizationRequest, OptimizationResponse, ErrorResponse

__all__ = [
    "Truck",
    "Order", 
    "OptimizationRequest",
    "OptimizationResponse",
    "ErrorResponse"
]
