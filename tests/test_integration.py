import pytest
import time
import asyncio
from datetime import date, timedelta
from fastapi.testclient import TestClient
from app.main import app
from app.strategies.factory import StrategyFactory
from app.cache.cache_service import OptimizationCacheService
from app.cache.redis_client import RedisClient
from app.models import Truck, OrderCreate


# Initialize app state for tests
@pytest.fixture(autouse=True)
def setup_app_state():
    redis_client = RedisClient("redis://localhost:6379")
    app.state.cache_manager = OptimizationCacheService(redis_client)
    yield
    # Cleanup if needed


class TestIntegration:
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    @pytest.fixture
    def complex_scenario_data(self):
        base_date = date(2025, 12, 1)
        return {
            "truck": {
                "id": "truck-complex",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
            "orders": [
                {
                    "id": "ord-001",
                    "payout_cents": 300000,
                    "weight_lbs": 15000,
                    "volume_cuft": 800,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=3)).isoformat(),
                    "is_hazmat": False
                },
                {
                    "id": "ord-002",
                    "payout_cents": 250000,
                    "weight_lbs": 12000,
                    "volume_cuft": 1000,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=5)).isoformat(),
                    "is_hazmat": False
                },
                {
                    "id": "ord-003",
                    "payout_cents": 400000,
                    "weight_lbs": 20000,
                    "volume_cuft": 1500,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=4)).isoformat(),
                    "is_hazmat": True
                },
                {
                    "id": "ord-004",
                    "payout_cents": 200000,
                    "weight_lbs": 10000,
                    "volume_cuft": 700,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=6)).isoformat(),
                    "is_hazmat": False
                },
                {
                    "id": "ord-005",
                    "payout_cents": 150000,
                    "weight_lbs": 8000,
                    "volume_cuft": 600,
                    "origin": "New York, NY",
                    "destination": "Chicago, IL",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=4)).isoformat(),
                    "is_hazmat": False
                }
            ]
        }
    
    def test_end_to_end_optimization(self, client, complex_scenario_data):
        start_time = time.time()
        response = client.post("/api/v1/load-optimizer/optimize", json=complex_scenario_data)
        end_time = time.time()
        
        execution_time = (end_time - start_time) * 1000
        
        assert response.status_code == 200
        assert execution_time < 800
        
        data = response.json()
        assert data["truck_id"] == "truck-complex"
        assert len(data["selected_order_ids"]) > 0
        assert data["total_weight_lbs"] <= 44000
        assert data["total_volume_cuft"] <= 3000
        
        hazmat_count = 0
        for order in complex_scenario_data["orders"]:
            if order["id"] in data["selected_order_ids"] and order["is_hazmat"]:
                hazmat_count += 1
        
        assert hazmat_count <= 1
    
    def test_cache_integration(self, client, complex_scenario_data):
        first_response = client.post("/api/v1/load-optimizer/optimize", json=complex_scenario_data)
        assert first_response.status_code == 200
        
        start_time = time.time()
        second_response = client.post("/api/v1/load-optimizer/optimize", json=complex_scenario_data)
        end_time = time.time()
        
        cached_response_time = (end_time - start_time) * 1000
        
        assert second_response.status_code == 200
        assert cached_response_time < 100
        assert first_response.json() == second_response.json()
    
    def test_optimizer_and_cache_consistency(self, complex_scenario_data):
        truck = Truck(**complex_scenario_data["truck"])
        orders = []
        for order_data in complex_scenario_data["orders"]:
            order_dict = order_data.copy()
            order_dict["pickup_date"] = date.fromisoformat(order_dict["pickup_date"])
            order_dict["delivery_date"] = date.fromisoformat(order_dict["delivery_date"])
            orders.append(OrderCreate(**order_dict))        
        strategy = StrategyFactory.create_strategy("dp_bitmask")
        redis_client = RedisClient("redis://localhost:6379")
        cache = OptimizationCacheService(redis_client)
        
        selected_ids, payout, weight, volume = strategy.optimize(truck, orders)
        
        # Convert NumPy types to Python types for JSON serialization
        payout = int(payout)
        weight = int(weight)
        volume = int(volume)
        
        result = {
            "truck_id": truck.id,
            "selected_order_ids": selected_ids,
            "total_payout_cents": payout,
            "total_weight_lbs": weight,
            "total_volume_cuft": volume,
            "utilization_weight_percent": round((weight / truck.max_weight_lbs) * 100, 2),
            "utilization_volume_percent": round((volume / truck.max_volume_cuft) * 100, 2)
        }
        
        cache.cache_optimization_result(truck, orders, result)
        cached_result = cache.get_cached_optimization_result(truck, orders)
        
        assert cached_result == result
    
    def test_stress_test_multiple_requests(self, client, complex_scenario_data):
        num_requests = 10
        response_times = []
        
        for i in range(num_requests):
            modified_data = complex_scenario_data.copy()
            modified_data["truck"]["id"] = f"truck-stress-{i}"
            
            start_time = time.time()
            response = client.post("/api/v1/load-optimizer/optimize", json=modified_data)
            end_time = time.time()
            
            response_times.append((end_time - start_time) * 1000)
            assert response.status_code == 200
        
        avg_response_time = sum(response_times) / len(response_times)
        max_response_time = max(response_times)
        
        assert avg_response_time < 800
        assert max_response_time < 1000
    
    def test_edge_case_empty_and_max_scenarios(self, client):
        empty_request = {
            "truck": {
                "id": "truck-empty",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
            "orders": []
        }
        
        response = client.post("/api/v1/load-optimizer/optimize", json=empty_request)
        assert response.status_code == 200
        
        data = response.json()
        assert data["selected_order_ids"] == []
        assert data["total_payout_cents"] == 0
        
        base_date = date(2025, 12, 1)
        max_orders_request = {
            "truck": {
                "id": "truck-max",
                "max_weight_lbs": 44000,
                "max_volume_cuft": 3000
            },
            "orders": [
                {
                    "id": f"ord-{i:03d}",
                    "payout_cents": 100000 + i * 1000,
                    "weight_lbs": 1000 + i * 100,
                    "volume_cuft": 100 + i * 10,
                    "origin": "Los Angeles, CA",
                    "destination": "Dallas, TX",
                    "pickup_date": base_date.isoformat(),
                    "delivery_date": (base_date + timedelta(days=5)).isoformat(),
                    "is_hazmat": i == 0
                }
                for i in range(22)
            ]
        }
        
        start_time = time.time()
        response = client.post("/api/v1/load-optimizer/optimize", json=max_orders_request)
        end_time = time.time()
        
        execution_time = (end_time - start_time) * 1000
        
        assert response.status_code == 200
        assert execution_time < 800
        
        data = response.json()
        assert len(data["selected_order_ids"]) > 0
        assert data["total_weight_lbs"] <= 44000
        assert data["total_volume_cuft"] <= 3000
    
    def test_concurrent_requests(self, client, complex_scenario_data):
        async def make_request(request_data):
            start_time = time.time()
            response = client.post("/api/v1/load-optimizer/optimize", json=request_data)
            end_time = time.time()
            return response, (end_time - start_time) * 1000
        
        async def run_concurrent_tests():
            tasks = []
            for i in range(5):
                data = complex_scenario_data.copy()
                data["truck"]["id"] = f"truck-concurrent-{i}"
                tasks.append(make_request(data))
            
            results = await asyncio.gather(*tasks)
            return results
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            results = loop.run_until_complete(run_concurrent_tests())
            
            for response, response_time in results:
                assert response.status_code == 200
                assert response_time < 1000
            
            response_data = [result[0].json() for result in results]
            assert len(set(data["truck_id"] for data in response_data)) == 5
            
        finally:
            loop.close()
