// ========================================
// Product Detail Page JavaScript
// Fetches product data from local JSON or backend API
// ========================================

// API Configuration
const LOCAL_PRODUCTS_URL = './products.json';
// Auto-detect backend: use local during dev, production otherwise
const API_BASE_URL = window.location.hostname === '127.0.0.1' || window.location.hostname === 'localhost'
    ? 'http://127.0.0.1:8000'
    : 'https://adance-cache.onrender.com';

// Mock products data (fallback when backend is unavailable)
const MOCK_PRODUCTS = {
    "1": {
        id: "1",
        name: "Quantum Sound Pro Headphones",
        price: 299.99,
        rating: 4.8,
        image: "https://picsum.photos/seed/headphones-pro/600/400",
        category: "Audio",
        description: "Experience next-generation sound with the Quantum Sound Pro Headphones. Featuring advanced noise cancellation, premium drivers, and all-day comfort. Perfect for audiophiles and professionals alike."
    },
    "2": {
        id: "2",
        name: "Sound Pro Headphones",
        price: 299.99,
        rating: 4.8,
        image: "https://picsum.photos/seed/headphones-sound/600/400",
        category: "Audio",
        description: "Premium wireless headphones with crystal-clear audio and extended battery life. Ideal for music lovers who demand the best sound quality."
    },
    "3": {
        id: "3",
        name: "Infinity Watch Series 9",
        price: 449.00,
        rating: 4.9,
        image: "https://picsum.photos/seed/smartwatch-9/600/400",
        category: "Wearables",
        description: "The ultimate smartwatch experience. Track your fitness, stay connected, and express your style with the Infinity Watch Series 9."
    },
    "4": {
        id: "4",
        name: "Nebula Ultra-Wide Monitor",
        price: 799.00,
        rating: 4.7,
        image: "https://picsum.photos/seed/monitor-ultrawide/600/400",
        category: "Computing",
        description: "Immerse yourself in stunning visuals with the Nebula Ultra-Wide Monitor. Perfect for gaming, content creation, and productivity."
    },
    "5": {
        id: "5",
        name: "Titan Mechanical Keyboard",
        price: 159.00,
        rating: 4.6,
        image: "https://picsum.photos/seed/keyboard-titan/600/400",
        category: "Accessories",
        description: "Feel the difference with the Titan Mechanical Keyboard. Premium switches, customizable RGB lighting, and ergonomic design for all-day typing comfort."
    },
    "6": {
        id: "6",
        name: "Aero Drone X4",
        price: 1299.00,
        rating: 4.9,
        image: "https://picsum.photos/seed/drone-aero/600/400",
        category: "Gadgets",
        description: "Capture breathtaking aerial footage with the Aero Drone X4. 4K camera, intelligent flight modes, and extended flight time for professionals and enthusiasts."
    },
    "7": {
        id: "7",
        name: "Solaris Portable Charger",
        price: 89.00,
        rating: 4.5,
        image: "https://picsum.photos/seed/charger-solaris/600/400",
        category: "Power",
        description: "Never run out of power with the Solaris Portable Charger. High-capacity battery, fast charging, and sleek design for on-the-go power."
    }
};

// ========================================
// DOM Elements
// ========================================
const loadingSection = document.getElementById('loading-section');
const productDetailSection = document.getElementById('product-detail-section');
const errorSection = document.getElementById('error-section');
const backToResults = document.getElementById('back-to-results');
const detailImage = document.getElementById('detail-image');
const detailCategory = document.getElementById('detail-category');
const detailRating = document.getElementById('detail-rating');
const detailTitle = document.getElementById('detail-title');
const detailPrice = document.getElementById('detail-price');
const detailDescText = document.getElementById('detail-desc-text');
const detailAddCart = document.getElementById('detail-add-cart');
const detailBuyNow = document.getElementById('detail-buy-now');
const performancePanel = document.getElementById('performance-panel');
const closePanel = document.getElementById('close-panel');
const cacheStatus = document.getElementById('cache-status');
const cacheSource = document.getElementById('cache-source');
const responseTime = document.getElementById('response-time');
const roundTrip = document.getElementById('round-trip');
const toastContainer = document.getElementById('toast-container');

let currentProduct = null;
let panelAutoCloseTimer = null;

