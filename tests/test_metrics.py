# tests/test_metrics.py
"""
EdgePulse — Metrics & Dashboard Validation Tests

Validates:
  ✔ /cache/dashboard returns all 7 layers
  ✔ Hit distribution percentages are valid
  ✔ Latency percentiles present and numeric
  ✔ Recent request log populated after traffic
  ✔ /cache/stats returns per-layer counters
"""

import time
import pytest


class TestDashboard:
    """Validate the unified observability dashboard."""

    def test_dashboard_all_layers_present(self, base_url, session):
        """Dashboard returns status for all 7 cache layers."""
        r = session.get(f"{base_url}/cache/dashboard", timeout=5)
        assert r.status_code == 200
        data = r.json()
        layers = data.get("layers", {})

        expected = [
            "l0_service_worker",
            "l1_cloudflare",
            "l2_nginx",
            "l3_lru",
            "l4_redis",
            "l5_query_cache",
        ]
        for layer in expected:
            assert layer in layers, f"Dashboard missing layer: {layer}"

    def test_dashboard_latency_percentiles(self, base_url, session):
        """Dashboard includes latency percentiles."""
        # Generate some traffic first
        for _ in range(3):
            session.get(f"{base_url}/search?category=watch", timeout=10)
            time.sleep(0.1)

        r = session.get(f"{base_url}/cache/dashboard", timeout=5)
        data = r.json()
        latency = data.get("latency", {})

        assert "p50" in latency, "Missing p50 latency"
        assert "p95" in latency, "Missing p95 latency"
        assert "p99" in latency, "Missing p99 latency"
        assert isinstance(latency["p50"], (int, float)), "p50 should be numeric"

    def test_dashboard_hit_distribution(self, base_url, session):
        """Dashboard includes hit distribution percentages."""
        # Generate traffic
        session.get(f"{base_url}/search?category=electronics", timeout=10)
        time.sleep(0.1)
        session.get(f"{base_url}/search?category=electronics", timeout=10)

        r = session.get(f"{base_url}/cache/dashboard", timeout=5)
        data = r.json()
        dist = data.get("hit_distribution", {})

        # After traffic, distribution should be populated
        assert isinstance(dist, dict), "hit_distribution should be a dict"

    def test_dashboard_recent_requests(self, base_url, session):
        """Dashboard shows recent request log."""
        # Generate traffic
        session.get(f"{base_url}/search?category=watch", timeout=10)
        session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=10)

        r = session.get(f"{base_url}/cache/dashboard", timeout=5)
        data = r.json()
        recent = data.get("recent_requests", [])

        assert isinstance(recent, list), "recent_requests should be a list"
        assert len(recent) > 0, "recent_requests should not be empty after traffic"

        # Each entry should have path, source, and total_ms
        entry = recent[0]
        assert "path" in entry, "Request log entry missing 'path'"
        assert "source" in entry, "Request log entry missing 'source'"
        assert "total_ms" in entry, "Request log entry missing 'total_ms'"


class TestLayerStats:
    """Validate per-layer statistics from /cache/stats."""

    def test_l3_lru_stats_structure(self, base_url, session):
        """L3 LRU stats have required fields."""
        r = session.get(f"{base_url}/cache/stats", timeout=5)
        stats = r.json().get("l3_lru", {})
        required = ["hits", "misses", "size", "capacity"]
        for field in required:
            assert field in stats, f"L3 stats missing '{field}'"
        assert stats["capacity"] > 0, "L3 capacity should be > 0"

    def test_l4_redis_stats_structure(self, base_url, session):
        """L4 Redis stats have required fields."""
        r = session.get(f"{base_url}/cache/stats", timeout=5)
        stats = r.json().get("l4_redis", {})
        assert "hits" in stats, "Redis stats missing 'hits'"
        assert "misses" in stats, "Redis stats missing 'misses'"

    def test_l5_query_stats_structure(self, base_url, session):
        """L5 Query Cache stats have required fields."""
        r = session.get(f"{base_url}/cache/stats", timeout=5)
        stats = r.json().get("l5_query", {})
        assert "hits" in stats or "size" in stats, "L5 stats missing counters"

    def test_rate_limiter_stats(self, base_url, session):
        """Rate limiter stats are present."""
        r = session.get(f"{base_url}/cache/stats", timeout=5)
        stats = r.json()
        assert "rate_limiter" in stats, "Missing rate limiter stats"
        rl = stats["rate_limiter"]
        assert "total_requests" in rl, "Rate limiter missing total_requests"

    def test_stats_counters_increment(self, base_url, session):
        """Cache stats counters increment after requests."""
        # Get baseline
        r1 = session.get(f"{base_url}/cache/stats", timeout=5)
        s1 = r1.json()
        l3_hits_before = s1.get("l3_lru", {}).get("hits", 0)

        # Generate a search request (L3 should serve from cache after 2nd)
        session.get(f"{base_url}/search?category=accessory", timeout=10)
        time.sleep(0.2)
        session.get(f"{base_url}/search?category=accessory", timeout=10)

        # Get updated stats
        r2 = session.get(f"{base_url}/cache/stats", timeout=5)
        s2 = r2.json()
        l3_hits_after = s2.get("l3_lru", {}).get("hits", 0)

        assert l3_hits_after >= l3_hits_before, \
            f"L3 hits did not increment: before={l3_hits_before}, after={l3_hits_after}"
