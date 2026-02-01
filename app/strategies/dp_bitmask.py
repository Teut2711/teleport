from typing import List, Tuple
from app.strategies.base import OptimizationStrategy
from app.models import Truck, Order


class DPBitmaskStrategy(OptimizationStrategy):
    def __init__(self, weight_config: dict = None):
        super().__init__(weight_config)
    
    def get_strategy_name(self) -> str:
        return "Dynamic Programming with Bitmask"
    
    def optimize(self, truck: Truck, orders: List[Order]) -> Tuple[List[str], int, int, int]:
        compatible_orders = self._filter_compatible_orders(truck, orders)
        n = len(compatible_orders)
        
        if n == 0:
            return [], 0, 0, 0
        
        dp = {}
        dp[0] = (0, 0, 0)
        
        for mask in range(1, 1 << n):
            max_payout = -1
            best_weight = 0
            best_volume = 0
            
            for i in range(n):
                if mask & (1 << i):
                    prev_mask = mask ^ (1 << i)
                    if prev_mask in dp:
                        prev_payout, prev_weight, prev_volume = dp[prev_mask]
                        order = compatible_orders[i]
                        
                        new_weight = prev_weight + order.weight_lbs
                        new_volume = prev_volume + order.volume_cuft
                        
                        if (new_weight <= truck.max_weight_lbs and 
                            new_volume <= truck.max_volume_cuft):
                            new_payout = prev_payout + order.payout_cents
                            
                            if self.weight_config["revenue_weight"] == 1.0 and \
                               self.weight_config["weight_utilization_weight"] == 0.0 and \
                               self.weight_config["volume_utilization_weight"] == 0.0:
                                if new_payout > max_payout:
                                    max_payout = new_payout
                                    best_weight = new_weight
                                    best_volume = new_volume
                            else:
                                score = self._calculate_weighted_score(
                                    new_payout, new_weight, new_volume, truck
                                )
                                if score > max_payout:
                                    max_payout = score
                                    best_weight = new_weight
                                    best_volume = new_volume
            
            if max_payout >= 0:
                dp[mask] = (max_payout, best_weight, best_volume)
        
        best_mask = 0
        best_score = -1
        best_weight = 0
        best_volume = 0
        
        for mask, (score, weight, volume) in dp.items():
            if score > best_score:
                best_score = score
                best_weight = weight
                best_volume = volume
                best_mask = mask
        
        selected_indices = [i for i in range(n) if best_mask & (1 << i)]
        selected_order_ids = [compatible_orders[i].id for i in selected_indices]
        
        if self.weight_config["revenue_weight"] == 1.0 and \
           self.weight_config["weight_utilization_weight"] == 0.0 and \
           self.weight_config["volume_utilization_weight"] == 0.0:
            actual_payout = best_score
        else:
            actual_payout = sum(
                compatible_orders[i].payout_cents 
                for i in selected_indices
            )
        
        return selected_order_ids, actual_payout, best_weight, best_volume
