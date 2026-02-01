from typing import Dict
from app.strategies.base import OptimizationStrategy
from app.strategies.dp_bitmask import DPBitmaskStrategy
from app.strategies.backtracking import RecursiveBacktrackingStrategy
from app.strategies.pareto import ParetoOptimalStrategy


class StrategyFactory:
    _strategies = {
        "dp_bitmask": DPBitmaskStrategy,
        "backtracking": RecursiveBacktrackingStrategy,
        "pareto_optimal": ParetoOptimalStrategy
    }
    
    @classmethod
    def create_strategy(cls, strategy_name: str, weight_config: Dict[str, float] = None) -> OptimizationStrategy:
        if strategy_name not in cls._strategies:
            raise ValueError(f"Unknown strategy: {strategy_name}. Available: {list(cls._strategies.keys())}")
        
        strategy_class = cls._strategies[strategy_name]
        return strategy_class(weight_config)
    
    @classmethod
    def get_available_strategies(cls) -> list[str]:
        return list(cls._strategies.keys())
