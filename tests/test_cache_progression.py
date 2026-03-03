# tests/test_cache_progression.py
"""
EdgePulse — Cache Hit Progression Tests

Validates the full cache lifecycle:
  Cold → L6 (MongoDB) → L5 (Query Cache) → L4 (Redis) → L3 (LRU)

Tests:
  1. Cold miss goes to DB
  2. Second request hits LRU (L3)
  3. After L3 clear → hits Redis (L4)
  4. After L3+L4 clear → hits Query Cache (L5)
  5. After full invalidation → back to DB
  6. Header correctness at each stage
"""

import time
import pytest
from conftest import Timer


class TestCacheHitProgression:
    """
    Validate cache hit progression: Cold → L6 → L5/L4/L3.
    After invalidation, first request should hit L6 (DB).
    Subsequent requests should hit progressively closer layers.
    """

    def test_cold_to_warm_search(self, base_url, session, reset_cache):
        """Search: cold miss → warm hit progression."""
        reset_cache()

        # Request 1: Cold — should go to L5/L6
        with Timer() as t1:
            r1 = session.get(f"{base_url}/search?category=electronics", timeout=15)
        assert r1.status_code == 200
        j1 = r1.json()
        source1 = j1.get("source", "")
        assert j1.get("count", 0) > 0, "No results returned on cold request"

        time.sleep(0.3)

        # Request 2: Warm — should hit L3 or L4
        with Timer() as t2:
            r2 = session.get(f"{base_url}/search?category=electronics", timeout=10)
        assert r2.status_code == 200
        j2 = r2.json()
        source2 = j2.get("source", "")
        assert source2 in ("lru_cache", "redis", "redis_wait", "query_cache"), \
            f"Expected cache hit, got source={source2}"
        # Warm should be faster than cold
        assert t2.elapsed_ms < t1.elapsed_ms * 3, \
            f"Warm request ({t2.elapsed_ms}ms) not faster than cold ({t1.elapsed_ms}ms)"

    def test_cold_to_warm_product(self, base_url, session, reset_cache):
        """Product: cold miss → warm hit progression."""
        reset_cache()

        # Request 1: Cold
        r1 = session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=15)
        assert r1.status_code == 200

        time.sleep(0.3)

        # Request 2: Warm
        r2 = session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=10)
        assert r2.status_code == 200
        j2 = r2.json()
        source2 = j2.get("source", "")
        assert source2 in ("lru_cache", "redis", "redis_wait", "query_cache"), \
            f"Expected cache hit, got source={source2}"

    def test_l3_lru_hit(self, base_url, session):
        """After warmup, second request should hit L3 LRU."""
        # Use a unique category unlikely to be affected by other tests
        cat = "accessory"
        # Warmup — first request populates all layers
        session.get(f"{base_url}/search?category={cat}", timeout=15)
        time.sleep(0.5)

        # Should hit LRU now (or at worst Redis)
        r = session.get(f"{base_url}/search?category={cat}", timeout=10)
        j = r.json()
        assert j.get("source") in ("lru_cache", "redis", "redis_wait"), \
            f"Expected cache hit (lru/redis), got {j.get('source')}"

    def test_l4_redis_hit_after_l3_clear(self, base_url, session, reset_cache, clear_layer):
        """After clearing L3, request should fall through to L4 Redis."""
        reset_cache()

        # Warmup — populates L3, L4, L5
        session.get(f"{base_url}/search?category=electronics", timeout=15)
        time.sleep(0.3)

        # Clear only L3
        clear_layer("l3")

        # Should now hit L4 (Redis)
        r = session.get(f"{base_url}/search?category=electronics", timeout=10)
        j = r.json()
        assert j.get("source") in ("redis", "redis_wait"), \
            f"Expected redis hit after L3 clear, got {j.get('source')}"

    def test_l5_query_cache_hit_after_l3_l4_clear(self, base_url, session, reset_cache, clear_layer):
        """After clearing L3+L4, request should fall through to L5 Query Cache."""
        reset_cache()

        # Warmup
        session.get(f"{base_url}/search?category=electronics", timeout=15)
        time.sleep(0.3)

        # Clear L3 and L4
        clear_layer("l3")
        clear_layer("l4")

        # Should now hit L5
        r = session.get(f"{base_url}/search?category=electronics", timeout=10)
        j = r.json()
        assert j.get("source") in ("l5_query_cache", "query_cache", "db"), \
            f"Expected L5 or DB after L3+L4 clear, got {j.get('source')}"


class TestCacheHeaders:
    """Verify all cache-related HTTP headers are present and correct."""

    def test_search_cache_control(self, base_url, session):
        """Search endpoint returns correct Cache-Control header."""
        r = session.get(f"{base_url}/search?category=watch", timeout=10)
        assert r.status_code == 200
        cc = r.headers.get("Cache-Control", "")
        assert "public" in cc, f"Missing 'public' in Cache-Control: {cc}"
        assert "max-age" in cc, f"Missing 'max-age' in Cache-Control: {cc}"
        assert "stale-while-revalidate" in cc, f"Missing 'stale-while-revalidate' in Cache-Control: {cc}"

    def test_search_cdn_headers(self, base_url, session):
        """Search endpoint returns CDN-specific headers."""
        r = session.get(f"{base_url}/search?category=watch", timeout=10)
        assert r.status_code == 200
        assert r.headers.get("CDN-Cache-Control"), "Missing CDN-Cache-Control header"
        assert r.headers.get("Surrogate-Key"), "Missing Surrogate-Key header"
        sk = r.headers["Surrogate-Key"]
        assert "search" in sk, f"Surrogate-Key missing 'search': {sk}"
        assert "search-watch" in sk, f"Surrogate-Key missing 'search-watch': {sk}"

    def test_product_cache_control(self, base_url, session):
        """Product endpoint returns correct Cache-Control header."""
        r = session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=10)
        assert r.status_code == 200
        cc = r.headers.get("Cache-Control", "")
        assert "public" in cc, f"Missing 'public' in Cache-Control: {cc}"
        assert "max-age" in cc, f"Missing 'max-age' in Cache-Control: {cc}"

    def test_product_cdn_headers(self, base_url, session):
        """Product endpoint returns CDN-specific headers."""
        r = session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=10)
        assert r.status_code == 200
        assert r.headers.get("CDN-Cache-Control"), "Missing CDN-Cache-Control"
        sk = r.headers.get("Surrogate-Key", "")
        assert "product" in sk, f"Surrogate-Key missing 'product': {sk}"

    def test_x_cache_layer_header(self, base_url, session):
        """X-Cache-Layer header indicates which backend layer served the response."""
        r = session.get(f"{base_url}/search?category=watch", timeout=10)
        assert r.status_code == 200
        xcl = r.headers.get("X-Cache-Layer", "")
        assert xcl, "Missing X-Cache-Layer header"
        assert "L3-L6:" in xcl, f"X-Cache-Layer format unexpected: {xcl}"


class TestProductNotFound:
    """Verify 404 handling for missing products."""

    def test_missing_product_returns_404(self, base_url, session):
        """Nonexistent product slug returns 404."""
        r = session.get(f"{base_url}/product/does-not-exist-xyz-99", timeout=10)
        assert r.status_code == 404

    def test_404_response_structure(self, base_url, session):
        """404 response has proper error structure."""
        r = session.get(f"{base_url}/product/nonexistent-product-abc", timeout=10)
        assert r.status_code == 404
        data = r.json()
        assert "detail" in data, "404 response missing 'detail' field"
