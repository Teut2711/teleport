from typing import List, Tuple
from app.strategies.base import OptimizationStrategy
from app.models import Truck, Order


class ParetoOptimalStrategy(OptimizationStrategy):
    def get_strategy_name(self) -> str:
        return "Pareto-Optimal Solutions"

    def optimize(
        self, truck: Truck, orders: List[Order]
    ) -> Tuple[List[str], int, int, int]:
        # ---------- Step 1: prefilter ----------
        filtered = [
            o
            for o in orders
            if o.weight_lbs <= truck.max_weight_lbs
            and o.volume_cuft <= truck.max_volume_cuft
        ]

        n = len(filtered)
        if n == 0:
            return [], 0, 0, 0

        # ---------- Step 2: conflict masks ----------
        conflict = [0] * n
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                a, b = filtered[i], filtered[j]

                if a.origin != b.origin or a.destination != b.destination:
                    conflict[i] |= 1 << j
                    continue

                if max(a.pickup_date, b.pickup_date) > min(
                    a.delivery_date, b.delivery_date
                ):
                    conflict[i] |= 1 << j
                    continue

                if a.is_hazmat != b.is_hazmat:
                    conflict[i] |= 1 << j

        # ---------- Step 3: DP enumerate feasible ----------
        size = 1 << n
        total_w = [0] * size
        total_v = [0] * size
        total_p = [0] * size
        valid = [False] * size
        valid[0] = True

        feasible_masks = []

        for mask in range(1, size):
            lsb = mask & -mask
            i = lsb.bit_length() - 1
            prev = mask ^ lsb

            if not valid[prev]:
                continue

            if conflict[i] & prev:
                continue

            w = total_w[prev] + filtered[i].weight_lbs
            v = total_v[prev] + filtered[i].volume_cuft

            if w > truck.max_weight_lbs or v > truck.max_volume_cuft:
                continue

            total_w[mask] = w
            total_v[mask] = v
            total_p[mask] = total_p[prev] + filtered[i].payout_cents
            valid[mask] = True
            feasible_masks.append(mask)

        # ---------- Step 4: Pareto filtering ----------
        pareto = []

        for m in feasible_masks:
            dominated = False
            for pm in pareto:
                if (
                    total_p[pm] >= total_p[m]
                    and total_w[pm] >= total_w[m]
                    and total_v[pm] >= total_v[m]
                    and (
                        total_p[pm] > total_p[m]
                        or total_w[pm] > total_w[m]
                        or total_v[pm] > total_v[m]
                    )
                ):
                    dominated = True
                    break

            if dominated:
                continue

            # Remove solutions dominated by m
            pareto = [
                pm
                for pm in pareto
                if not (
                    total_p[m] >= total_p[pm]
                    and total_w[m] >= total_w[pm]
                    and total_v[m] >= total_v[pm]
                    and (
                        total_p[m] > total_p[pm]
                        or total_w[m] > total_w[pm]
                        or total_v[m] > total_v[pm]
                    )
                )
            ]

            pareto.append(m)

        # ---------- Step 5: deterministic selection ----------
        # Business rule: max payout → max utilization
        best_mask = max(
            pareto,
            key=lambda m: (
                total_p[m],
                total_w[m] / truck.max_weight_lbs,
                total_v[m] / truck.max_volume_cuft,
            ),
        )

        selected_ids = [filtered[i].id for i in range(n) if best_mask & (1 << i)]

        return (
            selected_ids,
            total_p[best_mask],
            total_w[best_mask],
            total_v[best_mask],
        )
