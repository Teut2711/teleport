from typing import List, Tuple
from app.strategies.base import OptimizationStrategy
from app.models import Truck, Order

class RecursiveBacktrackingStrategy(OptimizationStrategy):
    def __init__(self):
        super().__init__()
        self.best_solution = []
        self.best_score = -1
        self.best_weight = 0
        self.best_volume = 0

    def get_strategy_name(self) -> str:
        return "Recursive Backtracking with Pruning"

    def optimize(
        self,
        truck: Truck,
        orders: List[Order]
    ) -> Tuple[List[str], int, int, int]:

        # ---------- Step 1: prefilter ----------
        filtered = []
        for o in orders:
            if o.weight_lbs <= truck.max_weight_lbs and \
               o.volume_cuft <= truck.max_volume_cuft:
                filtered.append(o)

        if not filtered:
            return [], 0, 0, 0

        # ---------- Step 2: sort for better pruning ----------
        # High payout first improves upper-bound pruning
        filtered.sort(key=lambda o: o.payout_cents, reverse=True)

        n = len(filtered)

        # ---------- Step 3: precompute remaining payout bounds ----------
        remaining_payout = [0] * (n + 1)
        for i in range(n - 1, -1, -1):
            remaining_payout[i] = (
                remaining_payout[i + 1] + filtered[i].payout_cents
            )

        # ---------- Step 4: backtracking ----------
        def dfs(
            idx: int,
            chosen: List[int],
            total_weight: int,
            total_volume: int,
            total_payout: int
        ):
            # Upper-bound pruning
            if total_payout + remaining_payout[idx] <= self.best_score:
                return

            # Capacity pruning
            if total_weight > truck.max_weight_lbs or \
               total_volume > truck.max_volume_cuft:
                return

            # Leaf node
            if idx == n:
                if total_payout > self.best_score:
                    self.best_score = total_payout
                    self.best_solution = chosen.copy()
                    self.best_weight = total_weight
                    self.best_volume = total_volume
                return

            current = filtered[idx]

            # ---------- Try include ----------
            compatible = True
            for j in chosen:
                a = filtered[j]
                b = current

                if a.origin != b.origin or a.destination != b.destination:
                    compatible = False
                    break

                if max(a.pickup_date, b.pickup_date) > min(a.delivery_date, b.delivery_date):
                    compatible = False
                    break

                if a.is_hazmat != b.is_hazmat:
                    compatible = False
                    break

            if compatible:
                chosen.append(idx)
                dfs(
                    idx + 1,
                    chosen,
                    total_weight + current.weight_lbs,
                    total_volume + current.volume_cuft,
                    total_payout + current.payout_cents
                )
                chosen.pop()

            # ---------- Try exclude ----------
            dfs(idx + 1, chosen, total_weight, total_volume, total_payout)

        dfs(0, [], 0, 0, 0)

        selected_ids = [filtered[i].id for i in self.best_solution]

        return (
            selected_ids,
            self.best_score,
            self.best_weight,
            self.best_volume,
        )
