"""
Test script to validate OptimizationRequest parsing
"""
from app.models import OptimizationRequest

def test_request_parsing():
    """Test that OptimizationRequest can parse the JSON correctly"""
    
    json_data = '{"truck":{"id":"truck-123","max_weight_lbs":44000,"max_volume_cuft":3000},"orders":[{"id":"ord-001","payout_cents":250000,"weight_lbs":18000,"volume_cuft":1200,"origin":"Los Angeles, CA","destination":"Dallas, TX","pickup_date":"2025-12-05","delivery_date":"2025-12-09","is_hazmat":false},{"id":"ord-002","payout_cents":180000,"weight_lbs":12000,"volume_cuft":900,"origin":"Los Angeles, CA","destination":"Dallas, TX","pickup_date":"2025-12-04","delivery_date":"2025-12-10","is_hazmat":false},{"id":"ord-003","payout_cents":320000,"weight_lbs":30000,"volume_cuft":1800,"origin":"Los Angeles, CA","destination":"Dallas, TX","pickup_date":"2025-12-06","delivery_date":"2025-12-08","is_hazmat":true}]}'
    
    try:
        # Parse the JSON
        request = OptimizationRequest.model_validate_json(json_data)
        
        # Print the parsed request
        print("✅ Successfully parsed OptimizationRequest:")
        print(f"Truck ID: {request.truck.id}")
        print(f"Truck Capacity: {request.truck.max_weight_lbs} lbs, {request.truck.max_volume_cuft} cu ft")
        print(f"Number of Orders: {len(request.orders)}")
        
        # Print each order
        for i, order in enumerate(request.orders, 1):
            print(f"  Order {i}: {order.id} - ${order.payout_cents/100:.2f}, {order.weight_lbs} lbs, {order.volume_cuft} cu ft")
        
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
        
        print("\n✅ All assertions passed!")
        print(f"Parsed request: {request}")
        
    except Exception as e:
        print(f"❌ Failed to parse OptimizationRequest: {e}")
        raise


