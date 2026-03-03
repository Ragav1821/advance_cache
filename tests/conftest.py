# tests/conftest.py
"""
EdgePulse — Shared Test Configuration

Provides:
  - BASE_URL fixture (localhost or Render via env var)
  - Sync HTTP session fixture (requests)
  - Async HTTP client fixture (httpx)
  - Cache reset helpers
  - Layer-specific clear helpers
  - Test timing utilities
"""

import os
import time
import pytest
import requests
import httpx

# ─── Configuration ─────────────────────────────────────────
DEFAULT_LOCAL_URL = "http://localhost:8000"
DEFAULT_RENDER_URL = "https://adance-cache.onrender.com"


@pytest.fixture(scope="session")
def base_url():
    """
    Resolve the target URL.
    Priority: BASE_URL env var > localhost > Render
    """
    url = os.getenv("BASE_URL", "").strip()
    if url:
        return url.rstrip("/")

    # Try localhost first
    try:
        r = requests.get(f"{DEFAULT_LOCAL_URL}/health", timeout=3)
        if r.status_code == 200:
            return DEFAULT_LOCAL_URL
    except Exception:
        pass

    # Fall back to Render
    return DEFAULT_RENDER_URL


@pytest.fixture(scope="session")
def session():
    """Reusable HTTP session for connection pooling (sync)."""
    s = requests.Session()
    s.headers.update({"Accept": "application/json"})
    yield s
    s.close()


@pytest.fixture(scope="session")
def async_client(base_url):
    """Reusable async HTTP client (httpx)."""
    client = httpx.AsyncClient(
        base_url=base_url,
        timeout=30.0,
        headers={"Accept": "application/json"},
    )
    yield client
    # Note: closed in finalizer since we can't await in sync fixture teardown


@pytest.fixture
def reset_cache(base_url, session):
    """Invalidate all caches before a test."""
    def _reset():
        session.post(f"{base_url}/cache/invalidate", timeout=10)
        time.sleep(0.5)  # Allow propagation across layers
    return _reset


@pytest.fixture
def clear_layer(base_url, session):
    """Clear a specific cache layer."""
    def _clear(layer_name: str):
        resp = session.delete(f"{base_url}/cache/layer/{layer_name}", timeout=10)
        assert resp.status_code == 200, f"Failed to clear {layer_name}: {resp.text}"
        time.sleep(0.2)
    return _clear


@pytest.fixture
def get_stats(base_url, session):
    """Fetch current cache stats."""
    def _stats():
        resp = session.get(f"{base_url}/cache/stats", timeout=5)
        return resp.json()
    return _stats


class Timer:
    """Context manager to measure request duration."""
    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, *args):
        self.elapsed_ms = round((time.perf_counter() - self.start) * 1000, 2)
