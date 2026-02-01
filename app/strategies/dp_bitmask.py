import numpy as np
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
        
        # Extract order data into NumPy arrays for vectorized operations
        order_weights = np.array([order.weight_lbs for order in compatible_orders], dtype=np.int32)
        order_volumes = np.array([order.volume_cuft for order in compatible_orders], dtype=np.int32)
        order_payouts = np.array([order.payout_cents for order in compatible_orders], dtype=np.int32)
        order_ids = [order.id for order in compatible_orders]
        
        # Pre-compute all possible subset sums using vectorized operations
        max_mask = 1 << n
        
        # Initialize DP arrays
        dp_payouts = np.full(max_mask, -1, dtype=np.int64)
        dp_weights = np.zeros(max_mask, dtype=np.int32)
        dp_volumes = np.zeros(max_mask, dtype=np.int32)
        dp_payouts[0] = 0
        
        # Vectorized DP computation
        for mask in range(1, max_mask):
            # Find all set bits in the mask
            set_bits = self._get_set_bits_vectorized(mask, n)
            
            if len(set_bits) == 0:
                continue
            
            # Compute previous masks by removing each set bit
            prev_masks = mask ^ (1 << set_bits)
            
            # Filter only valid previous masks (those that have been computed)
            valid_prev = dp_payouts[prev_masks] >= 0
            
            if not np.any(valid_prev):
                continue
            
            # Vectorized computation of new weights, volumes, and payouts
            new_weights = dp_weights[prev_masks] + order_weights[set_bits]
            new_volumes = dp_volumes[prev_masks] + order_volumes[set_bits]
            
            # Check feasibility constraints
            feasible = (new_weights <= truck.max_weight_lbs) & (new_volumes <= truck.max_volume_cuft)
            valid_feasible = valid_prev & feasible
            
            if not np.any(valid_feasible):
                continue
            
            # Compute new payouts for feasible solutions
            new_payouts = dp_payouts[prev_masks] + order_payouts[set_bits]
            
            # Apply scoring logic
            if self.weight_config["revenue_weight"] == 1.0 and \
               self.weight_config["weight_utilization_weight"] == 0.0 and \
               self.weight_config["volume_utilization_weight"] == 0.0:
                scores = new_payouts.astype(np.float64)
            else:
                scores = self._calculate_weighted_scores_vectorized(
                    new_payouts, new_weights, new_volumes, truck
                )
            
            # Find the best solution
            best_idx = np.argmax(scores[valid_feasible])
            actual_indices = np.where(valid_feasible)[0][best_idx]
            
            dp_payouts[mask] = scores[actual_indices]
            dp_weights[mask] = new_weights[actual_indices]
            dp_volumes[mask] = new_volumes[actual_indices]
        
        # Find the best mask
        valid_masks = dp_payouts >= 0
        if not np.any(valid_masks):
            return [], 0, 0, 0
        
        best_mask_idx = np.argmax(dp_payouts[valid_masks])
        best_mask = np.where(valid_masks)[0][best_mask_idx]
        
        # Extract selected order indices
        selected_indices = self._get_set_bits_vectorized(best_mask, n)
        selected_order_ids = [order_ids[i] for i in selected_indices]
        
        # Calculate actual payout
        if self.weight_config["revenue_weight"] == 1.0 and \
           self.weight_config["weight_utilization_weight"] == 0.0 and \
           self.weight_config["volume_utilization_weight"] == 0.0:
            actual_payout = dp_payouts[best_mask]
        else:
            actual_payout = int(np.sum(order_payouts[selected_indices]))
        
        return selected_order_ids, actual_payout, dp_weights[best_mask], dp_volumes[best_mask]
    
    def _get_set_bits_vectorized(self, mask: int, n: int) -> np.ndarray:
        """Vectorized method to get all set bit positions in a mask"""
        bits = np.arange(n)
        return bits[(mask >> bits) & 1 == 1]
    
    def _calculate_weighted_scores_vectorized(self, payouts: np.ndarray, weights: np.ndarray, 
                                            volumes: np.ndarray, truck: Truck) -> np.ndarray:
        """Vectorized calculation of weighted scores"""
        weight_util = (weights / truck.max_weight_lbs) * 100.0 if truck.max_weight_lbs > 0 else 0.0
        volume_util = (volumes / truck.max_volume_cuft) * 100.0 if truck.max_volume_cuft > 0 else 0.0
        
        scores = (
            payouts.astype(np.float64) * self.weight_config["revenue_weight"] +
            weight_util * self.weight_config["weight_utilization_weight"] * 1000 +
            volume_util * self.weight_config["volume_utilization_weight"] * 1000
        )
        
        return scores
