# SmartLoad Optimization API

## Description

A FastAPI-based service for optimal truck load planning in logistics platforms. This service uses dynamic programming with bitmask optimization to find the best combination of orders that maximizes carrier revenue while respecting truck capacity constraints.

## Features

- **Dynamic Programming**: Efficient bitmask DP solution for n ≤ 22 orders
- **Advanced Caching**: Redis-based caching with intelligent cache key generation
- **Advanced Caching**: Redis-based caching with intelligent cache key generation
- **Constraint Validation**: Respects weight, volume, hazmat, and route compatibility
- **Comprehensive Testing**: 20+ test scenarios with performance validation
- **Comprehensive Testing**: 20+ test scenarios with performance validation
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

## Caching Architecture

The service implements intelligent Redis-based caching to optimize performance:

### Cache Key Generation
- **Deterministic Keys**: Cache keys are generated based on truck specifications and order characteristics
- **Order-Independent**: Key generation is insensitive to order sequence
- **Constraint-Aware**: Includes all relevant constraints (weight, volume, hazmat, routes)

### Cache Behavior
- **Cache Miss**: First request computes optimization and stores result
- **Cache Hit**: Subsequent identical requests return cached result in < 50ms
- **Cache Isolation**: Different truck/order combinations create separate cache entries
- **Automatic Invalidation**: Cache entries can be cleared manually or through TTL policies

### Performance Benefits
- **10-100x Speedup**: Cached responses are significantly faster
- **Reduced CPU Usage**: Avoids recomputation for repeated requests
- **Scalability**: Handles higher request throughput with caching

## Caching Architecture

The service implements intelligent Redis-based caching to optimize performance:

### Cache Key Generation
- **Deterministic Keys**: Cache keys are generated based on truck specifications and order characteristics
- **Order-Independent**: Key generation is insensitive to order sequence
- **Constraint-Aware**: Includes all relevant constraints (weight, volume, hazmat, routes)

### Cache Behavior
- **Cache Miss**: First request computes optimization and stores result
- **Cache Hit**: Subsequent identical requests return cached result in < 50ms
- **Cache Isolation**: Different truck/order combinations create separate cache entries
- **Automatic Invalidation**: Cache entries can be cleared manually or through TTL policies

### Performance Benefits
- **10-100x Speedup**: Cached responses are significantly faster
- **Reduced CPU Usage**: Avoids recomputation for repeated requests
- **Scalability**: Handles higher request throughput with caching

## Algorithm

The service uses a dynamic programming approach with bitmask representation:

1. **Compatibility Filtering**: Orders are filtered based on route compatibility and hazmat constraints
2. **DP State**: `dp[mask] = (max_payout, total_weight, total_volume)`
3. **State Transition**: For each subset, try adding/removing orders while respecting constraints
4. **Optimal Solution**: Select the subset with maximum payout that satisfies all constraints

Time Complexity: O(n * 2^n) where n ≤ 22
Space Complexity: O(2^n)

## Constraints

- **Maximum 22 orders per request** (enforced via API validation)
- All monetary values handled in cents (integers)
- Orders must share same origin-destination route
- Only one hazmat order allowed per truck
- Weight and volume limits strictly enforced

## Technology Stack

- **FastAPI**: Modern Python web framework with automatic documentation
- **Redis**: High-performance caching for optimization results
- **Pydantic**: Data validation and serialization
- **Uvicorn**: ASGI server
- **Docker**: Containerization with Docker Compose
- **pytest**: Comprehensive testing framework

## Performance

- **Optimization Algorithm**: Optimized for n ≤ 22 orders (2^22 = 4M states)
- **Response Time**: < 800ms for worst case without cache, < 50ms with cache hit
- **Memory Efficiency**: Memory efficient DP table with pruning
- **Caching Performance**: Redis caching provides 10-100x speedup for repeated requests
- **Concurrent Support**: Handles multiple simultaneous requests with cache isolation

## Testing

### Running Tests

```bash
# Install test dependencies
pip install -r requirements.txt

# Run all tests
pytest

# Run specific test categories
pytest tests/test_api.py -v              # API endpoint tests
pytest tests/test_cache.py -v            # Cache performance tests

# Run with performance focus
pytest -m performance

# Run with coverage
pytest --cov=app tests/

# Run cache performance tests specifically
pytest tests/test_cache.py::TestLoadOptimizerCachePerformance -v -s
```

### Test Coverage

The comprehensive test suite includes:

1. **API Tests** (`test_api.py`):
   - **20+ Test Scenarios**: Complete coverage of optimization scenarios
   - **Truck Configurations**: Standard, small, large, volume-limited, weight-limited
   - **Edge Cases**: Empty orders, hazmat isolation, time conflicts, route incompatibility
   - **Performance Validation**: < 800ms requirement for 22 orders
   - **Boundary Testing**: Maximum capacity, minimum constraints
   - **Error Handling**: Invalid inputs, validation errors

2. **Cache Performance Tests** (`test_cache.py`):
   - **Inheritance-Based Testing**: Reuses all API test scenarios with cache measurement
   - **Cache Hit/Miss Validation**: Verifies performance improvement
   - **Timing Measurements**: Detailed performance metrics
   - **Cache Isolation**: Different requests create separate cache entries
   - **Consistency Testing**: Identical requests produce identical results

3. **Test Scenarios Include**:
   - **Basic Optimal Selection**: Standard truck with multiple orders
   - **Small Truck Constraints**: Tight capacity limits
   - **Large Truck Capacity**: High-volume scenarios
   - **Volume/Weight Limited**: Constraint-specific testing
   - **Hazmat Isolation**: Single hazmat order enforcement
   - **Time Window Conflicts**: Overlapping pickup/delivery windows
   - **Route Compatibility**: Same origin-destination requirements
   - **Performance Testing**: 22 orders worst-case scenarios
   - **Density Tradeoffs**: Weight vs volume optimization
   - **Boundary Conditions**: Extreme capacity ratios
   - **Utilization Metrics**: Percentage calculations

## License

MIT License
