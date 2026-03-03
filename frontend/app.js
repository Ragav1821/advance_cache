// Auto-detect backend: use local during dev, production otherwise
const API_BASE = window.location.hostname === '127.0.0.1' || window.location.hostname === 'localhost'
    ? 'http://127.0.0.1:8000'
    : 'https://adance-cache.onrender.com';
// Error image for fallback
const ERROR_IMG_SRC = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iODgiIGhlaWdodD0iODgiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyIgc3Ryb2tlPSIjMDAwIiBzdHJva2UtbGluZWpvaW49InJvdW5kIiBvcGFjaXR5PSIuMyIgZmlsbD0ibm9uZSIgc3Ryb2tlLXdpZHRoPSIzLjciPjxyZWN0IHg9IjE2IiB5PSIxNiIgd2lkdGg9IjU2IiBoZWlnaHQ9IjU2IiByeD0iNiIvPjxwYXRoIGQ9Im0xNiA1OCAxNi0xOCAzMiAzMiIvPjxjaXJjbGUgY3g9IjUzIiBjeT0iMzUiIHI9IjciLz48L3N2Zz4KCg==';
// ========================================
// State Management
// ========================================

let currentView = 'home';
let currentQuery = '';
let isSearching = false;
let panelAutoCloseTimer = null;

// ========================================
// DOM Elements
// ========================================

const heroSection = document.getElementById('hero-section');
const searchSection = document.getElementById('search-section');
const searchForm = document.getElementById('search-form');
const searchInput = document.getElementById('search-input');
const searchButton = document.getElementById('search-button');
const backButton = document.getElementById('back-button');
const productsGrid = document.getElementById('products-grid');
const resultsTitle = document.getElementById('results-title');
const resultsSubtitle = document.getElementById('results-subtitle');
const noResults = document.getElementById('no-results');
const performancePanel = document.getElementById('performance-panel');
const closePanel = document.getElementById('close-panel');
const invalidateBtn = document.getElementById('invalidate-btn');
const warmBtn = document.getElementById('warm-btn');
const cacheStatus = document.getElementById('cache-status');
const cacheSource = document.getElementById('cache-source');
const responseTime = document.getElementById('response-time');
const roundTrip = document.getElementById('round-trip');
const toastContainer = document.getElementById('toast-container');

// ========================================
// Toast Notifications
// ========================================

