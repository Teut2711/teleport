from typing import List, Tuple, Dict
from app.models import Truck, Order
from app.strategies.factory import StrategyFactory


class LoadOptimizerV2:
    def __init__(self, strategy_name: str = "dp_bitmask", weight_config: Dict[str, float] = None):
        self.strategy = StrategyFactory.create_strategy(strategy_name, weight_config)
    
    def optimize(self, truck: Truck, orders: List[Order]) -> Tuple[List[str], int, int, int]:
        return self.strategy.optimize(truck, orders)
    
    def get_strategy_name(self) -> str:
        return self.strategy.get_strategy_name()
    
    @staticmethod
    def get_available_strategies() -> List[str]:
        return StrategyFactory.get_available_strategies()


class ParetoOptimizer:
    def __init__(self, weight_config: Dict[str, float] = None):
        self.strategy = StrategyFactory.create_strategy("pareto_optimal", weight_config)
    
    def get_all_pareto_solutions(self, truck: Truck, orders: List[Order]) -> List[Dict]:
        return self.strategy.get_all_pareto_solutions(truck, orders)
    
    def get_best_solution(self, truck: Truck, orders: List[Order]) -> Tuple[List[str], int, int, int]:
        return self.strategy.optimize(truck, orders)
