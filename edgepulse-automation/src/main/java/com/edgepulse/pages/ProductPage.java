package com.edgepulse.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;

/**
 * Page Object for the Product Detail Page.
 * Handles product information display and add-to-cart functionality.
 */
public class ProductPage extends BasePage {

    // ─── Locators ────────────────────────────────────────────────

    private final By productTitle       = By.cssSelector(".product-title, .product-name, h1, h2.product-heading");
    private final By productPrice       = By.cssSelector(".product-price, .price, .current-price");
    private final By productDescription = By.cssSelector(".product-description, .description, .product-info p");
    private final By productImage       = By.cssSelector(".product-image img, .product-img, .gallery img");
    private final By addToCartButton    = By.cssSelector(".add-to-cart, #add-to-cart, button[data-action='add-to-cart']");
    private final By quantityInput      = By.cssSelector("input[name='quantity'], .quantity-input, #quantity");
    private final By quantityIncrease   = By.cssSelector(".qty-increase, .quantity-plus, button.increase");
    private final By quantityDecrease   = By.cssSelector(".qty-decrease, .quantity-minus, button.decrease");
    private final By successMessage     = By.cssSelector(".success-message, .toast-success, .alert-success");
    private final By breadcrumb         = By.cssSelector(".breadcrumb, nav[aria-label='breadcrumb']");
    private final By backButton         = By.cssSelector(".back-btn, a.back, .go-back");
    private final By stockStatus        = By.cssSelector(".stock-status, .availability, .in-stock");

    public ProductPage(WebDriver driver) {
        super(driver);
    }

    // ─── Product Information ─────────────────────────────────────

    /**
     * Gets the product title/name.
     */
    public String getProductTitle() {
        return getText(productTitle);
    }

    /**
     * Gets the product price text.
     */
    public String getProductPrice() {
        return getText(productPrice);
    }

    /**
     * Gets the product description.
     */
    public String getProductDescription() {
        return getText(productDescription);
    }

    /**
     * Checks if the product image is displayed.
     */
    public boolean isProductImageDisplayed() {
        return isDisplayed(productImage);
    }

    /**
     * Checks if stock status is visible.
     */
    public boolean isStockStatusVisible() {
        return isDisplayed(stockStatus);
    }

    // ─── Cart Actions ────────────────────────────────────────────

    /**
     * Clicks the Add to Cart button.
     */
    public ProductPage addToCart() {
        scrollToElement(addToCartButton);
        click(addToCartButton);
        return this;
    }

    /**
     * Sets the product quantity before adding to cart.
     */
    public ProductPage setQuantity(String quantity) {
        type(quantityInput, quantity);
        return this;
    }

    /**
     * Increases quantity by clicking the + button.
     */
    public ProductPage increaseQuantity() {
        click(quantityIncrease);
        return this;
    }

    /**
     * Decreases quantity by clicking the - button.
     */
    public ProductPage decreaseQuantity() {
        click(quantityDecrease);
        return this;
    }

    /**
     * Checks if the add-to-cart success message is displayed.
     */
    public boolean isSuccessMessageDisplayed() {
        return isDisplayed(successMessage);
    }

    /**
     * Gets the success message text.
     */
    public String getSuccessMessage() {
        return getText(successMessage);
    }

    // ─── Navigation ──────────────────────────────────────────────

    /**
     * Checks if the Add to Cart button is enabled.
     */
    public boolean isAddToCartEnabled() {
        return isEnabled(addToCartButton);
    }

    /**
     * Clicks the back button to return to the previous page.
     */
    public void goBack() {
        click(backButton);
    }

    /**
     * Checks if breadcrumb navigation is visible.
     */
    public boolean isBreadcrumbVisible() {
        return isDisplayed(breadcrumb);
    }

    /**
     * Checks if the page has product content loaded.
     */
    public boolean isProductLoaded() {
        return isDisplayed(productTitle) && isDisplayed(productPrice);
    }
}
