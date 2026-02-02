import json
import hashlib
from typing import Optional, Dict, Any
from app.models import Truck, Order
from .redis_client import RedisClient


class CacheKeyGenerator:
    """Generates cache keys for optimization requests"""

    @staticmethod
    def _generate_optimization_cache_key(truck: Truck, orders: list[Order]) -> str:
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

        cache_data = {"truck": truck_data, "orders": orders_data}

        cache_string = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_string.encode()).hexdigest()


class OptimizationCacheService:
    """Handles optimization result caching logic"""

    def __init__(self, redis_client: RedisClient):
        self.redis_client = redis_client
        self.key_generator = CacheKeyGenerator()

    def get_cached_optimization_result(
        self, truck: Truck, orders: list[Order]
    ) -> Optional[Dict[str, Any]]:
        """Get cached optimization result"""
        try:
            cache_key = self.key_generator._generate_optimization_cache_key(
                truck, orders
            )
            cached_data = self.redis_client.get(cache_key)

            if cached_data:
                return json.loads(cached_data)
            return None
        except Exception:
            # Graceful failure - return None if cache is unavailable
            return None

    def cache_optimization_result(
        self, truck: Truck, orders: list[Order], result: Dict[str, Any]
    ) -> None:
        """Cache optimization result"""
        try:
            cache_key = self.key_generator._generate_optimization_cache_key(
                truck, orders
            )
            self.redis_client.set(cache_key, json.dumps(result))
        except Exception:
            # Graceful failure - don't fail if cache is unavailable
            pass

    def invalidate_cache(self, truck: Truck, orders: list[Order]) -> None:
        """Invalidate cached result for specific truck/orders"""
        try:
            cache_key = self.key_generator._generate_optimization_cache_key(
                truck, orders
            )
            self.redis_client.delete(cache_key)
        except Exception:
            # Graceful failure - don't fail if cache is unavailable
            pass

    def clear_cache(self) -> None:
        """Clear all cache entries"""
        try:
            self.redis_client.flushdb()
        except Exception:
            # Graceful failure - don't fail if cache is unavailable
            pass