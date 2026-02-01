from typing import List, Tuple
from app.strategies.base import OptimizationStrategy
from app.models import Truck, Order


class RecursiveBacktrackingStrategy(OptimizationStrategy):
    def __init__(self, weight_config: dict = None):
        super().__init__(weight_config)
        self.best_solution = None
        self.best_score = -1
    
    def get_strategy_name(self) -> str:
        return "Recursive Backtracking with Pruning"
    
    def optimize(self, truck: Truck, orders: List[Order]) -> Tuple[List[str], int, int, int]:
        compatible_orders = self._filter_compatible_orders(truck, orders)
        
        if not compatible_orders:
            return [], 0, 0, 0
        
        self.best_solution = {
            "selected_ids": [],
            "total_payout": 0,
            "total_weight": 0,
            "total_volume": 0
        }
        self.best_score = -1
        
        self._backtrack(
            truck, compatible_orders, 0, 
            [], 0, 0, 0
        )
        
        return (
            self.best_solution["selected_ids"],
            self.best_solution["total_payout"],
            self.best_solution["total_weight"],
            self.best_solution["total_volume"]
        )
    
    def _backtrack(
        self, 
        truck: Truck, 
        orders: List[Order], 
        index: int,
        selected_ids: List[str], 
        total_payout: int, 
        total_weight: int, 
        total_volume: int
    ):
        if index == len(orders):
            if self.weight_config["revenue_weight"] == 1.0 and \
               self.weight_config["weight_utilization_weight"] == 0.0 and \
               self.weight_config["volume_utilization_weight"] == 0.0:
                score = total_payout
            else:
                score = self._calculate_weighted_score(
                    total_payout, total_weight, total_volume, truck
                )
            
            if score > self.best_score:
                self.best_score = score
                self.best_solution = {
                    "selected_ids": selected_ids.copy(),
                    "total_payout": total_payout,
                    "total_weight": total_weight,
                    "total_volume": total_volume
                }
            return
        
        order = orders[index]
        
        remaining_capacity_weight = truck.max_weight_lbs - total_weight
        remaining_capacity_volume = truck.max_volume_cuft - total_volume
        
        max_possible_payout = total_payout
        for i in range(index, len(orders)):
            if (orders[i].weight_lbs <= remaining_capacity_weight and 
                orders[i].volume_cuft <= remaining_capacity_volume):
                max_possible_payout += orders[i].payout_cents
        
        if self.weight_config["revenue_weight"] == 1.0 and \
           self.weight_config["weight_utilization_weight"] == 0.0 and \
           self.weight_config["volume_utilization_weight"] == 0.0:
            theoretical_max_score = max_possible_payout
        else:
            theoretical_max_score = self._calculate_weighted_score(
                max_possible_payout, 
                truck.max_weight_lbs, 
                truck.max_volume_cuft, 
                truck
            )
        
        if theoretical_max_score <= self.best_score:
            return
        
        if (order.weight_lbs <= remaining_capacity_weight and 
            order.volume_cuft <= remaining_capacity_volume):
            
            selected_ids.append(order.id)
            self._backtrack(
                truck, orders, index + 1,
                selected_ids, 
                total_payout + order.payout_cents,
                total_weight + order.weight_lbs,
                total_volume + order.volume_cuft
            )
            selected_ids.pop()
        
        self._backtrack(
            truck, orders, index + 1,
            selected_ids, total_payout, total_weight, total_volume
        )
