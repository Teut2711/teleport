# SmartLoad Optimization API

## Description

A FastAPI-based service for optimal truck load planning in logistics platforms. This service uses dynamic programming with bitmask optimization to find the best combination of orders that maximizes carrier revenue while respecting truck capacity constraints.

## Features

- **Dynamic Programming**: Efficient bitmask DP solution for n ≤ 22 orders
- **Constraint Validation**: Respects weight, volume, hazmat, and route compatibility
- **RESTful API**: Clean REST endpoint with proper validation
- **Docker Support**: Multi-stage Dockerfile for production deployment
- **Health Checks**: Built-in health monitoring

## How to run

```bash
git clone <your-repo>
cd <folder>
docker compose up --build
# → Service will be available at http://localhost:8080
# → API Documentation: http://localhost:8080/docs
```

## API Endpoints

### Interactive API Documentation
FastAPI provides automatic interactive API documentation:
- **Swagger UI**: http://localhost:8080/docs
- **ReDoc**: http://localhost:8080/redoc

### Health Check
```bash
curl http://localhost:8080/healthz
```

### Load Optimization
```bash
curl -X POST http://localhost:8080/api/v1/load-optimizer/optimize \
  -H "Content-Type: application/json" \
  -d '{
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
        "is_hazmat": false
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
        "is_hazmat": false
      }
    ]
  }'
```

## Response Format
```json
{
  "truck_id": "truck-123",
  "selected_order_ids": ["ord-001", "ord-002"],
  "total_payout_cents": 430000,
  "total_weight_lbs": 30000,
  "total_volume_cuft": 2100,
  "utilization_weight_percent": 68.18,
  "utilization_volume_percent": 70.0
}
```

## Algorithm

The service uses a dynamic programming approach with bitmask representation:

1. **Compatibility Filtering**: Orders are filtered based on route compatibility and hazmat constraints
2. **DP State**: `dp[mask] = (max_payout, total_weight, total_volume)`
3. **State Transition**: For each subset, try adding/removing orders while respecting constraints
4. **Optimal Solution**: Select the subset with maximum payout that satisfies all constraints

Time Complexity: O(n * 2^n) where n ≤ 22
Space Complexity: O(2^n)

## Constraints

- Maximum 22 orders per request
- All monetary values handled in cents (integers)
- Orders must share same origin-destination route
- Only one hazmat order allowed per truck
- Weight and volume limits strictly enforced

## Technology Stack

- **FastAPI**: Modern Python web framework
- **Pydantic**: Data validation and serialization
- **Uvicorn**: ASGI server
- **Docker**: Containerization

## Performance

- Optimized for n ≤ 22 orders (2^22 = 4M states)
- Typical response time: < 800ms for worst case
- Memory efficient DP table with pruning

## Testing

### Running Tests

```bash
# Install test dependencies
pip install -r requirements.txt

# Run all tests
pytest

# Run specific test categories
pytest tests/test_optimizer.py -v
pytest tests/test_api.py -v
pytest tests/test_cache.py -v
pytest tests/test_integration.py -v

# Run with performance focus
pytest -m performance

# Run with coverage
pytest --cov=app tests/
```

### Performance Testing

```bash
# Run performance tests
python tests/run_performance_tests.py

# Run with custom parameters
python tests/run_performance_tests.py http://localhost:8080 20
```

### Test Coverage

The test suite covers:

1. **Correctness Tests** (10+ scenarios):
   - n=22 orders optimization
   - Hazmat isolation
   - Time window conflicts
   - Route compatibility
   - Weight/volume constraints
   - Empty orders
   - Invalid inputs

2. **Performance Tests**:
   - < 800ms requirement for n=22
   - Scalability testing (5-22 orders)
   - Cache performance
   - Concurrent request handling

3. **API Tests**:
   - Endpoint validation
   - Error handling
   - HTTP status codes
   - Request/response format

4. **Integration Tests**:
   - End-to-end workflows
   - Cache integration
   - Stress testing
   - Concurrent scenarios

## License

MIT License
