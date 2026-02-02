from typing import List, Tuple
from app.strategies.base import OptimizationStrategy
from app.models import Truck, Order


class ParetoOptimalStrategy(OptimizationStrategy):
    """Dynamic Programming with Bitmask and Pareto-optimal frontier"""

    def get_strategy_name(self) -> str:
        return "Dynamic Programming with Pareto Frontier"

    def optimize(
        self, truck: Truck, orders: List[Order]
    ) -> Tuple[List[str], int, int, int]:
        orders = self.prefilter_orders(truck, orders)
        n = len(orders)

        if n == 0:
            return [], 0, 0, 0

        conflict = self.build_conflict_masks(orders)

        size = 1 << n
        # Store list of (weight, volume, payout, mask) for each mask
        dp = [[] for _ in range(size)]
        dp[0] = [(0, 0, 0, 0)]  # Starting state: weight, volume, payout, mask

        best_payout = 0
        best_state = (0, 0, 0, 0)

        for mask in range(size):
            if not dp[mask]:
                continue

            # Try to add each order
            for i in range(n):
                if mask & (1 << i):
                    continue

                new_mask = mask | (1 << i)

                # Check conflicts
                if conflict[i] & mask:
                    continue

                # Generate new states from current Pareto frontier
                for w, v, p, _ in dp[mask]:
                    new_w = w + orders[i].weight_lbs
                    new_v = v + orders[i].volume_cuft
                    new_p = p + orders[i].payout_cents

                    if new_w > truck.max_weight_lbs or new_v > truck.max_volume_cuft:
                        continue

                    # Check if this state is dominated by or dominates existing states
                    is_dominated = False
                    to_remove = []

                    for idx, (existing_w, existing_v, existing_p, _) in enumerate(
                        dp[new_mask]
                    ):
                        if (
                            existing_w <= new_w
                            and existing_v <= new_v
                            and existing_p >= new_p
                        ):
                            # New state is dominated
                            is_dominated = True
                            break
                        if (
                            new_w <= existing_w
                            and new_v <= existing_v
                            and new_p >= existing_p
                        ):
                            # New state dominates existing one
                            to_remove.append(idx)

                    if not is_dominated:
                        # Remove dominated states
                        for idx in sorted(to_remove, reverse=True):
                            dp[new_mask].pop(idx)
                        # Add new state
                        dp[new_mask].append((new_w, new_v, new_p, new_mask))

                        if new_p > best_payout:
                            best_payout = new_p
                            best_state = (new_w, new_v, new_p, new_mask)

        # Reconstruct selected orders
        selected_mask = best_state[3]
        selected = [orders[i].id for i in range(n) if selected_mask & (1 << i)]

        return selected, best_payout, best_state[0], best_state[1]
