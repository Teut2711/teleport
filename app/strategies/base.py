from abc import ABC, abstractmethod
from typing import List, Tuple
from app.models import Truck, Order


class OptimizationStrategy(ABC):
    
    @abstractmethod
    def optimize(self, truck: Truck, orders: List[Order]) -> Tuple[List[str], int, int, int]:
        pass
    
    @abstractmethod
    def get_strategy_name(self) -> str:
        pass
    
    def prefilter_orders(self, truck: Truck, orders: List[Order]) -> List[Order]:
        """Filter orders that fit individually in truck"""
        out = []
        for o in orders:
            if o.weight_lbs > truck.max_weight_lbs:
                continue
            if o.volume_cuft > truck.max_volume_cuft:
                continue
            out.append(o)
        return out
    
    def route_compatible(self, a: Order, b: Order) -> bool:
        """Check if two orders have compatible routes"""
        return a.origin == b.origin and a.destination == b.destination
    
    def time_compatible(self, a: Order, b: Order) -> bool:
        """Check if two orders have compatible time windows"""
        latest_pickup = max(a.pickup_date, b.pickup_date)
        earliest_delivery = min(a.delivery_date, b.delivery_date)
        return latest_pickup <= earliest_delivery
    
    def hazmat_compatible(self, a: Order, b: Order) -> bool:
        """Check if two orders have compatible hazmat status"""
        return not (a.is_hazmat and not b.is_hazmat or
                    b.is_hazmat and not a.is_hazmat)
    
    def build_conflict_masks(self, orders: List[Order]) -> List[int]:
        """Build conflict masks for order incompatibility"""
        n = len(orders)
        conflict = [0] * n

        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                if (
                    not self.route_compatible(orders[i], orders[j]) or
                    not self.time_compatible(orders[i], orders[j]) or
                    not self.hazmat_compatible(orders[i], orders[j])
                ):
                    conflict[i] |= 1 << j
        return conflict