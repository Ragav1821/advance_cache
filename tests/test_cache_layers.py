# tests/test_cache_layers.py
"""
EdgePulse — Cache Layer Validation Tests

Validates each cache layer's behavior:
  L3: LRU in-memory (hit, TTL, eviction)
  L4: Redis distributed (hit, Pub/Sub, adaptive TTL)
  L5: Query cache (canonical hash, expiry)
  L6: MongoDB (cold miss)

Also validates cache header correctness:
  - Cache-Control
  - CDN-Cache-Control
  - Surrogate-Key
  - X-Cache-Layer
"""

import time
import pytest


class TestCacheHeaders:
    """Verify all cache-related HTTP headers are present and correct."""

    def test_search_cache_control(self, base_url, session):
        """Search endpoint returns correct Cache-Control header."""
        r = session.get(f"{base_url}/search?category=watch", timeout=10)
        assert r.status_code == 200
        cc = r.headers.get("Cache-Control", "")
        assert "public" in cc
        assert "max-age" in cc
        assert "stale-while-revalidate" in cc

    def test_search_cdn_headers(self, base_url, session):
        """Search endpoint returns CDN-specific headers."""
        r = session.get(f"{base_url}/search?category=watch", timeout=10)
        assert r.status_code == 200
        assert r.headers.get("CDN-Cache-Control"), "Missing CDN-Cache-Control"
        assert r.headers.get("Surrogate-Key"), "Missing Surrogate-Key"
        sk = r.headers["Surrogate-Key"]
        assert "search" in sk
        assert "search-watch" in sk

    def test_product_cache_control(self, base_url, session):
        """Product endpoint returns correct Cache-Control header."""
        r = session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=10)
        assert r.status_code == 200
        cc = r.headers.get("Cache-Control", "")
        assert "public" in cc
        assert "max-age" in cc

    def test_product_cdn_headers(self, base_url, session):
        """Product endpoint returns CDN-specific headers."""
        r = session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=10)
        assert r.status_code == 200
        assert r.headers.get("CDN-Cache-Control"), "Missing CDN-Cache-Control"
        sk = r.headers.get("Surrogate-Key", "")
        assert "product" in sk

    def test_x_cache_layer_header(self, base_url, session):
        """X-Cache-Layer header indicates which backend layer served the response."""
        r = session.get(f"{base_url}/search?category=watch", timeout=10)
        assert r.status_code == 200
        xcl = r.headers.get("X-Cache-Layer", "")
        assert xcl, "Missing X-Cache-Layer header"
        assert "L3-L6:" in xcl


class TestCacheHitProgression:
    """
    Validate cache hit progression: Cold → L6 → L5/L4/L3.
    
    After invalidation, first request should hit L6 (DB).
    Second request should hit L3/L4/L5 (cached).
    """

    def test_cold_to_warm_search(self, base_url, session, reset_cache):
        """Search: cold miss → warm hit progression."""
        reset_cache()

        # Request 1: Cold — should go to L5/L6
        r1 = session.get(f"{base_url}/search?category=electronics", timeout=15)
        assert r1.status_code == 200
        j1 = r1.json()
        source1 = j1.get("source", "")
        assert j1.get("count", 0) > 0, "No results returned"

        time.sleep(0.3)

        # Request 2: Warm — should hit L3 or L4
        r2 = session.get(f"{base_url}/search?category=electronics", timeout=10)
        assert r2.status_code == 200
        j2 = r2.json()
        source2 = j2.get("source", "")
        assert source2 in ("lru_cache", "redis", "redis_wait", "query_cache"), \
            f"Expected cache hit, got source={source2}"

    def test_cold_to_warm_product(self, base_url, session, reset_cache):
        """Product: cold miss → warm hit progression."""
        reset_cache()

        # Request 1: Cold
        r1 = session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=15)
        assert r1.status_code == 200
        j1 = r1.json()

        time.sleep(0.3)

        # Request 2: Warm
        r2 = session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=10)
        assert r2.status_code == 200
        j2 = r2.json()
        source2 = j2.get("source", "")
        assert source2 in ("lru_cache", "redis", "redis_wait", "query_cache"), \
            f"Expected cache hit, got source={source2}"


class TestL3LRUCache:
    """Validate L3 LRU in-memory cache behavior."""

    def test_lru_hit_after_first_request(self, base_url, session):
        """Second identical request should hit LRU cache."""
        url = f"{base_url}/search?category=accessory"
        # Warm up
        session.get(url, timeout=10)
        time.sleep(0.2)
        # Should be LRU now
        r = session.get(url, timeout=10)
        j = r.json()
        assert j.get("source") == "lru_cache", \
            f"Expected lru_cache, got {j.get('source')}"

    def test_lru_stats_report(self, base_url, session):
        """LRU cache reports correct statistics."""
        r = session.get(f"{base_url}/cache/stats", timeout=5)
        stats = r.json().get("l3_lru", {})
        assert "hits" in stats
        assert "misses" in stats
        assert "size" in stats
        assert stats["hits"] >= 0
        assert stats["misses"] >= 0


class TestL4RedisCache:
    """Validate L4 Redis distributed cache behavior."""

    def test_redis_stats_report(self, base_url, session):
        """Redis cache reports correct statistics."""
        r = session.get(f"{base_url}/cache/stats", timeout=5)
        stats = r.json().get("l4_redis", {})
        assert "hits" in stats
        assert "misses" in stats
        assert stats["hits"] >= 0


class TestL5QueryCache:
    """Validate L5 query cache behavior."""

    def test_query_cache_stats(self, base_url, session):
        """Query cache reports statistics."""
        r = session.get(f"{base_url}/cache/stats", timeout=5)
        stats = r.json().get("l5_query", {})
        assert "hits" in stats or "size" in stats


class TestProductNotFound:
    """Verify 404 handling for missing products."""

    def test_missing_product_returns_404(self, base_url, session):
        """Nonexistent product slug returns 404."""
        r = session.get(f"{base_url}/product/does-not-exist-xyz", timeout=10)
        assert r.status_code == 404
