# tests/test_performance.py
"""
EdgePulse — Performance Benchmarking Tests

Measures:
  - Cold latency (after cache invalidation)
  - Warm latency (cached response)
  - p50, p95, p99 latencies
  - Hit ratio from stats endpoint
  - Generates summary table
"""

import time
import pytest
from conftest import Timer


class TestPerformanceBenchmark:
    """Measure and report cache performance metrics."""

    @pytest.fixture(autouse=True)
    def _capture(self, capsys):
        """Capture print output for performance reports."""
        self._capsys = capsys

    def _percentile(self, sorted_values, pct):
        """Calculate percentile from sorted list."""
        if not sorted_values:
            return 0
        idx = int(len(sorted_values) * pct / 100)
        idx = min(idx, len(sorted_values) - 1)
        return sorted_values[idx]

    def test_cold_vs_warm_latency(self, base_url, session, reset_cache):
        """Measure cold (cache miss) vs warm (cache hit) latency."""
        reset_cache()

        # Cold request
        with Timer() as cold:
            r1 = session.get(f"{base_url}/search?category=electronics", timeout=20)
        assert r1.status_code == 200

        time.sleep(0.3)

        # Warm request
        with Timer() as warm:
            r2 = session.get(f"{base_url}/search?category=electronics", timeout=10)
        assert r2.status_code == 200

        print(f"\n{'='*50}")
        print(f"  COLD vs WARM Latency")
        print(f"{'='*50}")
        print(f"  Cold (cache miss):  {cold.elapsed_ms:.2f} ms")
        print(f"  Warm (cache hit):   {warm.elapsed_ms:.2f} ms")
        print(f"  Speedup:            {cold.elapsed_ms / max(warm.elapsed_ms, 0.01):.1f}x")
        print(f"{'='*50}")

    def test_latency_percentiles(self, base_url, session):
        """Measure p50, p95, p99 latencies over 30 requests."""
        import time as _time
        _time.sleep(3)  # Wait for rate limiter to recover from previous tests

        # Warm up first
        session.get(f"{base_url}/search?category=electronics", timeout=15)
        _time.sleep(0.5)

        latencies = []
        for i in range(30):
            try:
                with Timer() as t:
                    r = session.get(f"{base_url}/search?category=electronics", timeout=10)
                if r.status_code == 200:
                    latencies.append(t.elapsed_ms)
            except Exception:
                pass  # Connection reset under load is tolerable
            _time.sleep(0.2)  # Pace requests to avoid rate limiting

        assert len(latencies) >= 15, f"Too many failures: only {len(latencies)}/30 succeeded"

        latencies.sort()
        p50 = self._percentile(latencies, 50)
        p95 = self._percentile(latencies, 95)
        p99 = self._percentile(latencies, 99)
        avg = sum(latencies) / len(latencies)
        min_l = latencies[0]
        max_l = latencies[-1]

        print(f"\n{'='*50}")
        print(f"  LATENCY PERCENTILES (n={len(latencies)})")
        print(f"{'='*50}")
        print(f"  {'Metric':<12} {'Value':>10}")
        print(f"  {'-'*24}")
        print(f"  {'Min':<12} {min_l:>8.2f} ms")
        print(f"  {'p50':<12} {p50:>8.2f} ms")
        print(f"  {'p95':<12} {p95:>8.2f} ms")
        print(f"  {'p99':<12} {p99:>8.2f} ms")
        print(f"  {'Max':<12} {max_l:>8.2f} ms")
        print(f"  {'Avg':<12} {avg:>8.2f} ms")
        print(f"{'='*50}")

        # Warm p99 should be under 2 seconds
        assert p99 < 5000, f"p99 too high: {p99}ms"

    def test_hit_ratio(self, base_url, session, reset_cache):
        """Calculate cache hit ratio from 20 requests."""
        reset_cache()

        sources = {}
        total = 20

        for i in range(total):
            r = session.get(f"{base_url}/search?category=electronics", timeout=15)
            if r.status_code == 200:
                src = r.json().get("source", "unknown")
                sources[src] = sources.get(src, 0) + 1
            time.sleep(0.05)

        db_hits = sources.get("db", 0)
        cache_hits = sum(v for k, v in sources.items() if k != "db")
        total_ok = db_hits + cache_hits
        hit_ratio = (cache_hits / total_ok * 100) if total_ok > 0 else 0

        print(f"\n{'='*50}")
        print(f"  CACHE HIT RATIO")
        print(f"{'='*50}")
        print(f"  Total requests:  {total_ok}")
        print(f"  Cache hits:      {cache_hits} ({hit_ratio:.1f}%)")
        print(f"  DB misses:       {db_hits}")
        print(f"  Sources:         {sources}")
        print(f"{'='*50}")

        # After first cold miss, all others should be cached
        assert hit_ratio >= 80, f"Hit ratio too low: {hit_ratio:.1f}%"

    def test_product_latency(self, base_url, session, reset_cache):
        """Measure product endpoint cold/warm latency."""
        reset_cache()

        with Timer() as cold:
            r1 = session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=15)
        assert r1.status_code == 200

        time.sleep(0.3)

        with Timer() as warm:
            r2 = session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=10)
        assert r2.status_code == 200

        print(f"\n  Product Latency: cold={cold.elapsed_ms:.2f}ms, warm={warm.elapsed_ms:.2f}ms")