// ========================================
// Get Product ID from URL
// ========================================
function getProductSlugFromUrl() {
    const urlParams = new URLSearchParams(window.location.search);
    return urlParams.get('slug');
}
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

    setTimeout(() => {
        toast.classList.add('toast-out');
        setTimeout(() => toast.remove(), 300);
    }, 3000);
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

    const isHit = metrics.status === 'HIT';
    cacheStatus.textContent = metrics.status;
    cacheStatus.className = `cache-status ${isHit ? 'status-hit' : 'status-miss'}`;

    cacheSource.textContent = metrics.source;
    responseTime.textContent = `${metrics.responseTime}ms`;
    responseTime.className = `metric-value ${metrics.responseTime < 50 ? 'metric-fast' : 'metric-slow'}`;
    roundTrip.textContent = `${metrics.roundTripTime}ms`;
    roundTrip.className = `metric-value ${metrics.roundTripTime < 100 ? 'metric-blue' : ''}`;

    performancePanel.classList.remove('hidden');

    panelAutoCloseTimer = setTimeout(() => {
        performancePanel.classList.add('hidden');
    }, 10000);
}

function hidePerformancePanel() {
    clearPanelTimer();
    performancePanel.classList.add('hidden');
}

// ========================================
// Fetch Product from Local JSON or Backend
// ========================================
async function fetchProduct(slug) {
    const startTime = performance.now();

    const response = await fetch(`${API_BASE_URL}/product/${slug}`);

    if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
    }

    const json = await response.json();
    const endTime = performance.now();

    const timings = json.timings_ms || {};

    const metrics = {
        source: json.source,
        status: json.source === "db" ? "MISS" : "HIT",
        responseTime: timings.total ?? 0,
        roundTripTime: Math.round(endTime - startTime)
    };

    return {
        product: json.data,
        metrics
    };
}

// ========================================
// Display Product
// ========================================
function displayProduct(product) {
    currentProduct = product;

    // Update page title
    document.title = `${product.name} - EcomStore`;

    // Populate product details
    detailImage.src = product.image;
    detailImage.alt = product.name;
    detailImage.onerror = function () {
        this.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iODgiIGhlaWdodD0iODgiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyIgc3Ryb2tlPSIjMDAwIiBzdHJva2UtbGluZWpvaW49InJvdW5kIiBvcGFjaXR5PSIuMyIgZmlsbD0ibm9uZSIgc3Ryb2tlLXdpZHRoPSIzLjciPjxyZWN0IHg9IjE2IiB5PSIxNiIgd2lkdGg9IjU2IiBoZWlnaHQ9IjU2IiByeD0iNiIvPjxwYXRoIGQ9Im0xNiA1OCAxNi0xOCAzMiAzMiIvPjxjaXJjbGUgY3g9IjUzIiBjeT0iMzUiIHI9IjciLz48L3N2Zz4KCg==';
    };
    detailCategory.textContent = product.category;
    detailRating.textContent = product.rating;
    detailTitle.textContent = product.name;
    detailPrice.textContent = `${product.currency} ${product.price.toFixed(2)}`;
    detailDescText.textContent = product.description || `Experience next-generation performance with the ${product.name.toLowerCase()}. Engineered for excellence and delivered at the speed of light.`;

    // Show product section, hide loading
    loadingSection.classList.add('hidden');
    productDetailSection.classList.remove('hidden');
    errorSection.classList.add('hidden');
}

function showError() {
    loadingSection.classList.add('hidden');
    productDetailSection.classList.add('hidden');
    errorSection.classList.remove('hidden');
}

// ========================================
// Initialize
// ========================================
async function init() {
    const slug = getProductSlugFromUrl();

    if (!slug) {
        showError();
        return;
    }

    try {
        const { product, metrics } = await fetchProduct(slug);
        displayProduct(product);
        showPerformancePanel(metrics);
    } catch (err) {
        console.error(err);
        showError();
    }
}

// ========================================
// Event Listeners
// ========================================
backToResults.addEventListener('click', () => {
    // Go back in history or go to index
    if (document.referrer && document.referrer.includes('index.html')) {
        window.history.back();
    } else {
        window.location.href = 'index.html';
    }
});

closePanel.addEventListener('click', hidePerformancePanel);

detailAddCart.addEventListener('click', () => {
    if (currentProduct) {
        showToast(`${currentProduct.name} added to cart!`, 'success');
    }
});

detailBuyNow.addEventListener('click', () => {
    if (currentProduct) {
        showToast(`Processing order for ${currentProduct.name}...`, 'success');
    }
});

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', init);


// ========================================
// Automatic Offline Detection (Stage 5)
// ========================================
window.addEventListener('offline', () => {
    console.log('[ProductDetail] Network lost — redirecting to offline page');
    window.location.href = './offline.html';
});

window.addEventListener('online', () => {
    console.log('[ProductDetail] Network restored');
    showToast('Back online! 🌐', 'success');
});
