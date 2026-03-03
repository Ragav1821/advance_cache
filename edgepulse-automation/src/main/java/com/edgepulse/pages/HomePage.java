package com.edgepulse.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;

import java.util.List;
import java.util.stream.Collectors;

/**
 * Page Object for the Home Page.
 * Handles navigation, product listing, search, and category interactions.
 */
public class HomePage extends BasePage {

    // ─── Locators ────────────────────────────────────────────────

    private final By searchInput        = By.cssSelector("input[type='search'], input[name='search'], #search-input, .search-bar input");
    private final By searchButton       = By.cssSelector("button[type='submit'], .search-btn, #search-button");
    private final By productCards       = By.cssSelector(".product-card, .product-item, .product");
    private final By productNames       = By.cssSelector(".product-card h3, .product-name, .product-title");
    private final By productPrices      = By.cssSelector(".product-card .price, .product-price");
    private final By navLinks           = By.cssSelector("nav a, .navbar a, .nav-link");
    private final By heroSection        = By.cssSelector(".hero, .hero-section, .banner");
    private final By categoryLinks      = By.cssSelector(".category, .category-link, .category-item");
    private final By cartIcon           = By.cssSelector(".cart-icon, .cart-link, a[href*='cart']");
    private final By pageLoader         = By.cssSelector(".loader, .spinner, .loading");

    public HomePage(WebDriver driver) {
        super(driver);
    }

    // ─── Page Actions ────────────────────────────────────────────

    /**
     * Navigates to the home page using base URL from config.
     */
    public HomePage open(String baseUrl) {
        navigateTo(baseUrl);
        return this;
    }

    /**
     * Checks if the home page has loaded successfully.
     */
    public boolean isPageLoaded() {
        try {
            return driver.getTitle() != null && !driver.getTitle().isEmpty();
        } catch (Exception e) {
            return false;
        }
    }

    /**
     * Searches for a product by keyword.
     */
    public HomePage searchProduct(String keyword) {
        type(searchInput, keyword);
        click(searchButton);
        return this;
    }

    /**
     * Returns the number of product cards displayed.
     */
    public int getProductCount() {
        return getElementCount(productCards);
    }

    /**
     * Returns a list of all product names displayed on the page.
     */
    public List<String> getProductNames() {
        List<WebElement> elements = waitForAllVisible(productNames);
        return elements.stream()
                .map(el -> el.getText().trim())
                .collect(Collectors.toList());
    }

    /**
     * Clicks on a product card by its index (0-based).
     */
    public void clickProduct(int index) {
        List<WebElement> products = driver.findElements(productCards);
        if (index >= 0 && index < products.size()) {
            products.get(index).click();
        } else {
            throw new IndexOutOfBoundsException(
                    "Product index " + index + " out of range. Total: " + products.size());
        }
    }

    /**
     * Clicks on a product by its name.
     */
    public void clickProductByName(String productName) {
        List<WebElement> names = driver.findElements(productNames);
        for (WebElement el : names) {
            if (el.getText().trim().equalsIgnoreCase(productName)) {
                el.click();
                return;
            }
        }
        throw new RuntimeException("Product not found: " + productName);
    }

    /**
     * Checks if the hero/banner section is displayed.
     */
    public boolean isHeroSectionDisplayed() {
        return isDisplayed(heroSection);
    }

    /**
     * Returns the count of navigation links.
     */
    public int getNavLinkCount() {
        return getElementCount(navLinks);
    }

    /**
     * Clicks on the cart icon.
     */
    public void goToCart() {
        click(cartIcon);
    }

    /**
     * Checks if the search input is visible.
     */
    public boolean isSearchVisible() {
        return isDisplayed(searchInput);
    }
}
