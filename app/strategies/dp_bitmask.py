from typing import List, Tuple
from app.models import Truck, Order
from app.strategies.base import OptimizationStrategy


class DPBitmaskStrategy(OptimizationStrategy):

    def get_strategy_name(self) -> str:
        return "Dynamic Programming with Bitmask"
    
    def optimize(self, truck: Truck, orders: List[Order]) -> Tuple[List[str], int, int, int]:
        orders = self.prefilter_orders(truck, orders)
        n = len(orders)

        if n == 0:
            return [], 0, 0, 0

        conflict = self.build_conflict_masks(orders)

        size = 1 << n
        total_weight = [0] * size
        total_volume = [0] * size
        total_payout = [0] * size
        valid = [False] * size

        valid[0] = True

        best_mask = 0
        best_payout = 0

        for mask in range(1, size):
            lsb = mask & -mask
            i = (lsb.bit_length() - 1)
            prev = mask ^ lsb

            if not valid[prev]:
                continue

            # Conflict check
            if conflict[i] & prev:
                continue

            w = total_weight[prev] + orders[i].weight_lbs
            v = total_volume[prev] + orders[i].volume_cuft

            if w > truck.max_weight_lbs or v > truck.max_volume_cuft:
                continue

            total_weight[mask] = w
            total_volume[mask] = v
            total_payout[mask] = total_payout[prev] + orders[i].payout_cents
            valid[mask] = True

            if total_payout[mask] > best_payout:
                best_payout = total_payout[mask]
                best_mask = mask

        selected = [
            orders[i].id
            for i in range(n)
            if best_mask & (1 << i)
        ]

        weight = total_weight[best_mask]
        volume = total_volume[best_mask]

        return selected, best_payout, weight, volume
