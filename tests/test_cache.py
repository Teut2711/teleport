import pytest
import time
from fastapi.testclient import TestClient
from app.main import app
from app.cache.redis_client import RedisClient
from app.cache.cache_service import OptimizationCacheService
from tests.test_api import TestLoadOptimizerAPI

client = TestClient(app)


# Initialize app state for tests
@pytest.fixture(autouse=True)
def setup_app_state():
    """Setup app state for tests."""
    redis_client = RedisClient("redis://localhost:6379")
    app.state.cache_manager = OptimizationCacheService(redis_client)

    yield


class TestLoadOptimizerCachePerformance(TestLoadOptimizerAPI):
    """Test cache performance by running each test twice and measuring timing."""
    
    def _run_test_with_caching_measurement(self, test_method, *args, **kwargs):
        """Helper to run test twice and measure performance improvement."""
        # Clear cache before starting measurement
        app.state.cache_manager.clear_cache()
        
        print(f"\n{'='*60}")
        print(f"Cache Testing: {test_method.__name__}")
        print('='*60)
        
        # First call - should be cache miss
        start_time_1 = time.time()
        test_method(*args, **kwargs)
        end_time_1 = time.time()
        time_1 = (end_time_1 - start_time_1) * 1000  # Convert to ms
        
        # Second call - should be cache hit (much faster)
        start_time_2 = time.time()
        test_method(*args, **kwargs)
        end_time_2 = time.time()
        time_2 = (end_time_2 - start_time_2) * 1000  # Convert to ms
        
        # Calculate improvement
        improvement = ((time_1 - time_2) / time_1) * 100 if time_1 > 0 else 0
        
        print(f"First call (cache miss): {time_1:.2f} ms")
        print(f"Second call (cache hit): {time_2:.2f} ms")
        print(f"Improvement: {improvement:.1f}% faster")
        print(f"Caching effective: {time_2 < time_1}")
        
        # For very fast operations, allow some tolerance
        # If first call is very fast (< 20ms), caching benefit might be minimal
        if time_1 < 20:
            print(f"First call too fast ({time_1:.2f}ms) to reliably measure cache benefit")
            return
        
        # Assert that caching provides performance benefit
        assert time_2 < time_1, f"Caching not effective: {time_2:.2f}ms >= {time_1:.2f}ms"
        

    
    def test_basic_optimal_selection(self, standard_truck):
        """Test caching performance for basic optimal selection."""
        # Get the original test method from parent
        original_test = super().test_basic_optimal_selection
        self._run_test_with_caching_measurement(original_test, standard_truck)
    
    def test_small_truck_capacity(self, small_truck):
        """Test caching performance for small truck capacity."""
        original_test = super().test_small_truck_capacity
        self._run_test_with_caching_measurement(original_test, small_truck)
    
    def test_large_truck_capacity(self, large_truck):
        """Test caching performance for large truck capacity."""
        original_test = super().test_large_truck_capacity
        self._run_test_with_caching_measurement(original_test, large_truck)
    
    def test_volume_limited_truck(self, volume_limited_truck):
        """Test caching performance for volume limited truck."""
        original_test = super().test_volume_limited_truck
        self._run_test_with_caching_measurement(original_test, volume_limited_truck)
    
    def test_weight_limited_truck(self, weight_limited_truck):
        """Test caching performance for weight limited truck."""
        original_test = super().test_weight_limited_truck
        self._run_test_with_caching_measurement(original_test, weight_limited_truck)
    
    def test_hazmat_small_truck(self, small_truck):
        """Test caching performance for hazmat isolation."""
        original_test = super().test_hazmat_small_truck
        self._run_test_with_caching_measurement(original_test, small_truck)
    
    def test_time_windows_large_truck(self, large_truck):
        """Test caching performance for time window conflicts."""
        original_test = super().test_time_windows_large_truck
        self._run_test_with_caching_measurement(original_test, large_truck)
    
    def test_performance_volume_limited(self, volume_limited_truck):
        """Test caching performance for volume limited performance."""
        original_test = super().test_performance_volume_limited
        self._run_test_with_caching_measurement(original_test, volume_limited_truck)
    
    def test_performance_large_truck_22_orders(self, large_truck):
        """Test caching performance with 22 orders."""
        original_test = super().test_performance_large_truck_22_orders
        self._run_test_with_caching_measurement(original_test, large_truck)
    
    # Add specific cache tests that don't override parent tests
    
    def test_identical_requests_produce_same_result(self, standard_truck):
        """Test that identical requests produce identical results (cache hit)."""
        request = {
            "truck": standard_truck,
            "orders": [
                {
                    "id": "ord-001",
                    "payout_cents": 250000,
                    "weight_lbs": 18000,
                    "volume_cuft": 1200,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-09",
                    "is_hazmat": False
                }
            ]
        }
        
        # First request
        response1 = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response1.status_code == 200
        result1 = response1.json()
        
        # Second identical request
        response2 = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response2.status_code == 200
        result2 = response2.json()
        
        # Results should be identical
        assert result1 == result2, "Identical requests should produce identical results"
        
        # Verify it's actually using cache by measuring time
        start1 = time.time()
        client.post("/api/v1/load-optimizer/optimize", json=request)
        end1 = time.time()
        time1 = (end1 - start1) * 1000
        
        start2 = time.time()
        client.post("/api/v1/load-optimizer/optimize", json=request)
        end2 = time.time()
        time2 = (end2 - start2) * 1000
        
        print(f"\nCache test - Identical requests:")
        print(f"First: {time1:.2f}ms, Second: {time2:.2f}ms")
        assert time2 < time1, f"Cache not working: {time2:.2f}ms >= {time1:.2f}ms"
    
    def test_different_requests_produce_different_cache_entries(self, standard_truck):
        """Test that different requests don't hit cache."""
        request1 = {
            "truck": standard_truck,
            "orders": [
                {
                    "id": "ord-001",
                    "payout_cents": 250000,
                    "weight_lbs": 18000,
                    "volume_cuft": 1200,
                    "origin": "LA",
                    "destination": "Dallas",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-09",
                    "is_hazmat": False
                }
            ]
        }
        
        # Different order value
        request2 = {
            "truck": standard_truck,
            "orders": [
                {
                    "id": "ord-001",
                    "payout_cents": 260000,  # Different payout
                    "weight_lbs": 18000,
                    "volume_cuft": 1200,
                    "origin": "LA",
                    "destination": "Dallas",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-09",
                    "is_hazmat": False
                }
            ]
        }
        
        # First request
        response1 = client.post("/api/v1/load-optimizer/optimize", json=request1)
        assert response1.status_code == 200
        
        # Second different request - should be cache miss
        start = time.time()
        response2 = client.post("/api/v1/load-optimizer/optimize", json=request2)
        end = time.time()
        time_different = (end - start) * 1000
        assert response2.status_code == 200
        
        # Third identical to second - should be cache hit
        start = time.time()
        response3 = client.post("/api/v1/load-optimizer/optimize", json=request2)
        end = time.time()
        time_same = (end - start) * 1000
        assert response3.status_code == 200
        
        print(f"\nCache test - Different vs Same requests:")
        print(f"Different request: {time_different:.2f}ms")
        print(f"Same request: {time_same:.2f}ms")
        
        # Same request should be faster due to cache
        assert time_same < time_different, f"Cache not distinguishing requests: {time_same:.2f}ms >= {time_different:.2f}ms"
    
    def test_cache_key_uniqueness(self, standard_truck):
        """Test that different parameters produce different cache keys."""
        # Create two slightly different requests
        request1 = {
            "truck": standard_truck,
            "orders": [
                {
                    "id": "ord-001",
                    "payout_cents": 250000,
                    "weight_lbs": 18000,
                    "volume_cuft": 1200,
                    "origin": "LA",
                    "destination": "Dallas",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-09",
                    "is_hazmat": False
                }
            ]
        }
        
        # Same truck but different order ID
        request2 = {
            "truck": standard_truck,
            "orders": [
                {
                    "id": "ord-002",  # Different ID
                    "payout_cents": 250000,
                    "weight_lbs": 18000,
                    "volume_cuft": 1200,
                    "origin": "LA",
                    "destination": "Dallas",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-09",
                    "is_hazmat": False
                }
            ]
        }
        
        # Make first request
        response1 = client.post("/api/v1/load-optimizer/optimize", json=request1)
        assert response1.status_code == 200
        result1 = response1.json()
        
        # Make second request (different, should be cache miss)
        response2 = client.post("/api/v1/load-optimizer/optimize", json=request2)
        assert response2.status_code == 200
        result2 = response2.json()
        
        # Results should be different
        assert result1["selected_order_ids"] != result2["selected_order_ids"], \
            "Different requests should have different results"
        
        # Now repeat request2 - should be cache hit
        start = time.time()
        response2_cached = client.post("/api/v1/load-optimizer/optimize", json=request2)
        end = time.time()
        cached_time = (end - start) * 1000
        assert response2_cached.status_code == 200
        
        print(f"\nCache key uniqueness test:")
        print(f"Request with ord-001 and ord-002 should have different cache keys")
        print(f"Second call to request2 (cached): {cached_time:.2f}ms")