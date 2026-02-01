from fastapi import APIRouter, HTTPException, Depends
from app.models import OptimizationRequest, OptimizationResponse
from app.cache.cache_service import OptimizationCacheService
from app.strategies.factory import StrategyFactory
from app.dependencies import get_cache_manager
from app.config import truck_settings

router = APIRouter(prefix="/load-optimizer", tags=["load-optimizer"])


@router.post("/optimize", response_model=OptimizationResponse)
async def optimize_load(request: OptimizationRequest, cache_manager: OptimizationCacheService = Depends(get_cache_manager)):
    """
    Optimize truck load by selecting the best combination of orders.
    
    This endpoint uses dynamic programming with bitmask to find the optimal
    combination of orders that maximizes revenue while respecting truck constraints.
    """
    try:
        cached_result = cache_manager.get_cached_optimization_result(request.truck, request.orders)
        if cached_result:
            return OptimizationResponse(**cached_result)
        
        if not request.orders:
            return OptimizationResponse(
                truck_id=request.truck.id,
                selected_order_ids=[],
                total_payout_cents=0,
                total_weight_lbs=0,
                total_volume_cuft=0,
                utilization_weight_percent=0.0,
                utilization_volume_percent=0.0
            )
        
        strategy = StrategyFactory.create_strategy(truck_settings.default_strategy)
        result = strategy.optimize(request.truck, request.orders)
        
        cache_manager.cache_optimization_result(request.truck, request.orders, result.dict())
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")
