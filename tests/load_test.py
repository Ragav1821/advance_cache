#!/usr/bin/env python3
# tests/load_test.py
"""
EdgePulse — Standalone Load Test

Configurable async load test for benchmarking the cache system.
Measures throughput (req/s), error rate, and latency distribution.

Usage:
  python tests/load_test.py [BASE_URL] [CONCURRENCY] [TOTAL_REQUESTS]

Defaults:
  BASE_URL = http://localhost:8000
  CONCURRENCY = 50
  TOTAL_REQUESTS = 500
"""

import asyncio
import sys
import time
import os

# Attempt httpx, fall back to sync requests
try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False
    import requests


async def run_load_test_async(base_url: str, concurrency: int, total: int):
    """Run load test using httpx async client."""
    results = []
    errors = 0
    semaphore = asyncio.Semaphore(concurrency)

    endpoints = [
        f"{base_url}/search?category=electronics",
        f"{base_url}/search?category=watch",
        f"{base_url}/product/men-cotton-casual-shirt",
        f"{base_url}/health",
    ]

    async def make_request(client, idx):
        nonlocal errors
        url = endpoints[idx % len(endpoints)]
        async with semaphore:
            try:
                start = time.perf_counter()
                resp = await client.get(url)
                elapsed = (time.perf_counter() - start) * 1000
                results.append({
                    "status": resp.status_code,
                    "elapsed_ms": round(elapsed, 2),
                    "url": url.split("?")[0].split("/")[-1],
                })
            except Exception as e:
                errors += 1
                results.append({
                    "status": 0,
                    "elapsed_ms": 0,
                    "url": "error",
                })

    print(f"\n{'='*60}")
    print(f"  EdgePulse Load Test (async)")
    print(f"{'='*60}")
    print(f"  Target:      {base_url}")
    print(f"  Concurrency: {concurrency}")
    print(f"  Total:       {total} requests")

    async with httpx.AsyncClient(timeout=30.0) as client:
        wall_start = time.perf_counter()
        tasks = [make_request(client, i) for i in range(total)]
        await asyncio.gather(*tasks)
        wall_elapsed = time.perf_counter() - wall_start

    return results, errors, wall_elapsed


def run_load_test_sync(base_url: str, concurrency: int, total: int):
    """Fallback sync load test using threads + requests."""
    import threading

    results = []
    lock = threading.Lock()
    errors = [0]

    endpoints = [
        f"{base_url}/search?category=electronics",
        f"{base_url}/search?category=watch",
        f"{base_url}/product/men-cotton-casual-shirt",
        f"{base_url}/health",
    ]

    def make_request(idx):
        url = endpoints[idx % len(endpoints)]
        try:
            start = time.perf_counter()
            resp = requests.get(url, timeout=30)
            elapsed = (time.perf_counter() - start) * 1000
            with lock:
                results.append({
                    "status": resp.status_code,
                    "elapsed_ms": round(elapsed, 2),
                    "url": url.split("?")[0].split("/")[-1],
                })
        except Exception:
            with lock:
                errors[0] += 1

    print(f"\n{'='*60}")
    print(f"  EdgePulse Load Test (sync/threaded)")
    print(f"{'='*60}")
    print(f"  Target:      {base_url}")
    print(f"  Concurrency: {concurrency}")
    print(f"  Total:       {total} requests")

    wall_start = time.perf_counter()

    # Run in batches of concurrency
    for batch_start in range(0, total, concurrency):
        batch_end = min(batch_start + concurrency, total)
        threads = [
            threading.Thread(target=make_request, args=(i,))
            for i in range(batch_start, batch_end)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=60)

    wall_elapsed = time.perf_counter() - wall_start
    return results, errors[0], wall_elapsed


def print_results(results, errors, wall_elapsed, total):
    """Print formatted load test results."""
    if not results:
        print("  ❌ No results collected!")
        return

    latencies = sorted([r["elapsed_ms"] for r in results if r["elapsed_ms"] > 0])
    status_codes = {}
    for r in results:
        s = r["status"]
        status_codes[s] = status_codes.get(s, 0) + 1

    n = len(latencies)

    def pct(p):
        if n == 0:
            return 0
        idx = min(int(n * p / 100), n - 1)
        return latencies[idx]

    throughput = total / wall_elapsed if wall_elapsed > 0 else 0
    error_rate = (errors / total * 100) if total > 0 else 0

    print(f"\n{'='*60}")
    print(f"  LOAD TEST RESULTS")
    print(f"{'='*60}")
    print(f"  {'Metric':<25} {'Value':>15}")
    print(f"  {'-'*42}")
    print(f"  {'Wall time':<25} {wall_elapsed:>12.2f} s")
    print(f"  {'Throughput':<25} {throughput:>12.1f} req/s")
    print(f"  {'Total requests':<25} {total:>15}")
    print(f"  {'Successful':<25} {n:>15}")
    print(f"  {'Errors':<25} {errors:>15}")
    print(f"  {'Error rate':<25} {error_rate:>13.1f} %")
    print(f"  {'-'*42}")
    print(f"  {'Min latency':<25} {pct(0):>11.2f} ms")
    print(f"  {'p50 latency':<25} {pct(50):>11.2f} ms")
    print(f"  {'p95 latency':<25} {pct(95):>11.2f} ms")
    print(f"  {'p99 latency':<25} {pct(99):>11.2f} ms")
    print(f"  {'Max latency':<25} {pct(100):>11.2f} ms")
    print(f"  {'Avg latency':<25} {sum(latencies)/max(n,1):>11.2f} ms")
    print(f"  {'-'*42}")
    print(f"  Status codes: {status_codes}")
    print(f"{'='*60}\n")


def main():
    base_url = sys.argv[1] if len(sys.argv) > 1 else os.getenv("BASE_URL", "http://localhost:8000")
    concurrency = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    total = int(sys.argv[3]) if len(sys.argv) > 3 else 500

    if HAS_HTTPX:
        results, errors, wall_elapsed = asyncio.run(
            run_load_test_async(base_url, concurrency, total)
        )
    else:
        results, errors, wall_elapsed = run_load_test_sync(
            base_url, concurrency, total
        )

    print_results(results, errors, wall_elapsed, total)

    # Exit code: 1 if error rate > 5%
    error_rate = (errors / total * 100) if total > 0 else 0
    sys.exit(1 if error_rate > 5 else 0)


if __name__ == "__main__":
    main()
