from typing import List, Tuple
from app.models import Truck, Order


class LoadOptimizer:
    """
    Dynamic programming solution for the optimal truck load planning problem.
    Uses bitmask DP to efficiently explore all combinations (2^n where n <= 22).
    """
    
    def __init__(self, truck: Truck, orders: List[Order]):
        self.truck = truck
        self.orders = orders
        self.n = len(orders)
        
        self.compatible_orders = self._filter_compatible_orders()
        self.n_compatible = len(self.compatible_orders)
        
        self.dp = {}
        
    def _filter_compatible_orders(self) -> List[Order]:
        if not self.orders:
            return []
            
        compatible = []
        base_route = None
        has_hazmat = False
        
        for order in self.orders:
            if base_route is None:
                base_route = (order.origin, order.destination)
            elif (order.origin, order.destination) != base_route:
                continue
                
            if order.is_hazmat:
                if has_hazmat:
                    continue
                has_hazmat = True
                
            compatible.append(order)
            
        return compatible
    
    def _is_feasible(self, weight: int, volume: int) -> bool:
        return weight <= self.truck.max_weight_lbs and volume <= self.truck.max_volume_cuft
    
    def _get_order_indices(self, mask: int) -> List[int]:
        indices = []
        for i in range(self.n_compatible):
            if mask & (1 << i):
                indices.append(i)
        return indices
    
    def optimize(self) -> Tuple[List[str], int, int, int]:
        if self.n_compatible == 0:
            return [], 0, 0, 0
            
        self.dp[0] = (0, 0, 0)
        
        for mask in range(1, 1 << self.n_compatible):
            max_payout = -1
            best_weight = 0
            best_volume = 0
            
            for i in range(self.n_compatible):
                if mask & (1 << i):
                    prev_mask = mask ^ (1 << i)
                    if prev_mask in self.dp:
                        prev_payout, prev_weight, prev_volume = self.dp[prev_mask]
                        order = self.compatible_orders[i]
                        
                        new_weight = prev_weight + order.weight_lbs
                        new_volume = prev_volume + order.volume_cuft
                        
                        if self._is_feasible(new_weight, new_volume):
                            new_payout = prev_payout + order.payout_cents
                            if new_payout > max_payout:
                                max_payout = new_payout
                                best_weight = new_weight
                                best_volume = new_volume
            
            if max_payout >= 0:
                self.dp[mask] = (max_payout, best_weight, best_volume)
        
        best_mask = 0
        best_payout = 0
        best_weight = 0
        best_volume = 0
        
        for mask, (payout, weight, volume) in self.dp.items():
            if payout > best_payout:
                best_payout = payout
                best_weight = weight
                best_volume = volume
                best_mask = mask
        
        selected_indices = self._get_order_indices(best_mask)
        selected_order_ids = [self.compatible_orders[i].id for i in selected_indices]
        
        return selected_order_ids, best_payout, best_weight, best_volume
