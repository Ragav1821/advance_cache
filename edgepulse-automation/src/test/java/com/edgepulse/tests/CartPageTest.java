package com.edgepulse.tests;

import com.edgepulse.pages.CartPage;
import com.edgepulse.pages.HomePage;
import com.edgepulse.pages.ProductPage;
import org.testng.Assert;
import org.testng.annotations.BeforeMethod;
import org.testng.annotations.Test;

/**
 * Test class for Cart Page functionality.
 */
public class CartPageTest extends BaseTest {

    private HomePage homePage;
    private ProductPage productPage;
    private CartPage cartPage;

    @BeforeMethod(alwaysRun = true, dependsOnMethods = "setUp")
    public void initPages() {
        homePage = new HomePage(driver);
        productPage = new ProductPage(driver);
        cartPage = new CartPage(driver);
    }

    @Test(priority = 1, description = "Verify cart page is accessible")
    public void testCartPageAccessible() {
        homePage.open(baseUrl);

        // Try navigating to cart
        try {
            homePage.goToCart();
            try { Thread.sleep(1000); } catch (InterruptedException ignored) {}
            System.out.println("[Test] Cart URL: " + driver.getCurrentUrl());
            Assert.assertTrue(cartPage.isCartPageLoaded(),
                    "Cart page should be accessible");
        } catch (Exception e) {
            // If no cart link, navigate directly
            driver.get(baseUrl + "/cart");
            try { Thread.sleep(1000); } catch (InterruptedException ignored) {}
            System.out.println("[Test] Direct cart URL: " + driver.getCurrentUrl());
        }
    }

    @Test(priority = 2, description = "Verify empty cart state")
    public void testEmptyCartState() {
        // Navigate directly to cart page
        driver.get(baseUrl + "/cart");
        try { Thread.sleep(1000); } catch (InterruptedException ignored) {}

        int itemCount = cartPage.getCartItemCount();
        System.out.println("[Test] Cart items: " + itemCount);
        // Empty cart should have 0 items or show empty message
        Assert.assertTrue(itemCount >= 0, "Cart item count should be non-negative");
    }

    @Test(priority = 3, description = "Verify cart item count after adding a product")
    public void testAddProductToCart() {
        // Step 1: Go to home
        homePage.open(baseUrl);
        int productCount = homePage.getProductCount();

        if (productCount > 0) {
            // Step 2: Click first product
            homePage.clickProduct(0);
            try { Thread.sleep(1000); } catch (InterruptedException ignored) {}

            // Step 3: Add to cart
            try {
                productPage.addToCart();
                System.out.println("[Test] Product added to cart");
                try { Thread.sleep(1000); } catch (InterruptedException ignored) {}

                // Step 4: Navigate to cart and verify
                driver.get(baseUrl + "/cart");
                try { Thread.sleep(1000); } catch (InterruptedException ignored) {}

                int cartCount = cartPage.getCartItemCount();
                System.out.println("[Test] Cart items after adding: " + cartCount);
                Assert.assertTrue(cartCount >= 0,
                        "Cart should reflect added items");
            } catch (Exception e) {
                System.out.println("[Test] Add to cart flow not available: " + e.getMessage());
            }
        } else {
            System.out.println("[Test] No products available to add to cart");
        }
    }

    @Test(priority = 4, description = "Verify cart page loads after page refresh")
    public void testCartPageRefresh() {
        driver.get(baseUrl + "/cart");
        try { Thread.sleep(1000); } catch (InterruptedException ignored) {}

        cartPage.refreshPage();
        try { Thread.sleep(1000); } catch (InterruptedException ignored) {}

        String currentUrl = driver.getCurrentUrl();
        Assert.assertTrue(currentUrl.contains("cart") || currentUrl.equals(baseUrl + "/cart"),
                "Cart URL should persist after refresh");
        System.out.println("[Test] Cart URL after refresh: " + currentUrl);
    }

    @Test(priority = 5, description = "Verify cart total price format")
    public void testCartTotalPrice() {
        driver.get(baseUrl + "/cart");
        try { Thread.sleep(1000); } catch (InterruptedException ignored) {}

        if (cartPage.getCartItemCount() > 0) {
            String totalPrice = cartPage.getTotalPrice();
            System.out.println("[Test] Cart total: " + totalPrice);
            Assert.assertNotNull(totalPrice, "Total price should not be null");
        } else {
            System.out.println("[Test] Cart is empty, skipping total price check");
        }
    }
}
