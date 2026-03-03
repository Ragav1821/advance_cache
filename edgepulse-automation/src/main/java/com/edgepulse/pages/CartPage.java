package com.edgepulse.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;

import java.util.List;
import java.util.stream.Collectors;

/**
 * Page Object for the Shopping Cart Page.
 * Handles cart item management, quantity updates, and checkout navigation.
 */
public class CartPage extends BasePage {

    // ─── Locators ────────────────────────────────────────────────

    private final By cartItems          = By.cssSelector(".cart-item, .cart-product, tr.cart-row");
    private final By cartItemNames      = By.cssSelector(".cart-item .item-name, .cart-product-name, .cart-item-title");
    private final By cartItemPrices     = By.cssSelector(".cart-item .item-price, .cart-product-price");
    private final By cartItemQuantities = By.cssSelector(".cart-item .item-quantity, .cart-quantity input");
    private final By removeButtons      = By.cssSelector(".remove-item, .cart-remove, button.remove");
    private final By totalPrice         = By.cssSelector(".cart-total, .total-price, .order-total");
    private final By checkoutButton     = By.cssSelector(".checkout-btn, #checkout, a[href*='checkout']");
    private final By emptyCartMessage   = By.cssSelector(".empty-cart, .cart-empty, .no-items");
    private final By continueShoppingBtn= By.cssSelector(".continue-shopping, a[href='/']");
    private final By cartBadge          = By.cssSelector(".cart-badge, .cart-count, .badge");
    private final By subtotalPrice      = By.cssSelector(".subtotal, .cart-subtotal");
    private final By updateCartButton   = By.cssSelector(".update-cart, button.update");

    public CartPage(WebDriver driver) {
        super(driver);
    }

    // ─── Cart Information ────────────────────────────────────────

    /**
     * Returns the number of items in the cart.
     */
    public int getCartItemCount() {
        return getElementCount(cartItems);
    }

    /**
     * Gets names of all items in the cart.
     */
    public List<String> getCartItemNames() {
        List<WebElement> elements = driver.findElements(cartItemNames);
        return elements.stream()
                .map(el -> el.getText().trim())
                .collect(Collectors.toList());
    }

    /**
     * Gets the total price text.
     */
    public String getTotalPrice() {
        return getText(totalPrice);
    }

    /**
     * Gets the subtotal price text.
     */
    public String getSubtotalPrice() {
        return getText(subtotalPrice);
    }

    /**
     * Checks if the cart is empty.
     */
    public boolean isCartEmpty() {
        return isDisplayed(emptyCartMessage) || getCartItemCount() == 0;
    }

    /**
     * Gets the cart badge count (items indicator in header).
     */
    public String getCartBadgeText() {
        return getText(cartBadge);
    }

    // ─── Cart Actions ────────────────────────────────────────────

    /**
     * Removes the item at the specified index (0-based).
     */
    public CartPage removeItem(int index) {
        List<WebElement> buttons = driver.findElements(removeButtons);
        if (index >= 0 && index < buttons.size()) {
            buttons.get(index).click();
        } else {
            throw new IndexOutOfBoundsException(
                    "Remove index " + index + " out of range. Total: " + buttons.size());
        }
        return this;
    }

    /**
     * Removes all items from the cart.
     */
    public CartPage removeAllItems() {
        List<WebElement> buttons = driver.findElements(removeButtons);
        for (int i = buttons.size() - 1; i >= 0; i--) {
            buttons.get(i).click();
            // Re-fetch after DOM updates
            try { Thread.sleep(500); } catch (InterruptedException ignored) {}
            buttons = driver.findElements(removeButtons);
        }
        return this;
    }

    /**
     * Updates the quantity of a cart item at the given index.
     */
    public CartPage updateQuantity(int index, String quantity) {
        List<WebElement> quantityInputs = driver.findElements(cartItemQuantities);
        if (index >= 0 && index < quantityInputs.size()) {
            WebElement input = quantityInputs.get(index);
            input.clear();
            input.sendKeys(quantity);
        }
        return this;
    }

    /**
     * Clicks the Update Cart button (if available).
     */
    public CartPage clickUpdateCart() {
        click(updateCartButton);
        return this;
    }

    // ─── Navigation ──────────────────────────────────────────────

    /**
     * Clicks the Checkout button.
     */
    public void proceedToCheckout() {
        scrollToElement(checkoutButton);
        click(checkoutButton);
    }

    /**
     * Checks if the Checkout button is visible and enabled.
     */
    public boolean isCheckoutEnabled() {
        return isEnabled(checkoutButton);
    }

    /**
     * Clicks Continue Shopping to return to the home page.
     */
    public void continueShopping() {
        click(continueShoppingBtn);
    }

    /**
     * Verifies the cart page is loaded.
     */
    public boolean isCartPageLoaded() {
        return getCurrentUrl().contains("cart") ||
               getCartItemCount() > 0 ||
               isDisplayed(emptyCartMessage);
    }
}