function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;

    const iconSvg = type === 'success'
        ? '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>'
        : '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/></svg>';

    toast.innerHTML = `
    <span class="toast-icon">${iconSvg}</span>
    <span class="toast-message">${message}</span>
  `;

    toastContainer.appendChild(toast);

    // Auto-remove after 3 seconds
    setTimeout(() => {
        toast.classList.add('toast-out');
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ========================================
// View Management
// ========================================

function showHomeView() {
    currentView = 'home';
    heroSection.classList.remove('hidden');
    searchSection.classList.add('hidden');
    performancePanel.classList.add('hidden');
    clearPanelTimer();
}

function showSearchView() {
    currentView = 'search';
    heroSection.classList.add('hidden');
    searchSection.classList.remove('hidden');
}

// ─── Admin Key (stored in sessionStorage, settable via ?admin_key= URL param) ─
const _urlAdminKey = new URLSearchParams(window.location.search).get('admin_key');
if (_urlAdminKey) sessionStorage.setItem('admin_key', _urlAdminKey);
function getAdminKey() { return sessionStorage.getItem('admin_key') || ''; }
function authHeaders() {
    const key = getAdminKey();
    return key ? { 'X-API-Key': key } : {};
}

async function handleInvalidateCache() {
    try {
        const res = await fetch(`${API_BASE}/cache/invalidate`, {
            method: 'POST',
            headers: authHeaders(),
        });
        if (res.status === 401) {
            showToast('Admin key required. Add ?admin_key=YOUR_KEY to URL', 'error');
            return;
        }
        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        // L0: Clear Service Worker API cache
        if (navigator.serviceWorker && navigator.serviceWorker.controller) {
            const mc = new MessageChannel();
            navigator.serviceWorker.controller.postMessage(
                { type: 'CLEAR_API_CACHE' }, [mc.port2]
            );
        }
        showToast('All caches invalidated (L0–L5)', 'error');
    } catch (e) {
        showToast(`Invalidate failed: ${e.message}`, 'error');
    }
}

async function handleWarmCache() {
    try {
        const res = await fetch(`${API_BASE}/cache/warm`, {
            method: 'POST',
            headers: authHeaders(),
        });
        if (res.status === 401) {
            showToast('Admin key required. Add ?admin_key=YOUR_KEY to URL', 'error');
            return;
        }
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        showToast('Cache warmed ✅', 'success');
    } catch (e) {
        showToast(`Warm failed: ${e.message}`, 'error');
    }
}


// ========================================
// Search Functionality
// ========================================

function setSearchLoading(loading) {
    isSearching = loading;
    const searchText = searchButton.querySelector('.search-text');
    const loaderIcon = searchButton.querySelector('.loader-icon');

    if (loading) {
        searchText.classList.add('hidden');
        loaderIcon.classList.remove('hidden');
        searchButton.disabled = true;
    } else {
        searchText.classList.remove('hidden');
        loaderIcon.classList.add('hidden');
        searchButton.disabled = false;
    }
}

function renderSkeletons() {
    productsGrid.innerHTML = '';
    for (let i = 0; i < 6; i++) {
        const skeleton = document.createElement('div');
        skeleton.className = 'skeleton-card';
        skeleton.innerHTML = `
      <div class="skeleton-image"></div>
      <div class="skeleton-line short"></div>
      <div class="skeleton-line medium"></div>
      <div class="skeleton-line full"></div>
      <div class="skeleton-buttons">
        <div class="skeleton-button"></div>
        <div class="skeleton-button"></div>
      </div>
    `;
        productsGrid.appendChild(skeleton);
    }
    noResults.classList.add('hidden');
    resultsTitle.textContent = 'Querying Cache Cluster...';
    resultsSubtitle.classList.add('hidden');
}

function renderProducts(products) {
    productsGrid.innerHTML = '';

    if (products.length === 0) {
        noResults.classList.remove('hidden');
        resultsTitle.textContent = 'Found 0 Results';
        resultsSubtitle.classList.remove('hidden');
        return;
    }

    noResults.classList.add('hidden');
    resultsTitle.textContent = `Found ${products.length} Results`;
    resultsSubtitle.classList.remove('hidden');

    products.forEach((product, index) => {
        const card = document.createElement('div');
        card.className = 'product-card';
        card.style.animationDelay = `${index * 0.05}s`;

        card.innerHTML = `
          <div class="card-image-container">
            <img 
              src="${product.image}" 
              alt="${product.name}" 
              class="card-image"
              onerror="handleImageError(this, '${product.image}')"
            >
            <span class="card-category">${product.category}</span>
          </div>
          <div class="card-content">
            <div class="card-header">
              <div class="card-rating">
                <svg class="star-icon" xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                  <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
                </svg>
                <span class="rating-value">${product.rating}</span>
              </div>
              <span class="card-price">$${product.price.toFixed(2)}</span>
            </div>
            <h3 class="card-title">${product.name}</h3>
            <p class="card-description">
              Experience next-generation performance with the ${product.name.toLowerCase()}.
            </p>
            <div class="card-buttons">
              <button class="btn-add-cart">Add to Cart</button>
              <button class="btn-buy-now">Buy Now</button>
            </div>
          </div>
        `;

        // ✅ CLICK HANDLER — CORRECT PLACE
        card.addEventListener("click", () => {
            window.location.href = `product-detail.html?slug=${product.slug}`;
        });

        productsGrid.appendChild(card);
    });
}


// Image error handler — swaps failed Unsplash/cert-error images with a reliable picsum fallback.
// Uses a hash of the original URL so each product consistently gets the same fallback photo.
window.handleImageError = function (img, originalSrc) {
    // Guard against infinite loop if picsum itself ever fails
    if (img.dataset.failed) return;
    img.dataset.failed = '1';

    // Simple numeric hash → consistent picsum seed per image URL
    let hash = 0;
    for (let i = 0; i < (originalSrc || '').length; i++) {
        hash = (hash * 31 + originalSrc.charCodeAt(i)) & 0x7fffffff;
    }
    const seed = (hash % 900) + 100; // 100–999

    img.src = `https://picsum.photos/seed/${seed}/600/400`;
    img.style.objectFit = 'cover';
};



async function handleSearch(query) {
    if (!query.trim()) {
        showToast("Please enter a search term", "error");
        return;
    }

    currentQuery = query;
    setSearchLoading(true);
    showSearchView();
    hidePerformancePanel();
    renderSkeletons();

    const url = `${API_BASE}/search?category=${encodeURIComponent(query)}`;

    const start = performance.now();   // ⏱️ RTT START

    try {
        const res = await fetch(url);
        const json = await res.json();

        const end = performance.now(); // ⏱️ RTT END
        const realRTT = Math.round(end - start);

        renderProducts(
            json.data.map(p => ({
                name: p.name,
                slug: p.slug,
                price: p.price,
                rating: p.rating ?? 4.5,
                image: p.image,
                category: p.category
            }))
        );

        showPerformancePanel({
            status: json.source === "db" ? "MISS" : "HIT",
            source: json.source,
            responseTime: json.timings_ms.total, // backend time
            roundTripTime: realRTT               // REAL RTT
        });

    } catch (err) {
        console.error(err);
        showToast("Backend error", "error");
    } finally {
        setSearchLoading(false);
    }
}

// ========================================
// Performance Panel
// ========================================

function clearPanelTimer() {
    if (panelAutoCloseTimer) {
        clearTimeout(panelAutoCloseTimer);
        panelAutoCloseTimer = null;
    }
}

function showPerformancePanel(metrics) {
    clearPanelTimer();

    // Update status
    const isHit = metrics.status === 'HIT';
    cacheStatus.textContent = metrics.status;
    cacheStatus.className = `cache-status ${isHit ? 'status-hit' : 'status-miss'}`;

    // Update metrics
    cacheSource.textContent = metrics.source;
    responseTime.textContent = `${metrics.responseTime}ms`;
    responseTime.className = `metric-value ${metrics.responseTime < 50 ? 'metric-fast' : 'metric-slow'}`;
    roundTrip.textContent = `${metrics.roundTripTime}ms`;
    roundTrip.className = `metric-value ${metrics.roundTripTime < 100 ? 'metric-blue' : ''}`;

    // Show panel
    performancePanel.classList.remove('hidden');

    // Auto-close after 10 seconds
    panelAutoCloseTimer = setTimeout(() => {
        hidePerformancePanel();
    }, 10000);
}

function hidePerformancePanel() {
    clearPanelTimer();
    performancePanel.classList.add('hidden');
}


// ========================================
// Event Listeners
// ========================================

searchForm.addEventListener('submit', (e) => {
    e.preventDefault();
    handleSearch(searchInput.value);
});

backButton.addEventListener('click', () => {
    showHomeView();
    searchInput.value = '';
});

closePanel.addEventListener('click', hidePerformancePanel);
invalidateBtn.addEventListener('click', handleInvalidateCache);
warmBtn.addEventListener('click', handleWarmCache);

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    showHomeView();
});


// ========================================
// Automatic Offline Detection (Stage 5)
// ========================================
// Detects real network loss (WiFi off, Ethernet unplugged)
// and auto-redirects to offline.html

window.addEventListener('offline', () => {
    console.log('[App] Network lost — redirecting to offline page');
    window.location.href = './offline.html';
});

window.addEventListener('online', () => {
    console.log('[App] Network restored');
    showToast('Back online! 🌐', 'success');
});
