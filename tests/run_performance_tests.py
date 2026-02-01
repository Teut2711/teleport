#!/usr/bin/env python3
"""
Performance test runner for SmartLoad Optimization API
Tests performance requirements: < 800ms for n=22 orders
"""

import time
import statistics
import requests
from datetime import date, timedelta


def generate_test_data(num_orders=22):
    base_date = date(2025, 12, 1)
    orders = []
    
    for i in range(num_orders):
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
    
    return {
        "truck": {
            "id": "truck-perf-test",
            "max_weight_lbs": 44000,
            "max_volume_cuft": 3000
        },
        "orders": orders
    }


def run_performance_test(base_url="http://localhost:8080", iterations=10):
    print(f"Running performance test against {base_url}")
    print(f"Iterations: {iterations}")
    print(f"Target: < 800ms per request")
    print("-" * 50)
    
    test_data = generate_test_data(22)
    response_times = []
    
    for i in range(iterations):
        try:
            start_time = time.time()
            response = requests.post(
                f"{base_url}/api/v1/load-optimizer/optimize",
                json=test_data,
                timeout=10
            )
            end_time = time.time()
            
            if response.status_code == 200:
                response_time = (end_time - start_time) * 1000
                response_times.append(response_time)
                print(f"Iteration {i+1}: {response_time:.2f}ms")
            else:
                print(f"Iteration {i+1}: FAILED - Status {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"Iteration {i+1}: FAILED - {e}")
    
    if response_times:
        avg_time = statistics.mean(response_times)
        min_time = min(response_times)
        max_time = max(response_times)
        median_time = statistics.median(response_times)
        
        print("-" * 50)
        print("PERFORMANCE RESULTS:")
        print(f"Average: {avg_time:.2f}ms")
        print(f"Median:  {median_time:.2f}ms")
        print(f"Min:     {min_time:.2f}ms")
        print(f"Max:     {max_time:.2f}ms")
        print(f"Target:  < 800ms")
        
        if avg_time < 800:
            print("✅ PERFORMANCE TEST PASSED")
        else:
            print("❌ PERFORMANCE TEST FAILED")
        
        return avg_time < 800
    else:
        print("❌ ALL REQUESTS FAILED")
        return False


def run_scalability_test():
    print("\nRunning scalability test...")
    print("-" * 50)
    
    base_url = "http://localhost:8080"
    test_sizes = [5, 10, 15, 20, 22]
    
    for size in test_sizes:
        test_data = generate_test_data(size)
        
        try:
            start_time = time.time()
            response = requests.post(
                f"{base_url}/api/v1/load-optimizer/optimize",
                json=test_data,
                timeout=10
            )
            end_time = time.time()
            
            if response.status_code == 200:
                response_time = (end_time - start_time) * 1000
                data = response.json()
                print(f"Orders: {size:2d} | Time: {response_time:6.2f}ms | Selected: {len(data['selected_order_ids'])}")
            else:
                print(f"Orders: {size:2d} | FAILED")
                
        except requests.exceptions.RequestException as e:
            print(f"Orders: {size:2d} | FAILED - {e}")


if __name__ == "__main__":
    import sys
    
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
    iterations = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    
    success = run_performance_test(base_url, iterations)
    run_scalability_test()
    
    sys.exit(0 if success else 1)
