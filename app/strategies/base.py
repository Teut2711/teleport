from abc import ABC, abstractmethod
from typing import List, Dict, Tuple
from app.models import Truck, Order
from app.config import truck_settings


class OptimizationStrategy(ABC):
    def __init__(self, weight_config: Dict[str, float] = None):
        self.weight_config = weight_config or {
            "revenue_weight": truck_settings.revenue_weight,
            "weight_utilization_weight": truck_settings.weight_utilization_weight,
            "volume_utilization_weight": truck_settings.volume_utilization_weight
        }
    
    @abstractmethod
    def optimize(self, truck: Truck, orders: List[Order]) -> Tuple[List[str], int, int, int]:
        pass
    
    @abstractmethod
    def get_strategy_name(self) -> str:
        pass
    
    def _filter_compatible_orders(self, truck: Truck, orders: List[Order]) -> List[Order]:
        if not orders:
            return []
            
        compatible = []
        base_route = None
        hazmat_count = 0
        
        for order in orders:
            if truck_settings.require_same_route:
                if base_route is None:
                    base_route = (order.origin, order.destination)
                elif (order.origin, order.destination) != base_route:
                    continue
                
            if order.is_hazmat:
                if not truck_settings.allow_multiple_hazmat and hazmat_count >= truck_settings.max_hazmat_per_truck:
                    continue
                hazmat_count += 1
                
            if (order.weight_lbs > truck.max_weight_lbs or 
                order.volume_cuft > truck.max_volume_cuft):
                continue
                
            compatible.append(order)
            
        return compatible
    
    def _calculate_utilization_scores(self, truck: Truck, weight: int, volume: int) -> Dict[str, float]:
        weight_util = (weight / truck.max_weight_lbs) * 100.0 if truck.max_weight_lbs > 0 else 0.0
        volume_util = (volume / truck.max_volume_cuft) * 100.0 if truck.max_volume_cuft > 0 else 0.0
        
        return {
            "weight_utilization": weight_util,
            "volume_utilization": volume_util,
            "combined_utilization": (weight_util + volume_util) / 2.0
        }
    
    def _calculate_weighted_score(self, payout: int, weight: int, volume: int, truck: Truck) -> float:
        utilization_scores = self._calculate_utilization_scores(truck, weight, volume)
        
        score = (
            payout * self.weight_config["revenue_weight"] +
            utilization_scores["weight_utilization"] * self.weight_config["weight_utilization_weight"] * 1000 +
            utilization_scores["volume_utilization"] * self.weight_config["volume_utilization_weight"] * 1000
        )
        
        return score
