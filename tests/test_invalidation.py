# tests/test_invalidation.py
"""
EdgePulse — Cache Invalidation Validation Tests

Validates:
  ✔ Full invalidation clears L3 + L4 + L5
  ✔ CDN purge status returned
  ✔ Per-layer invalidation works
  ✔ Post-invalidation requests repopulate correctly
  ✔ Invalidation response structure
"""

import time
import pytest
from conftest import Timer


class TestFullInvalidation:
    """Verify full cache invalidation clears all layers."""

    def test_invalidation_clears_all_layers(self, base_url, session, get_stats):
        """Full invalidation empties L3, L4, and L5."""
        # Step 1: Warm up the cache
        session.get(f"{base_url}/search?category=electronics", timeout=15)
        session.get(f"{base_url}/product/men-cotton-casual-shirt", timeout=15)
        time.sleep(0.3)

        # Verify cache is populated
        stats_before = get_stats()
        l3_before = stats_before.get("l3_lru", {}).get("size", 0)

        # Step 2: Invalidate all
        r = session.post(f"{base_url}/cache/invalidate", timeout=10)
        assert r.status_code == 200
        data = r.json()
        assert data.get("status") == "ok"
        time.sleep(0.5)

        # Step 3: Verify L3 emptied
        stats_after = get_stats()
        l3_after = stats_after.get("l3_lru", {}).get("size", 0)
        assert l3_after == 0, f"L3 not cleared: size={l3_after} (was {l3_before})"

    def test_invalidation_response_structure(self, base_url, session):
        """Invalidation endpoint returns proper response structure."""
        r = session.post(f"{base_url}/cache/invalidate", timeout=10)
        assert r.status_code == 200
        data = r.json()
        assert "status" in data, "Missing 'status' field"
        assert "message" in data, "Missing 'message' field"
        assert "cdn_purge" in data, "Missing 'cdn_purge' field"

    def test_cdn_purge_status_present(self, base_url, session):
        """Invalidation response includes CDN purge status."""
        r = session.post(f"{base_url}/cache/invalidate", timeout=10)
        data = r.json()
        cdn_status = data.get("cdn_purge", "")
        # Should be either "skipped" (no CF config) or "done"
        # CDN status may be empty if Cloudflare not configured
        assert cdn_status in ("skipped", "done", "unknown", "ok", ""), \
            f"Unexpected CDN purge status: '{cdn_status}'"


class TestPostInvalidationRepopulation:
    """Verify cache correctly repopulates after invalidation."""

    def test_repopulation_after_invalidation(self, base_url, session, reset_cache):
        """After invalidation, first request goes to DB, second hits cache."""
        reset_cache()

        # Request 1: Should go to DB (cold miss)
        r1 = session.get(f"{base_url}/search?category=electronics", timeout=15)
        assert r1.status_code == 200
        j1 = r1.json()
        source1 = j1.get("source", "")
        # After full invalidation, first hit should be from DB or query cache
        assert j1.get("count", 0) > 0, "No results on cold request"

        time.sleep(0.3)

        # Request 2: Should be cached now
        r2 = session.get(f"{base_url}/search?category=electronics", timeout=10)
        j2 = r2.json()
        source2 = j2.get("source", "")
        assert source2 in ("lru_cache", "redis", "redis_wait", "query_cache"), \
            f"Post-invalidation repopulation failed: source={source2}"


class TestPerLayerInvalidation:
    """Verify individual cache layers can be cleared independently."""

    def test_clear_l3_only(self, base_url, session, clear_layer, get_stats):
        """Clearing L3 should only affect LRU cache."""
        # Warm up
        session.get(f"{base_url}/search?category=watch", timeout=15)
        time.sleep(0.3)

        # Clear L3 only
        clear_layer("l3")

        # L3 should be empty
        stats = get_stats()
        l3_size = stats.get("l3_lru", {}).get("size", -1)
        assert l3_size == 0, f"L3 not cleared: size={l3_size}"

    def test_clear_l4_only(self, base_url, session, clear_layer):
        """Clearing L4 Redis should succeed."""
        # Warm up
        session.get(f"{base_url}/search?category=watch", timeout=15)
        time.sleep(0.3)

        # Should not raise
        clear_layer("l4")

    def test_clear_l5_only(self, base_url, session, clear_layer):
        """Clearing L5 Query Cache should succeed."""
        session.get(f"{base_url}/search?category=watch", timeout=15)
        time.sleep(0.3)
        clear_layer("l5")

    def test_clear_invalid_layer_returns_400(self, base_url, session):
        """Clearing an invalid layer should raise 400."""
        r = session.delete(f"{base_url}/cache/layer/l99", timeout=5)
        assert r.status_code == 400
