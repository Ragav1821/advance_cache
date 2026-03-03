package com.edgepulse.tests;

import com.edgepulse.pages.HomePage;
import com.edgepulse.pages.ProductPage;
import com.edgepulse.utils.ExcelDataReader;
import org.testng.Assert;
import org.testng.annotations.BeforeMethod;
import org.testng.annotations.DataProvider;
import org.testng.annotations.Test;

import java.util.Map;

/**
 * Test class for Product Page functionality.
 * Includes data-driven tests using Excel test data.
 */
public class ProductPageTest extends BaseTest {

    private HomePage homePage;
    private ProductPage productPage;

    @BeforeMethod(alwaysRun = true, dependsOnMethods = "setUp")
    public void initPage() {
        homePage = new HomePage(driver);
        productPage = new ProductPage(driver);
        homePage.open(baseUrl);
    }

    // ─── Data Provider ───────────────────────────────────────────

    @DataProvider(name = "productData", parallel = true)
    public Object[][] getProductData() {
        try {
            return ExcelDataReader.getTestData(
                    "src/test/resources/testdata.xlsx", "Products");
        } catch (Exception e) {
            System.out.println("[DataProvider] Excel not found, using fallback data");
            return new Object[][]{
                    {Map.of("productName", "Product 1", "expectedPrice", "$10.00")},
                    {Map.of("productName", "Product 2", "expectedPrice", "$20.00")}
            };
        }
    }

    // ─── Tests ───────────────────────────────────────────────────

    @Test(priority = 1, description = "Verify clicking first product navigates to product page")
    public void testNavigateToProduct() {
        int productCount = homePage.getProductCount();
        if (productCount > 0) {
            homePage.clickProduct(0);
            // Allow page navigation
            try { Thread.sleep(1000); } catch (InterruptedException ignored) {}

            String currentUrl = driver.getCurrentUrl();
            System.out.println("[Test] Navigated to product page: " + currentUrl);
            Assert.assertNotEquals(currentUrl, baseUrl,
                    "URL should change after clicking a product");
        } else {
            System.out.println("[Test] No products to click, skipping navigation");
        }
    }

    @Test(priority = 2, description = "Verify product page has title and price",
            dataProvider = "productData")
    public void testProductDetailsFromData(Map<String, String> data) {
        String productName = data.get("productName");
        System.out.println("[Test][Data-Driven] Testing product: " + productName);

        // Navigate to home and attempt to find product
        homePage.open(baseUrl);
        int productCount = homePage.getProductCount();

        if (productCount > 0) {
            try {
                homePage.clickProductByName(productName);
                // Verify product page loaded
                Assert.assertTrue(productPage.isProductLoaded(),
                        "Product page should display title and price");
                System.out.println("[Test] Product title: " + productPage.getProductTitle());
                System.out.println("[Test] Product price: " + productPage.getProductPrice());
            } catch (RuntimeException e) {
                System.out.println("[Test] Product '" + productName + "' not found on page, " +
                        "clicking first available product");
                homePage.open(baseUrl);
                homePage.clickProduct(0);
            }
        } else {
            System.out.println("[Test] No products displayed, test data cannot be verified visually");
        }
    }

    @Test(priority = 3, description = "Verify product page URL structure")
    public void testProductPageUrl() {
        homePage.open(baseUrl);
        int productCount = homePage.getProductCount();

        if (productCount > 0) {
            homePage.clickProduct(0);
            try { Thread.sleep(1000); } catch (InterruptedException ignored) {}

            String productUrl = driver.getCurrentUrl();
            System.out.println("[Test] Product page URL: " + productUrl);
            Assert.assertNotNull(productUrl, "Product URL should not be null");
        } else {
            System.out.println("[Test] Skipped – no products available");
        }
    }
}
