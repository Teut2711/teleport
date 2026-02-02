from typing import List, Tuple
from app.models import Truck, Order
from app.strategies.base import OptimizationStrategy


class RecursiveBacktrackingStrategy(OptimizationStrategy):
    """Depth-First Search with pruning based on bounds"""

    def get_strategy_name(self) -> str:
        return "DFS with Pruning"

    def optimize(
        self, truck: Truck, orders: List[Order]
    ) -> Tuple[List[str], int, int, int]:
        orders = self.prefilter_orders(truck, orders)
        n = len(orders)

        if n == 0:
            return [], 0, 0, 0

        conflict = self.build_conflict_masks(orders)

        # Sort orders by payout-to-weight ratio for better pruning
        orders.sort(key=lambda o: o.payout_cents / max(o.weight_lbs, 1), reverse=True)

        self.best_payout = 0
        self.best_mask = 0
        self.best_weight = 0
        self.best_volume = 0

        # Precompute suffix sums for bound calculation
        suffix_payouts = [0] * (n + 1)
        for i in range(n - 1, -1, -1):
            suffix_payouts[i] = suffix_payouts[i + 1] + orders[i].payout_cents

        # Start DFS
        self._dfs(0, 0, 0, 0, 0, n, orders, truck, conflict, suffix_payouts)

        # Reconstruct selected orders
        selected = [orders[i].id for i in range(n) if self.best_mask & (1 << i)]

        return selected, self.best_payout, self.best_weight, self.best_volume

    def _dfs(
        self,
        idx: int,
        current_mask: int,
        current_weight: int,
        current_volume: int,
        current_payout: int,
        n: int,
        orders: list,
        truck: Truck,
        conflict: list,
        suffix_payouts: list,
    ):
        """Depth-first search with pruning"""

        if idx == n:
            if current_payout > self.best_payout:
                self.best_payout = current_payout
                self.best_mask = current_mask
                self.best_weight = current_weight
                self.best_volume = current_volume
            return

        # Prune if even taking all remaining orders won't beat best
        remaining_payout = suffix_payouts[idx]
        if current_payout + remaining_payout <= self.best_payout:
            return

        order = orders[idx]
        order_bit = 1 << idx

        # Option 1: Skip current order
        self._dfs(
            idx + 1,
            current_mask,
            current_weight,
            current_volume,
            current_payout,
            n,
            orders,
            truck,
            conflict,
            suffix_payouts,
        )

        # Option 2: Take current order if possible
        new_weight = current_weight + order.weight_lbs
        new_volume = current_volume + order.volume_cuft

        if (
            new_weight <= truck.max_weight_lbs
            and new_volume <= truck.max_volume_cuft
            and not (conflict[idx] & current_mask)
        ):
            self._dfs(
                idx + 1,
                current_mask | order_bit,
                new_weight,
                new_volume,
                current_payout + order.payout_cents,
                n,
                orders,
                truck,
                conflict,
                suffix_payouts,
            )
