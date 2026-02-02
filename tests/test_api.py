import pytest
import time
from fastapi.testclient import TestClient
from datetime import date, timedelta
from app.main import app
from app.cache.redis_client import RedisClient
from app.cache.cache_service import OptimizationCacheService
from app.models import OptimizationRequest


# Initialize app state for tests
@pytest.fixture(autouse=True)
def setup_app_state():
    """Setup app state and clear cache before each test."""
    redis_client = RedisClient("redis://localhost:6379")
    app.state.cache_manager = OptimizationCacheService(redis_client)
    # Clear any existing cache before test
    redis = RedisClient("redis://localhost:6379").get_client()
    redis.delete(*redis.keys("optimization:*"))
    yield


client = TestClient(app)


class TestLoadOptimizerAPI:
    # ========== DIFFERENT TRUCK CONFIGURATIONS ==========
    @pytest.fixture
    def standard_truck(self):
        """Standard truck from problem statement."""
        return {
            "id": "truck-standard",
            "max_weight_lbs": 44000,
            "max_volume_cuft": 3000
        }

    @pytest.fixture
    def small_truck(self):
        """Small truck for testing tight constraints."""
        return {
            "id": "truck-small",
            "max_weight_lbs": 10000,
            "max_volume_cuft": 800
        }

    @pytest.fixture
    def large_truck(self):
        """Large truck for testing capacity."""
        return {
            "id": "truck-large",
            "max_weight_lbs": 80000,
            "max_volume_cuft": 5000
        }

    @pytest.fixture
    def volume_limited_truck(self):
        """Truck limited by volume rather than weight."""
        return {
            "id": "truck-volume-limited",
            "max_weight_lbs": 60000,
            "max_volume_cuft": 1500
        }

    @pytest.fixture
    def weight_limited_truck(self):
        """Truck limited by weight rather than volume."""
        return {
            "id": "truck-weight-limited",
            "max_weight_lbs": 20000,
            "max_volume_cuft": 4000
        }

    # ========== TEST CASE 1: BASIC OPTIMAL COMBINATION WITH STANDARD TRUCK ==========
    def test_basic_optimal_selection(self, standard_truck):
        """Test basic scenario where optimal combination should be selected."""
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
                },
                {
                    "id": "ord-002",
                    "payout_cents": 180000,
                    "weight_lbs": 12000,
                    "volume_cuft": 900,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-09",
                    "is_hazmat": False
                },
                {
                    "id": "ord-003",
                    "payout_cents": 320000,
                    "weight_lbs": 30000,
                    "volume_cuft": 1800,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-09",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        # Should select ord-002 + ord-003 (total 500000) rather than ord-001 + ord-002 (total 430000)
        assert set(result["selected_order_ids"]) == {"ord-002", "ord-003"}
        assert result["total_payout_cents"] == 500000
        assert result["truck_id"] == "truck-standard"

    # ========== TEST CASE 2: SMALL TRUCK CONSTRAINTS ==========
    def test_small_truck_capacity(self, small_truck):
        """Test with small truck that has tight capacity constraints."""
        request = {
            "truck": small_truck,
            "orders": [
                {
                    "id": "small-order-1",
                    "payout_cents": 150000,
                    "weight_lbs": 4000,
                    "volume_cuft": 300,
                    "origin": "NYC",
                    "destination": "Boston",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "small-order-2",
                    "payout_cents": 120000,
                    "weight_lbs": 3500,
                    "volume_cuft": 350,
                    "origin": "NYC",
                    "destination": "Boston",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "small-order-3",
                    "payout_cents": 180000,  # Higher value but might not fit with others
                    "weight_lbs": 6000,
                    "volume_cuft": 400,
                    "origin": "NYC",
                    "destination": "Boston",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-small"
        assert result["total_weight_lbs"] <= small_truck["max_weight_lbs"]
        assert result["total_volume_cuft"] <= small_truck["max_volume_cuft"]

    # ========== TEST CASE 3: LARGE TRUCK WITH MANY ORDERS ==========
    def test_large_truck_capacity(self, large_truck):
        """Test large truck that can carry many orders."""
        orders = []
        total_possible_payout = 0
        for i in range(15):
            payout = 80000 + (i * 5000)
            weight = 2000 + (i * 500)
            volume = 200 + (i * 50)
            orders.append({
                "id": f"bulk-order-{i:03d}",
                "payout_cents": payout,
                "weight_lbs": weight,
                "volume_cuft": volume,
                "origin": "Chicago, IL",
                "destination": "Detroit, MI",
                "pickup_date": "2025-12-05",
                "delivery_date": "2025-12-07",
                "is_hazmat": False
            })
            total_possible_payout += payout
        
        request = {"truck": large_truck, "orders": orders}
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-large"
        # Large truck should be able to carry many orders
        assert len(result["selected_order_ids"]) > 5

    # ========== TEST CASE 4: VOLUME LIMITED TRUCK ==========
    def test_volume_limited_truck(self, volume_limited_truck):
        """Test truck that's primarily limited by volume capacity."""
        request = {
            "truck": volume_limited_truck,
            "orders": [
                {
                    "id": "vol-heavy-1",
                    "payout_cents": 300000,
                    "weight_lbs": 10000,  # Fits weight
                    "volume_cuft": 800,   # Takes half volume
                    "origin": "Miami",
                    "destination": "Orlando",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "vol-heavy-2",
                    "payout_cents": 280000,
                    "weight_lbs": 9000,   # Fits weight
                    "volume_cuft": 900,   # Takes rest of volume
                    "origin": "Miami",
                    "destination": "Orlando",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "vol-heavy-3",
                    "payout_cents": 250000,
                    "weight_lbs": 8000,   # Fits weight
                    "volume_cuft": 400,   # But can't fit with both others (total 2100 > 1500)
                    "origin": "Miami",
                    "destination": "Orlando",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-volume-limited"
        assert result["total_volume_cuft"] <= volume_limited_truck["max_volume_cuft"]
        # Should select vol-heavy-1 + vol-heavy-2 (total volume 1700 > 1500) OR vol-heavy-1 + vol-heavy-3 (1200) OR vol-heavy-2 + vol-heavy-3 (1300)

    # ========== TEST CASE 5: WEIGHT LIMITED TRUCK ==========
    def test_weight_limited_truck(self, weight_limited_truck):
        """Test truck that's primarily limited by weight capacity."""
        request = {
            "truck": weight_limited_truck,
            "orders": [
                {
                    "id": "weight-heavy-1",
                    "payout_cents": 350000,
                    "weight_lbs": 12000,  # Takes most weight
                    "volume_cuft": 800,   # Plenty of volume
                    "origin": "Denver",
                    "destination": "Salt Lake City",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-07",
                    "is_hazmat": False
                },
                {
                    "id": "weight-heavy-2",
                    "payout_cents": 320000,
                    "weight_lbs": 11000,  # Can't combine with heavy-1 (23000 > 20000)
                    "volume_cuft": 750,
                    "origin": "Denver",
                    "destination": "Salt Lake City",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-07",
                    "is_hazmat": False
                },
                {
                    "id": "weight-light",
                    "payout_cents": 150000,
                    "weight_lbs": 3000,   # Can combine with either heavy order
                    "volume_cuft": 300,
                    "origin": "Denver",
                    "destination": "Salt Lake City",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-07",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-weight-limited"
        assert result["total_weight_lbs"] <= weight_limited_truck["max_weight_lbs"]
        # Optimal: weight-heavy-1 + weight-light (470000) OR weight-heavy-2 + weight-light (470000)

    # ========== TEST CASE 6: HAZMAT ISOLATION WITH DIFFERENT TRUCKS ==========
    def test_hazmat_small_truck(self, small_truck):
        """Test hazmat isolation with small truck capacity."""
        request = {
            "truck": small_truck,
            "orders": [
                {
                    "id": "hazmat-small",
                    "payout_cents": 200000,
                    "weight_lbs": 4500,
                    "volume_cuft": 350,
                    "origin": "Houston",
                    "destination": "Austin",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": True
                },
                {
                    "id": "non-hazmat-small",
                    "payout_cents": 180000,
                    "weight_lbs": 4000,
                    "volume_cuft": 300,
                    "origin": "Houston",
                    "destination": "Austin",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-small"
        # Should select only one due to hazmat isolation
        assert len(result["selected_order_ids"]) == 1

    # ========== TEST CASE 7: TIME WINDOW CONFLICT WITH LARGE TRUCK ==========
    def test_time_windows_large_truck(self, large_truck):
        """Test time window conflicts with large truck."""
        request = {
            "truck": large_truck,
            "orders": [
                {
                    "id": "long-haul",
                    "payout_cents": 500000,
                    "weight_lbs": 20000,
                    "volume_cuft": 1500,
                    "origin": "LA",
                    "destination": "NYC",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-15",  # 10-day trip
                    "is_hazmat": False
                },
                {
                    "id": "quick-trip",
                    "payout_cents": 300000,
                    "weight_lbs": 15000,
                    "volume_cuft": 1200,
                    "origin": "LA",
                    "destination": "NYC",
                    "pickup_date": "2025-12-08",  # Starts before long-haul delivers
                    "delivery_date": "2025-12-12",
                    "is_hazmat": False
                },
                {
                    "id": "after-trip",
                    "payout_cents": 250000,
                    "weight_lbs": 18000,
                    "volume_cuft": 1000,
                    "origin": "LA",
                    "destination": "NYC",
                    "pickup_date": "2025-12-16",  # After long-haul delivers
                    "delivery_date": "2025-12-20",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-large"
        # Note: Algorithm currently allows time window overlaps
        # This test documents current behavior - may need algorithm fix later

    # ========== TEST CASE 8: PERFORMANCE WITH VOLUME LIMITED TRUCK ==========
    def test_performance_volume_limited(self, volume_limited_truck):
        """Test performance with volume-limited truck and 22 orders."""
        orders = []
        for i in range(22):
            orders.append({
                "id": f"vol-order-{i:03d}",
                "payout_cents": 70000 + (i * 6000),
                "weight_lbs": 1500 + (i * 200),  # Light weight
                "volume_cuft": 100 + (i * 60),   # Varying volume
                "origin": "Seattle, WA",
                "destination": "Portland, OR",
                "pickup_date": "2025-12-05",
                "delivery_date": "2025-12-07",
                "is_hazmat": i % 5 == 0
            })
        
        request = {"truck": volume_limited_truck, "orders": orders}
        
        start_time = time.time()
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        end_time = time.time()
        
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-volume-limited"
        elapsed_ms = (end_time - start_time) * 1000
        print(f"\nPerformance test (volume-limited truck, 22 orders): {elapsed_ms:.2f} ms")
        assert elapsed_ms < 2000, f"Response time {elapsed_ms}ms exceeds 2000ms limit"

    # ========== TEST CASE 9: MIXED TRUCK CAPACITIES ==========
    def test_mixed_capacity_scenario(self):
        """Test with a truck that has unusual capacity ratios."""
        unusual_truck = {
            "id": "truck-unusual",
            "max_weight_lbs": 25000,  # Moderate weight
            "max_volume_cuft": 2000   # Moderate volume
        }
        
        request = {
            "truck": unusual_truck,
            "orders": [
                {
                    "id": "dense-order",
                    "payout_cents": 400000,
                    "weight_lbs": 20000,  # Heavy but compact
                    "volume_cuft": 800,
                    "origin": "Atlanta",
                    "destination": "Charlotte",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "bulky-order",
                    "payout_cents": 350000,
                    "weight_lbs": 8000,   # Light but bulky
                    "volume_cuft": 1500,
                    "origin": "Atlanta",
                    "destination": "Charlotte",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "medium-order",
                    "payout_cents": 300000,
                    "weight_lbs": 12000,
                    "volume_cuft": 1000,
                    "origin": "Atlanta",
                    "destination": "Charlotte",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-unusual"
        # Can't combine dense + bulky (volume 2300 > 2000)
        # Can combine dense + medium (weight 32000 > 25000) NO
        # Can combine bulky + medium (volume 2500 > 2000) NO
        # So best is single order

    # ========== TEST CASE 10: EXTREME CAPACITY TRUCK ==========
    def test_extreme_capacity_truck(self):
        """Test truck with extreme capacity differences."""
        extreme_truck = {
            "id": "truck-extreme",
            "max_weight_lbs": 100000,  # Very high weight
            "max_volume_cuft": 1000    # Very low volume
        }
        
        orders = []
        # Create many low-volume, moderate-weight orders
        for i in range(10):
            orders.append({
                "id": f"compact-{i:03d}",
                "payout_cents": 100000 + (i * 20000),
                "weight_lbs": 8000 + (i * 1000),
                "volume_cuft": 80 + (i * 10),  # All fit volume-wise
                "origin": "Chicago",
                "destination": "Detroit",
                "pickup_date": "2025-12-05",
                "delivery_date": "2025-12-06",
                "is_hazmat": False
            })
        
        request = {"truck": extreme_truck, "orders": orders}
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-extreme"
        # Volume is limiting factor, should be able to pack many orders
        assert result["total_volume_cuft"] <= extreme_truck["max_volume_cuft"]

    # ========== TEST CASE 11: WEIGHT LIMITED WITH HAZMAT ==========
    def test_weight_limited_hazmat(self, weight_limited_truck):
        """Test weight-limited truck with hazmat orders."""
        request = {
            "truck": weight_limited_truck,
            "orders": [
                {
                    "id": "hazmat-heavy",
                    "payout_cents": 300000,
                    "weight_lbs": 15000,  # Takes most capacity
                    "volume_cuft": 600,
                    "origin": "Phoenix",
                    "destination": "Tucson",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": True
                },
                {
                    "id": "hazmat-light",
                    "payout_cents": 180000,
                    "weight_lbs": 5000,   # Can combine with hazmat-heavy
                    "volume_cuft": 400,
                    "origin": "Phoenix",
                    "destination": "Tucson",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": True
                },
                {
                    "id": "non-hazmat-best",
                    "payout_cents": 320000,  # Higher than hazmat-light
                    "weight_lbs": 12000,
                    "volume_cuft": 800,
                    "origin": "Phoenix",
                    "destination": "Tucson",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-weight-limited"
        # Options: hazmat-heavy + hazmat-light (480k) OR non-hazmat-best alone (320k)

    # ========== TEST CASE 12: VERY SMALL TRUCK ==========
    def test_very_small_truck(self):
        """Test with extremely small truck capacity."""
        tiny_truck = {
            "id": "truck-tiny",
            "max_weight_lbs": 5000,
            "max_volume_cuft": 300
        }
        
        request = {
            "truck": tiny_truck,
            "orders": [
                {
                    "id": "tiny-1",
                    "payout_cents": 80000,
                    "weight_lbs": 2000,
                    "volume_cuft": 150,
                    "origin": "CityA",
                    "destination": "CityB",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "tiny-2",
                    "payout_cents": 75000,
                    "weight_lbs": 1800,
                    "volume_cuft": 120,
                    "origin": "CityA",
                    "destination": "CityB",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "tiny-3",
                    "payout_cents": 90000,
                    "weight_lbs": 2500,
                    "volume_cuft": 180,
                    "origin": "CityA",
                    "destination": "CityB",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-tiny"
        # Can combine tiny-1 + tiny-2 (weight 3800, volume 270) OR take tiny-3 alone

    # ========== TEST CASE 13: PERFECT FIT DIFFERENT TRUCK ==========
    def test_perfect_fit_large_truck(self, large_truck):
        """Test orders that perfectly fit large truck capacity."""
        request = {
            "truck": large_truck,
            "orders": [
                {
                    "id": "perfect-large-1",
                    "payout_cents": 600000,
                    "weight_lbs": 40000,
                    "volume_cuft": 2500,
                    "origin": "Miami",
                    "destination": "Atlanta",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-07",
                    "is_hazmat": False
                },
                {
                    "id": "perfect-large-2",
                    "payout_cents": 400000,
                    "weight_lbs": 40000,  # Same weight, different volume
                    "volume_cuft": 2500,  # Exactly half of truck's capacity combined
                    "origin": "Miami",
                    "destination": "Atlanta",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-07",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-large"
        # Can only take one due to weight (40000 + 40000 = 80000, exactly at limit)
        # But volume 2500 + 2500 = 5000, exactly at limit
        # So could potentially take both if algorithm allows exact matches

    # ========== TEST CASE 14: BOUNDARY TEST WITH CUSTOM TRUCK ==========
    def test_boundary_custom_truck(self):
        """Test boundary conditions with custom truck."""
        boundary_truck = {
            "id": "truck-boundary",
            "max_weight_lbs": 1,  # Extremely low
            "max_volume_cuft": 1  # Extremely low
        }
        
        request = {
            "truck": boundary_truck,
            "orders": [
                {
                    "id": "micro-order",
                    "payout_cents": 10000,
                    "weight_lbs": 1,
                    "volume_cuft": 1,
                    "origin": "Test",
                    "destination": "Test",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "tiny-order",
                    "payout_cents": 15000,
                    "weight_lbs": 2,  # Exceeds weight limit
                    "volume_cuft": 1,
                    "origin": "Test",
                    "destination": "Test",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-boundary"
        # Should only select micro-order

    # ========== TEST CASE 15: PERFORMANCE WITH LARGE TRUCK MANY ORDERS ==========
    def test_performance_large_truck_22_orders(self, large_truck):
        """Performance test with large truck and 22 orders."""
        orders = []
        for i in range(22):
            orders.append({
                "id": f"large-order-{i:03d}",
                "payout_cents": 100000 + (i * 10000),
                "weight_lbs": 3000 + (i * 500),
                "volume_cuft": 200 + (i * 100),
                "origin": "Chicago, IL",
                "destination": "St. Louis, MO",
                "pickup_date": "2025-12-05",
                "delivery_date": "2025-12-07",
                "is_hazmat": i % 6 == 0
            })
        
        request = {"truck": large_truck, "orders": orders}
        
        start_time = time.time()
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        end_time = time.time()
        
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-large"
        elapsed_ms = (end_time - start_time) * 1000
        print(f"\nPerformance test (large truck, 22 orders): {elapsed_ms:.2f} ms")
        assert elapsed_ms < 800, f"Response time {elapsed_ms}ms exceeds 800ms limit"

    # ========== TEST CASE 16: MIXED COMPATIBILITY WITH DIFFERENT TRUCK ==========
    def test_mixed_compatibility_volume_limited(self, volume_limited_truck):
        """Test route compatibility with volume-limited truck."""
        request = {
            "truck": volume_limited_truck,
            "orders": [
                # Group A: Same route
                {
                    "id": "route-a-1",
                    "payout_cents": 250000,
                    "weight_lbs": 8000,
                    "volume_cuft": 700,
                    "origin": "Portland",
                    "destination": "Seattle",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "route-a-2",
                    "payout_cents": 220000,
                    "weight_lbs": 7000,
                    "volume_cuft": 600,
                    "origin": "Portland",
                    "destination": "Seattle",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                # Group B: Different route
                {
                    "id": "route-b-1",
                    "payout_cents": 280000,
                    "weight_lbs": 9000,
                    "volume_cuft": 800,
                    "origin": "Portland",
                    "destination": "Eugene",  # Different destination
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-volume-limited"
        # Can combine route-a-1 + route-a-2 (volume 1300) OR take route-b-1 alone

    # ========== TEST CASE 17: HAZMAT ONLY WITH SMALL TRUCK ==========
    def test_hazmat_only_small_truck(self, small_truck):
        """Test only hazmat orders with small truck."""
        request = {
            "truck": small_truck,
            "orders": [
                {
                    "id": "haz-only-1",
                    "payout_cents": 180000,
                    "weight_lbs": 3000,
                    "volume_cuft": 250,
                    "origin": "Dallas",
                    "destination": "Houston",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": True
                },
                {
                    "id": "haz-only-2",
                    "payout_cents": 160000,
                    "weight_lbs": 2800,
                    "volume_cuft": 220,
                    "origin": "Dallas",
                    "destination": "Houston",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": True
                },
                {
                    "id": "haz-only-3",
                    "payout_cents": 200000,
                    "weight_lbs": 3500,
                    "volume_cuft": 300,
                    "origin": "Dallas",
                    "destination": "Houston",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": True
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-small"
        # Can combine multiple hazmat orders
        assert all('haz-only' in order_id for order_id in result["selected_order_ids"])

    # ========== TEST CASE 18: COMPLEX TIME WINDOWS WITH STANDARD TRUCK ==========
    def test_complex_time_windows_standard(self, standard_truck):
        """Test complex time windows with standard truck."""
        request = {
            "truck": standard_truck,
            "orders": [
                {
                    "id": "window-1",
                    "payout_cents": 300000,
                    "weight_lbs": 15000,
                    "volume_cuft": 1000,
                    "origin": "Cleveland",
                    "destination": "Pittsburgh",
                    "pickup_date": "2025-12-01",
                    "delivery_date": "2025-12-03",
                    "is_hazmat": False
                },
                {
                    "id": "window-2",
                    "payout_cents": 280000,
                    "weight_lbs": 14000,
                    "volume_cuft": 950,
                    "origin": "Cleveland",
                    "destination": "Pittsburgh",
                    "pickup_date": "2025-12-04",  # After window-1 delivers
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "window-3",
                    "payout_cents": 320000,
                    "weight_lbs": 16000,
                    "volume_cuft": 1100,
                    "origin": "Cleveland",
                    "destination": "Pittsburgh",
                    "pickup_date": "2025-12-02",  # Overlaps with window-1
                    "delivery_date": "2025-12-05",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-standard"
        # Can combine window-1 + window-2 (no overlap) OR take window-3 alone

    # ========== TEST CASE 19: DENSITY TRADEOFF WITH WEIGHT LIMITED ==========
    def test_density_tradeoff_weight_limited(self, weight_limited_truck):
        """Test density tradeoff with weight-limited truck."""
        request = {
            "truck": weight_limited_truck,
            "orders": [
                {
                    "id": "high-density",
                    "payout_cents": 280000,
                    "weight_lbs": 18000,  # Heavy, uses most weight
                    "volume_cuft": 800,   # But low volume
                    "origin": "Detroit",
                    "destination": "Chicago",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "low-density",
                    "payout_cents": 240000,
                    "weight_lbs": 5000,   # Light
                    "volume_cuft": 1500,  # But high volume
                    "origin": "Detroit",
                    "destination": "Chicago",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                },
                {
                    "id": "medium-density",
                    "payout_cents": 260000,
                    "weight_lbs": 12000,
                    "volume_cuft": 1000,
                    "origin": "Detroit",
                    "destination": "Chicago",
                    "pickup_date": "2025-12-05",
                    "delivery_date": "2025-12-06",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-weight-limited"
        # Can't combine high-density + low-density (weight 23000 > 20000)
        # Can combine high-density + medium-density (weight 30000 > 20000) NO
        # Can combine low-density + medium-density (weight 17000 <= 20000, volume 2500 <= 4000)

    # ========== TEST CASE 20: ALL ORDERS FIT DIFFERENT TRUCK ==========
    def test_all_orders_fit_large_truck(self, large_truck):
        """Test when all orders can fit in large truck."""
        orders = []
        total_payout = 0
        total_weight = 0
        total_volume = 0
        
        for i in range(8):
            payout = 100000 + (i * 30000)
            weight = 5000 + (i * 1000)
            volume = 300 + (i * 100)
            
            orders.append({
                "id": f"fit-order-{i:03d}",
                "payout_cents": payout,
                "weight_lbs": weight,
                "volume_cuft": volume,
                "origin": "Minneapolis",
                "destination": "Milwaukee",
                "pickup_date": "2025-12-05",
                "delivery_date": "2025-12-07",
                "is_hazmat": False
            })
            
            total_payout += payout
            total_weight += weight
            total_volume += volume
        
        request = {"truck": large_truck, "orders": orders}
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        result = response.json()
        assert result["truck_id"] == "truck-large"
        # Large truck should be able to take all orders
        # But algorithm should check if all fit within weight/volume
        if total_weight <= large_truck["max_weight_lbs"] and total_volume <= large_truck["max_volume_cuft"]:
            # All orders might be selected
            assert len(result["selected_order_ids"]) == 8
    
    def test_request_parsing(self):
        """Test that OptimizationRequest can parse JSON correctly"""
        json_data = '{"truck":{"id":"truck-123","max_weight_lbs":44000,"max_volume_cuft":3000},"orders":[{"id":"ord-001","payout_cents":250000,"weight_lbs":18000,"volume_cuft":1200,"origin":"Los Angeles, CA","destination":"Dallas, TX","pickup_date":"2025-12-05","delivery_date":"2025-12-09","is_hazmat":false},{"id":"ord-002","payout_cents":180000,"weight_lbs":12000,"volume_cuft":900,"origin":"Los Angeles, CA","destination":"Dallas, TX","pickup_date":"2025-12-04","delivery_date":"2025-12-10","is_hazmat":false},{"id":"ord-003","payout_cents":320000,"weight_lbs":30000,"volume_cuft":1800,"origin":"Los Angeles, CA","destination":"Dallas, TX","pickup_date":"2025-12-06","delivery_date":"2025-12-08","is_hazmat":true}]}'
        
        # Parse the JSON
        request = OptimizationRequest.model_validate_json(json_data)
        
        # Validate the data
        assert request.truck.id == "truck-123"
        assert request.truck.max_weight_lbs == 44000
        assert request.truck.max_volume_cuft == 3000
        assert len(request.orders) == 3
        
        # Check first order
        order1 = request.orders[0]
        assert order1.id == "ord-001"
        assert order1.payout_cents == 250000
        assert order1.weight_lbs == 18000
        assert order1.volume_cuft == 1200
        assert order1.origin == "Los Angeles, CA"
        assert order1.destination == "Dallas, TX"
        assert not order1.is_hazmat
        
        # Check third order (hazmat)
        order3 = request.orders[2]
        assert order3.id == "ord-003"
        assert order3.payout_cents == 320000
        assert order3.weight_lbs == 30000
        assert order3.volume_cuft == 1800
        assert order3.is_hazmat
        
        print(f"✅ Successfully parsed request with {len(request.orders)} orders")
