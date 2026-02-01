from typing import List, Tuple, Dict
from app.strategies.base import OptimizationStrategy
from app.models import Truck, Order


class ParetoOptimalStrategy(OptimizationStrategy):
    def __init__(self, weight_config: dict = None):
        super().__init__(weight_config)
    
    def get_strategy_name(self) -> str:
        return "Pareto-Optimal Solutions"
    
    def optimize(self, truck: Truck, orders: List[Order]) -> Tuple[List[str], int, int, int]:
        compatible_orders = self._filter_compatible_orders(truck, orders)
        n = len(compatible_orders)
        
        if n == 0:
            return [], 0, 0, 0
        
        all_solutions = self._find_all_feasible_solutions(truck, compatible_orders)
        pareto_solutions = self._find_pareto_optimal(all_solutions, truck)
        
        if not pareto_solutions:
            return [], 0, 0, 0
        
        best_solution = self._select_best_from_pareto(pareto_solutions, truck)
        
        return (
            best_solution["selected_ids"],
            best_solution["total_payout"],
            best_solution["total_weight"],
            best_solution["total_volume"]
        )
    
    def get_all_pareto_solutions(self, truck: Truck, orders: List[Order]) -> List[Dict]:
        compatible_orders = self._filter_compatible_orders(truck, orders)
        n = len(compatible_orders)
        
        if n == 0:
            return []
        
        all_solutions = self._find_all_feasible_solutions(truck, compatible_orders)
        return self._find_pareto_optimal(all_solutions, truck)
    
    def _find_all_feasible_solutions(self, truck: Truck, orders: List[Order]) -> List[Dict]:
        n = len(orders)
        solutions = []
        
        for mask in range(1 << n):
            total_weight = 0
            total_volume = 0
            total_payout = 0
            selected_ids = []
            
            for i in range(n):
                if mask & (1 << i):
                    order = orders[i]
                    total_weight += order.weight_lbs
                    total_volume += order.volume_cuft
                    total_payout += order.payout_cents
                    selected_ids.append(order.id)
            
            if (total_weight <= truck.max_weight_lbs and 
                total_volume <= truck.max_volume_cuft):
                
                utilization_scores = self._calculate_utilization_scores(
                    truck, total_weight, total_volume
                )
                
                solutions.append({
                    "selected_ids": selected_ids,
                    "total_payout": total_payout,
                    "total_weight": total_weight,
                    "total_volume": total_volume,
                    "weight_utilization": utilization_scores["weight_utilization"],
                    "volume_utilization": utilization_scores["volume_utilization"],
                    "combined_utilization": utilization_scores["combined_utilization"]
                })
        
        return solutions
    
    def _find_pareto_optimal(self, solutions: List[Dict], truck: Truck) -> List[Dict]:
        if not solutions:
            return []
        
        pareto_solutions = []
        
        for i, solution in enumerate(solutions):
            is_dominated = False
            
            for j, other_solution in enumerate(solutions):
                if i != j:
                    if (other_solution["total_payout"] >= solution["total_payout"] and
                        other_solution["weight_utilization"] >= solution["weight_utilization"] and
                        other_solution["volume_utilization"] >= solution["volume_utilization"] and
                        (other_solution["total_payout"] > solution["total_payout"] or
                         other_solution["weight_utilization"] > solution["weight_utilization"] or
                         other_solution["volume_utilization"] > solution["volume_utilization"])):
                        is_dominated = True
                        break
            
            if not is_dominated:
                pareto_solutions.append(solution)
        
        return pareto_solutions
    
    def _select_best_from_pareto(self, pareto_solutions: List[Dict], truck: Truck) -> Dict:
        if not pareto_solutions:
            return {}
        
        if self.weight_config["revenue_weight"] == 1.0 and \
           self.weight_config["weight_utilization_weight"] == 0.0 and \
           self.weight_config["volume_utilization_weight"] == 0.0:
            return max(pareto_solutions, key=lambda x: x["total_payout"])
        
        best_solution = None
        best_score = -1
        
        for solution in pareto_solutions:
            score = self._calculate_weighted_score(
                solution["total_payout"],
                solution["total_weight"],
                solution["total_volume"],
                truck
            )
            
            if score > best_score:
                best_score = score
                best_solution = solution
        
        return best_solution or pareto_solutions[0]
