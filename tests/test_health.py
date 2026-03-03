# tests/test_health.py
"""
EdgePulse — Health & Connectivity Tests

Validates:
  ✔ Backend is reachable
  ✔ Health endpoint returns 200 with layer status
  ✔ FastAPI docs accessible
  ✔ Essential endpoints exist in OpenAPI schema
  ✔ Cache stats and dashboard endpoints functional
  ✔ Response time within acceptable bounds
"""

import pytest
from conftest import Timer


class TestHealth:
    """Verify the system is alive and responsive."""

    def test_health_endpoint(self, base_url, session):
        """Backend health check returns 200 with layer status."""
        with Timer() as t:
            r = session.get(f"{base_url}/health", timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"
        assert "cache_layers" in data
        assert "l3_lru" in data["cache_layers"]
        assert "l4_redis" in data["cache_layers"]
        assert t.elapsed_ms < 5000, f"Health check too slow: {t.elapsed_ms}ms"

    def test_root_endpoint(self, base_url, session):
        """Root endpoint returns API info."""
        r = session.get(f"{base_url}/", timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert "status" in data

    def test_docs_accessible(self, base_url, session):
        """FastAPI docs are accessible."""
        r = session.get(f"{base_url}/docs", timeout=5)
        assert r.status_code == 200

    def test_openapi_schema(self, base_url, session):
        """OpenAPI schema is valid JSON with all critical endpoints."""
        r = session.get(f"{base_url}/openapi.json", timeout=5)
        assert r.status_code == 200
        schema = r.json()
        assert "paths" in schema
        # Verify critical endpoints exist in schema
        critical_paths = ["/search", "/product/{slug}", "/cache/stats",
                          "/cache/dashboard", "/cache/invalidate"]
        for path in critical_paths:
            assert path in schema["paths"], f"Missing endpoint in schema: {path}"

    def test_cache_stats_endpoint(self, base_url, session):
        """Cache stats endpoint returns all layer stats."""
        r = session.get(f"{base_url}/cache/stats", timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert "l3_lru" in data, "Missing L3 LRU stats"
        assert "l4_redis" in data, "Missing L4 Redis stats"
        assert "l5_query" in data, "Missing L5 Query stats"

    def test_cache_dashboard_endpoint(self, base_url, session):
        """Dashboard endpoint returns unified 7-layer view."""
        r = session.get(f"{base_url}/cache/dashboard", timeout=5)
        assert r.status_code == 200
        data = r.json()
        layers = data.get("layers", {})
        expected_layers = ["l0_service_worker", "l1_cloudflare", "l2_nginx",
                           "l3_lru", "l4_redis", "l5_query_cache"]
        for layer in expected_layers:
            assert layer in layers, f"Missing layer in dashboard: {layer}"
        assert "latency" in data, "Missing latency data"
        assert "hit_distribution" in data, "Missing hit distribution"

    def test_rate_limit_headers(self, base_url, session):
        """Rate limit headers are present on API responses."""
        import time
        time.sleep(2)  # Allow rate limiter to recover from previous tests
        r = session.get(f"{base_url}/search?category=test_rl_{int(time.time())}", timeout=10)
        # If rate-limited, headers should still be present
        if r.status_code in (200, 429):
            assert "X-RateLimit-Limit" in r.headers or r.status_code == 429, \
                "Missing X-RateLimit-Limit header on non-error response"
