import pytest
import time
from datetime import date, timedelta
from app.cache.cache_service import OptimizationCacheService
from app.cache.redis_client import RedisClient
from app.models import Truck, OrderBase


class TestOptimizationCache:
    
    @pytest.fixture
    def cache(self):
        redis_client = RedisClient("redis://localhost:6379")
        return OptimizationCacheService(redis_client)
    
    @pytest.fixture
    def sample_truck(self):
        return Truck(
            id="truck-123",
            max_weight_lbs=44000,
            max_volume_cuft=3000
        )
    
    @pytest.fixture
    def sample_orders(self):
        base_date = date(2025, 12, 1)
        return [
            OrderBase(
                id="ord-001",
                payout_cents=250000,
                weight_lbs=18000,
                volume_cuft=1200,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=4),
                is_hazmat=False
            ),
            OrderBase(
                id="ord-002",
                payout_cents=180000,
                weight_lbs=12000,
                volume_cuft=900,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=6),
                is_hazmat=False
            )
        ]
    
    def test_cache_miss(self, cache, sample_truck, sample_orders):
        result = cache.get_cached_optimization_result(sample_truck, sample_orders)
        assert result is None
    
    def test_cache_hit(self, cache, sample_truck, sample_orders):
        test_result = {
            "truck_id": "truck-123",
            "selected_order_ids": ["ord-001", "ord-002"],
            "total_payout_cents": 430000,
            "total_weight_lbs": 30000,
            "total_volume_cuft": 2100,
            "utilization_weight_percent": 68.18,
            "utilization_volume_percent": 70.0
        }
        
        cache.cache_optimization_result(sample_truck, sample_orders, test_result)
        
        cached_result = cache.get_cached_optimization_result(sample_truck, sample_orders)
        assert cached_result == test_result
    
    def test_cache_key_generation(self, cache, sample_truck, sample_orders):
        key1 = cache.key_generator._generate_optimization_cache_key(sample_truck, sample_orders)
        
        orders_reversed = list(reversed(sample_orders))
        key2 = cache.key_generator._generate_optimization_cache_key(sample_truck, orders_reversed)
        
        assert key1 == key2
    
    def test_cache_different_trucks(self, cache, sample_orders):
        truck1 = Truck(id="truck-1", max_weight_lbs=44000, max_volume_cuft=3000)
        truck2 = Truck(id="truck-2", max_weight_lbs=44000, max_volume_cuft=3000)
        
        test_result = {"test": "data"}
        
        cache.cache_optimization_result(truck1, sample_orders, test_result)
        
        result1 = cache.get_cached_optimization_result(truck1, sample_orders)
        result2 = cache.get_cached_optimization_result(truck2, sample_orders)
        
        assert result1 == test_result
        assert result2 is None
    
    def test_cache_performance(self, cache, sample_truck, sample_orders):
        test_result = {
            "truck_id": "truck-123",
            "selected_order_ids": ["ord-001"],
            "total_payout_cents": 250000,
            "total_weight_lbs": 18000,
            "total_volume_cuft": 1200,
            "utilization_weight_percent": 40.91,
            "utilization_volume_percent": 40.0
        }
        
        start_time = time.time()
        cache.cache_optimization_result(sample_truck, sample_orders, test_result)
        cache_time = (time.time() - start_time) * 1000
        
        start_time = time.time()
        result = cache.get_cached_optimization_result(sample_truck, sample_orders)
        retrieve_time = (time.time() - start_time) * 1000
        
        assert cache_time < 100
        assert retrieve_time < 50
        assert result == test_result
    
    def test_cache_graceful_failure(self):
        redis_client = RedisClient("redis://invalid-host:6379")
        invalid_cache = OptimizationCacheService(redis_client)
        
        truck = Truck(id="truck-123", max_weight_lbs=44000, max_volume_cuft=3000)
        orders = []
        
        result = invalid_cache.get_cached_optimization_result(truck, orders)
        assert result is None
        
        test_result = {"test": "data"}
        invalid_cache.cache_optimization_result(truck, orders, test_result)
        
        cached_result = invalid_cache.get_cached_optimization_result(truck, orders)
        assert cached_result is None
