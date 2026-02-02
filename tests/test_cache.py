import pytest
import time
from fastapi.testclient import TestClient
from app.main import app
from tests.test_api import TestLoadOptimizerAPI

client = TestClient(app)


class TestLoadOptimizerCachePerformance(TestLoadOptimizerAPI):
    """Test cache performance by running each test twice and measuring timing."""
    
    def _run_test_with_caching_measurement(self, test_method, *args, **kwargs):
        """Helper to run test twice and measure performance improvement."""
        # Clear any existing cache before starting
        
        app.state.cache_manager.clear_all("optimization:*")
        
        print(f"\n{'='*60}")
        print(f"Testing: {test_method.__name__}")
        print('='*60)
        
        # First call - should be cache miss
        start_time_1 = time.time()
        result_1 = test_method(*args, **kwargs)
        end_time_1 = time.time()
        time_1 = (end_time_1 - start_time_1) * 1000  # Convert to ms
        
        # Second call - should be cache hit (much faster)
        start_time_2 = time.time()
        result_2 = test_method(*args, **kwargs)
        end_time_2 = time.time()
        time_2 = (end_time_2 - start_time_2) * 1000  # Convert to ms
        
        # Calculate improvement
        improvement = ((time_1 - time_2) / time_1) * 100 if time_1 > 0 else 0
        
        print(f"First call (cache miss): {time_1:.2f} ms")
        print(f"Second call (cache hit): {time_2:.2f} ms")
        print(f"Improvement: {improvement:.1f}% faster")
        print(f"Caching effective: {time_2 < time_1}")
        
        # Assert that caching provides performance benefit
        assert time_2 < time_1, f"Caching not effective: {time_2:.2f}ms >= {time_1:.2f}ms"
        
        # Also ensure results are identical (cache returned correct data)
        # Note: We can't directly compare results since tests don't return them
        # But we can verify the API returned successfully both times
        
        return result_1, result_2
    
    # Override each test method to add caching measurement
    
    def test_basic_optimal_selection(self, base_truck):
        """Test caching performance for basic optimal selection."""
        # Call parent test method twice with timing
        return self._run_test_with_caching_measurement(
            super().test_basic_optimal_selection,
            base_truck
        )
    
    def test_hazmat_isolation(self, base_truck):
        """Test caching performance for hazmat isolation."""
        return self._run_test_with_caching_measurement(
            super().test_hazmat_isolation,
            base_truck
        )
    
    def test_time_window_conflict(self, base_truck):
        """Test caching performance for time window conflicts."""
        return self._run_test_with_caching_measurement(
            super().test_time_window_conflict,
            base_truck
        )
    
    def test_route_incompatibility(self, base_truck):
        """Test caching performance for route incompatibility."""
        return self._run_test_with_caching_measurement(
            super().test_route_incompatibility,
            base_truck
        )
    
    def test_weight_capacity_constraint(self, base_truck):
        """Test caching performance for weight capacity constraints."""
        return self._run_test_with_caching_measurement(
            super().test_weight_capacity_constraint,
            base_truck
        )
    
    def test_volume_capacity_constraint(self, base_truck):
        """Test caching performance for volume capacity constraints."""
        return self._run_test_with_caching_measurement(
            super().test_volume_capacity_constraint,
            base_truck
        )
    
    def test_empty_orders_list(self, base_truck):
        """Test caching performance for empty orders list."""
        return self._run_test_with_caching_measurement(
            super().test_empty_orders_list,
            base_truck
        )
    
    def test_single_order_perfect_fit(self, base_truck):
        """Test caching performance for single order perfect fit."""
        return self._run_test_with_caching_measurement(
            super().test_single_order_perfect_fit,
            base_truck
        )
    
    def test_all_orders_exceed_capacity(self, base_truck):
        """Test caching performance when all orders exceed capacity."""
        return self._run_test_with_caching_measurement(
            super().test_all_orders_exceed_capacity,
            base_truck
        )
    
    def test_mixed_hazmat_compatibility(self, base_truck):
        """Test caching performance for mixed hazmat compatibility."""
        return self._run_test_with_caching_measurement(
            super().test_mixed_hazmat_compatibility,
            base_truck
        )
    
    def test_complex_time_windows(self, base_truck):
        """Test caching performance for complex time windows."""
        return self._run_test_with_caching_measurement(
            super().test_complex_time_windows,
            base_truck
        )
    
    def test_density_tradeoff(self, base_truck):
        """Test caching performance for density tradeoff."""
        return self._run_test_with_caching_measurement(
            super().test_density_tradeoff,
            base_truck
        )
    
    def test_performance_20_orders(self, base_truck):
        """Test caching performance with 20 orders."""
        return self._run_test_with_caching_measurement(
            super().test_performance_20_orders,
            base_truck
        )
    
    def test_maximum_22_orders_performance(self, base_truck):
        """Test caching performance with maximum 22 orders."""
        return self._run_test_with_caching_measurement(
            super().test_maximum_22_orders_performance,
            base_truck
        )
    
    def test_all_compatible_optimal(self, base_truck):
        """Test caching performance when all orders are compatible."""
        return self._run_test_with_caching_measurement(
            super().test_all_compatible_optimal,
            base_truck
        )
    
    def test_high_value_low_weight(self, base_truck):
        """Test caching performance for high-value, low-weight orders."""
        return self._run_test_with_caching_measurement(
            super().test_high_value_low_weight,
            base_truck
        )
    
    def test_mixed_compatibility_groups(self, base_truck):
        """Test caching performance for mixed compatibility groups."""
        return self._run_test_with_caching_measurement(
            super().test_mixed_compatibility_groups,
            base_truck
        )
    
    def test_utilization_metrics(self, base_truck):
        """Test caching performance for utilization metrics."""
        return self._run_test_with_caching_measurement(
            super().test_utilization_metrics,
            base_truck
        )
    
    def test_concurrent_pickup_delivery(self, base_truck):
        """Test caching performance for concurrent pickup/delivery."""
        return self._run_test_with_caching_measurement(
            super().test_concurrent_pickup_delivery,
            base_truck
        )
    
    def test_boundary_conditions(self, base_truck):
        """Test caching performance for boundary conditions."""
        return self._run_test_with_caching_measurement(
            super().test_boundary_conditions,
            base_truck
        )
    
    # Test cache-specific scenarios
    
    def test_identical_requests_produce_same_result(self, base_truck):
        """Test that identical requests produce identical results (cache hit)."""
        request = {
            "truck": base_truck,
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
        
        
        app.state.cache_manager.clear_all("optimization:*")
        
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
    
    def test_different_requests_produce_different_cache_entries(self, base_truck):
        """Test that different requests don't hit cache."""
        request1 = {
            "truck": base_truck,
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
            "truck": base_truck,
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
        
        app.state.cache_manager.clear_all("optimization:*")
        
        # First request
        response1 = client.post("/api/v1/load-optimizer/optimize", json=request1)
        assert response1.status_code == 200
        
        # Second different request - should be cache miss
        start = time.time()
        client.post("/api/v1/load-optimizer/optimize", json=request2)
        end = time.time()
        time_different = (end - start) * 1000
        
        # Third identical to second - should be cache hit
        start = time.time()
        client.post("/api/v1/load-optimizer/optimize", json=request2)
        end = time.time()
        time_same = (end - start) * 1000
        
        print(f"\nCache test - Different vs Same requests:")
        print(f"Different request: {time_different:.2f}ms")
        print(f"Same request: {time_same:.2f}ms")
        
        # Same request should be faster due to cache
        assert time_same < time_different, f"Cache not distinguishing requests: {time_same:.2f}ms >= {time_different:.2f}ms"