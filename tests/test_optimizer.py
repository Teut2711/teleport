import pytest
import time
from datetime import date, timedelta
from app.optimizer import LoadOptimizer
from app.models import Truck, Order


class TestLoadOptimizer:
    
    @pytest.fixture
    def sample_truck(self):
        return Truck(
            id="truck-123",
            max_weight_lbs=44000,
            max_volume_cuft=3000
        )
    
    @pytest.fixture
    def compatible_orders(self):
        base_date = date(2025, 12, 1)
        return [
            Order(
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
            Order(
                id="ord-002",
                payout_cents=180000,
                weight_lbs=12000,
                volume_cuft=900,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=6),
                is_hazmat=False
            ),
            Order(
                id="ord-003",
                payout_cents=320000,
                weight_lbs=30000,
                volume_cuft=1800,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date + timedelta(days=1),
                delivery_date=base_date + timedelta(days=3),
                is_hazmat=True
            )
        ]
    
    @pytest.fixture
    def incompatible_orders(self):
        base_date = date(2025, 12, 1)
        return [
            Order(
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
            Order(
                id="ord-002",
                payout_cents=180000,
                weight_lbs=12000,
                volume_cuft=900,
                origin="New York, NY",
                destination="Chicago, IL",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=6),
                is_hazmat=False
            )
        ]
    
    def test_empty_orders(self, sample_truck):
        optimizer = LoadOptimizer(sample_truck, [])
        selected_ids, payout, weight, volume = optimizer.optimize()
        
        assert selected_ids == []
        assert payout == 0
        assert weight == 0
        assert volume == 0
    
    def test_compatible_orders_optimization(self, sample_truck, compatible_orders):
        optimizer = LoadOptimizer(sample_truck, compatible_orders)
        selected_ids, payout, weight, volume = optimizer.optimize()
        
        assert selected_ids == ["ord-001", "ord-002"]
        assert payout == 430000
        assert weight == 30000
        assert volume == 2100
    
    def test_incompatible_routes_filtered(self, sample_truck, incompatible_orders):
        optimizer = LoadOptimizer(sample_truck, incompatible_orders)
        selected_ids, payout, weight, volume = optimizer.optimize()
        
        assert selected_ids == ["ord-001"]
        assert payout == 250000
        assert weight == 18000
        assert volume == 1200
    
    def test_hazmat_isolation(self, sample_truck):
        base_date = date(2025, 12, 1)
        hazmat_orders = [
            Order(
                id="ord-001",
                payout_cents=250000,
                weight_lbs=18000,
                volume_cuft=1200,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=4),
                is_hazmat=True
            ),
            Order(
                id="ord-002",
                payout_cents=180000,
                weight_lbs=12000,
                volume_cuft=900,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=6),
                is_hazmat=True
            )
        ]
        
        optimizer = LoadOptimizer(sample_truck, hazmat_orders)
        selected_ids, payout, weight, volume = optimizer.optimize()
        
        assert len(selected_ids) == 1
        assert selected_ids[0] in ["ord-001", "ord-002"]
    
    def test_weight_constraint(self, sample_truck):
        base_date = date(2025, 12, 1)
        heavy_orders = [
            Order(
                id="ord-001",
                payout_cents=500000,
                weight_lbs=50000,
                volume_cuft=1000,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=4),
                is_hazmat=False
            )
        ]
        
        optimizer = LoadOptimizer(sample_truck, heavy_orders)
        selected_ids, payout, weight, volume = optimizer.optimize()
        
        assert selected_ids == []
        assert payout == 0
    
    def test_volume_constraint(self, sample_truck):
        base_date = date(2025, 12, 1)
        bulky_orders = [
            Order(
                id="ord-001",
                payout_cents=500000,
                weight_lbs=10000,
                volume_cuft=5000,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=4),
                is_hazmat=False
            )
        ]
        
        optimizer = LoadOptimizer(sample_truck, bulky_orders)
        selected_ids, payout, weight, volume = optimizer.optimize()
        
        assert selected_ids == []
        assert payout == 0
    
    def test_performance_n22_orders(self, sample_truck):
        base_date = date(2025, 12, 1)
        orders = []
        
        for i in range(22):
            orders.append(Order(
                id=f"ord-{i:03d}",
                payout_cents=100000 + i * 10000,
                weight_lbs=1000 + i * 500,
                volume_cuft=100 + i * 50,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=5),
                is_hazmat=i == 0
            ))
        
        optimizer = LoadOptimizer(sample_truck, orders)
        
        start_time = time.time()
        selected_ids, payout, weight, volume = optimizer.optimize()
        end_time = time.time()
        
        execution_time = (end_time - start_time) * 1000
        
        assert execution_time < 800, f"Performance test failed: {execution_time:.2f}ms > 800ms"
        assert len(selected_ids) > 0
        assert weight <= sample_truck.max_weight_lbs
        assert volume <= sample_truck.max_volume_cuft
    
    def test_max_revenue_selection(self, sample_truck):
        base_date = date(2025, 12, 1)
        orders = [
            Order(
                id="ord-001",
                payout_cents=300000,
                weight_lbs=20000,
                volume_cuft=1500,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=4),
                is_hazmat=False
            ),
            Order(
                id="ord-002",
                payout_cents=200000,
                weight_lbs=15000,
                volume_cuft=1000,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=4),
                is_hazmat=False
            ),
            Order(
                id="ord-003",
                payout_cents=250000,
                weight_lbs=18000,
                volume_cuft=1200,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date,
                delivery_date=base_date + timedelta(days=4),
                is_hazmat=False
            )
        ]
        
        optimizer = LoadOptimizer(sample_truck, orders)
        selected_ids, payout, weight, volume = optimizer.optimize()
        
        assert payout == 450000
        assert set(selected_ids) == {"ord-001", "ord-002"}
    
    def test_time_window_conflicts(self, sample_truck):
        base_date = date(2025, 12, 1)
        conflicting_orders = [
            Order(
                id="ord-001",
                payout_cents=250000,
                weight_lbs=18000,
                volume_cuft=1200,
                origin="Los Angeles, CA",
                destination="Dallas, TX",
                pickup_date=base_date + timedelta(days=2),
                delivery_date=base_date + timedelta(days=1),
                is_hazmat=False
            )
        ]
        
        optimizer = LoadOptimizer(sample_truck, conflicting_orders)
        selected_ids, payout, weight, volume = optimizer.optimize()
        
        assert selected_ids == ["ord-001"]
        assert payout == 250000
