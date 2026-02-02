import redis
import json
import hashlib
from typing import Optional, list
from app.models import Truck, Order
from app.config import settings
from app.logger import get_logger


class OptimizationCache:
    def __init__(self, redis_url: str = None):
        self.redis_client = redis.from_url(
            redis_url or settings.redis_url, decode_responses=True
        )
        self.logger = get_logger(__name__)

    def _generate_optimization_cache_key(
        self, truck: Truck, orders: list[Order]
    ) -> str:
        truck_data = {
            "id": truck.id,
            "max_weight_lbs": truck.max_weight_lbs,
            "max_volume_cuft": truck.max_volume_cuft,
        }

        orders_data = []
        for order in sorted(orders, key=lambda x: x.id):
            orders_data.append(
                {
                    "id": order.id,
                    "payout_cents": order.payout_cents,
                    "weight_lbs": order.weight_lbs,
                    "volume_cuft": order.volume_cuft,
                    "origin": order.origin,
                    "destination": order.destination,
                    "pickup_date": order.pickup_date.isoformat(),
                    "delivery_date": order.delivery_date.isoformat(),
                    "is_hazmat": order.is_hazmat,
                }
            )

        cache_input = json.dumps(
            {"truck": truck_data, "orders": orders_data}, sort_keys=True
        )
        return hashlib.md5(cache_input.encode()).hexdigest()

    def get_cached_optimization_result(
        self, truck: Truck, orders: list[Order]
    ) -> Optional[dict]:
        try:
            cache_key = self._generate_optimization_cache_key(truck, orders)
            cached_result = self.redis_client.get(cache_key)
            if cached_result:
                return json.loads(cached_result)
        except Exception:
            pass
        return None

    def cache_optimization_result(
        self, truck: Truck, orders: list[Order], result: dict, ttl: int = None
    ):
        try:
            cache_key = self._generate_optimization_cache_key(truck, orders)
            self.redis_client.setex(
                cache_key, ttl or settings.cache_ttl_seconds, json.dumps(result)
            )
        except Exception as e:
            self.logger.error(f"Cache error: {e}")
            pass
