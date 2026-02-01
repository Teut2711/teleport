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
    redis_client = RedisClient("redis://localhost:6379")
    app.state.cache_manager = OptimizationCacheService(redis_client)
    yield
    # Cleanup if needed


client = TestClient(app)


class TestLoadOptimizerAPI:
    
    @pytest.fixture
    def sample_request(self):
        base_date = date(2025, 12, 1)
        return {
            "truck": {
                "id": "truck-123",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
            "orders": [
                {
                    "id": "ord-001",
                    "payout_cents": 250000,
                    "weight_lbs": 18000,
                    "volume_cuft": 1200,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=4)).isoformat(),
                    "is_hazmat": False   # hazardous material
                },
                {
                    "id": "ord-002",
                    "payout_cents": 180000,
                    "weight_lbs": 12000,
                    "volume_cuft": 900,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=6)).isoformat(),
                    "is_hazmat": False
                }
            ]
        }
    
    def test_health_endpoint(self):
        response = client.get("/test")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}
    
    def test_optimize_success(self, sample_request):
        start_time = time.time()
        response = client.post("/api/v1/load-optimizer/optimize", json=sample_request)
        end_time = time.time()
        
        execution_time = (end_time - start_time) * 1000
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["truck_id"] == "truck-123"
        assert set(data["selected_order_ids"]) == {"ord-001", "ord-002"}
        assert data["total_payout_cents"] == 430000
        assert data["total_weight_lbs"] == 30000
        assert data["total_volume_cuft"] == 2100
        assert data["utilization_weight_percent"] == 68.18
        assert data["utilization_volume_percent"] == 70.0
        assert execution_time < 800
    
    def test_empty_orders(self):
        request = {
            "truck": {
                "id": "truck-123",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
            "orders": []
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        
        data = response.json()
        assert data["selected_order_ids"] == []
        assert data["total_payout_cents"] == 0
        assert data["total_weight_lbs"] == 0
        assert data["total_volume_cuft"] == 0
    
    def test_invalid_truck_capacity(self):
        request = {
            "truck": {
                "id": "truck-123",
                "max_weight_lbs": -1000,
                "max_volume_cuft": 3000
            },
            "orders": []
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 422
    
    def test_too_many_orders(self):
        base_date = date(2025, 12, 1)
        orders = []
        
        for i in range(23):
            orders.append({
                "id": f"ord-{i:03d}",
                "payout_cents": 100000,
                "weight_lbs": 1000,
                "volume_cuft": 100,
                "origin": "Los Angeles, CA",
                "destination": "Dallas, TX",
                "pickup_date": base_date.isoformat(),
                "delivery_date": (base_date + timedelta(days=4)).isoformat(),
                "is_hazmat": False
            })
        
        request = {
            "truck": {
                "id": "truck-123",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
            "orders": orders
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 422
    
    def test_incompatible_routes(self):
        base_date = date(2025, 12, 1)
        request = {
            "truck": {
                "id": "truck-123",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
            "orders": [
                {
                    "id": "ord-001",
                    "payout_cents": 250000,
                    "weight_lbs": 18000,
                    "volume_cuft": 1200,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=4)).isoformat(),
                    "is_hazmat": False
                },
                {
                    "id": "ord-002",
                    "payout_cents": 180000,
                    "weight_lbs": 12000,
                    "volume_cuft": 900,
                    "origin": "New York, NY",
                    "destination": "Chicago, IL",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=6)).isoformat(),
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        
        data = response.json()
        assert data["selected_order_ids"] == ["ord-001"]
        assert data["total_payout_cents"] == 250000
    
    def test_multiple_hazmat_orders(self):
        base_date = date(2025, 12, 1)
        request = {
            "truck": {
                "id": "truck-123",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
            "orders": [
                {
                    "id": "ord-001",
                    "payout_cents": 250000,
                    "weight_lbs": 18000,
                    "volume_cuft": 1200,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=4)).isoformat(),
                    "is_hazmat": True
                },
                {
                    "id": "ord-002",
                    "payout_cents": 180000,
                    "weight_lbs": 12000,
                    "volume_cuft": 900,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=6)).isoformat(),
                    "is_hazmat": True
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["selected_order_ids"]) == 1
        assert data["selected_order_ids"][0] in ["ord-001", "ord-002"]
    
    def test_performance_n22_orders_api(self):
        base_date = date(2025, 12, 1)
        orders = []
        
        for i in range(22):
            orders.append({
                "id": f"ord-{i:03d}",
                "payout_cents": 100000 + i * 10000,
                "weight_lbs": 1000 + i * 500,
                "volume_cuft": 100 + i * 50,
                "origin": "Los Angeles, CA",
                "destination": "Dallas, TX",
                "pickup_date": base_date.isoformat(),
                "delivery_date": (base_date + timedelta(days=5)).isoformat(),
                "is_hazmat": i == 0
            })
        
        request = {
            "truck": {
                "id": "truck-123",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
            "orders": orders
        }
        
        start_time = time.time()
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        end_time = time.time()
        
        execution_time = (end_time - start_time) * 1000
        
        assert response.status_code == 200
        assert execution_time < 800, f"API performance test failed: {execution_time:.2f}ms > 800ms"
        
        data = response.json()
        assert len(data["selected_order_ids"]) > 0
        assert data["total_weight_lbs"] <= 44000
        assert data["total_volume_cuft"] <= 3000
    
    def test_invalid_json(self):
        response = client.post("/api/v1/load-optimizer/optimize", json={"invalid": "data"})
        assert response.status_code == 422
    
    def test_missing_required_fields(self):
        request = {
            "truck": {
                "id": "truck-123"
            }
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 422
    
    def test_invalid_date_format(self):
        request = {
            "truck": {
                "id": "truck-123",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
            "orders": [
                {
                    "id": "ord-001",
                    "payout_cents": 250000,
                    "weight_lbs": 18000,
                    "volume_cuft": 1200,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": "invalid-date",
                    "delivery_date": "2025-12-05",
                    "is_hazmat": False
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 422
    
    def test_specific_user_payload(self):
        """Test with the specific payload provided by the user"""
        request = {
            "truck": {
                "id": "truck-123",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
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
                    "pickup_date": "2025-12-04",
                    "delivery_date": "2025-12-10",
                    "is_hazmat": False
                },
                {
                    "id": "ord-003",
                    "payout_cents": 320000,
                    "weight_lbs": 30000,
                    "volume_cuft": 1800,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": "2025-12-06",
                    "delivery_date": "2025-12-08",
                    "is_hazmat": True
                }
            ]
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=request)
        assert response.status_code == 200
        
        data = response.json()
        print(f"Response: {data}")
        
        # Assert the exact expected response
        assert data["truck_id"] == "truck-123"
        assert data["selected_order_ids"] == ["ord-001", "ord-002"]
        assert data["total_payout_cents"] == 430000
        assert data["total_weight_lbs"] == 30000
        assert data["total_volume_cuft"] == 2100
        assert data["utilization_weight_percent"] == 68.18
        assert data["utilization_volume_percent"] == 70.0
    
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
