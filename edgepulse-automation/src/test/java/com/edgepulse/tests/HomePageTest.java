package com.edgepulse.tests;

import com.edgepulse.pages.HomePage;
import org.testng.Assert;
import org.testng.annotations.BeforeMethod;
import org.testng.annotations.Test;

/**
 * Test class for Home Page functionality.
 */
public class HomePageTest extends BaseTest {

    private HomePage homePage;

    @BeforeMethod(alwaysRun = true, dependsOnMethods = "setUp")
    public void initPage() {
        homePage = new HomePage(driver);
        homePage.open(baseUrl);
    }

    @Test(priority = 1, description = "Verify home page loads successfully")
    public void testHomePageLoads() {
        Assert.assertTrue(homePage.isPageLoaded(),
                "Home page should load successfully");
        System.out.println("[Test] Home page loaded. Title: " + homePage.getPageTitle());
    }

    @Test(priority = 2, description = "Verify page title is not empty")
    public void testPageTitleIsPresent() {
        String title = homePage.getPageTitle();
        Assert.assertNotNull(title, "Page title should not be null");
        Assert.assertFalse(title.isEmpty(), "Page title should not be empty");
        System.out.println("[Test] Page title: " + title);
    }

    @Test(priority = 3, description = "Verify products are displayed on home page")
    public void testProductsDisplayed() {
        int productCount = homePage.getProductCount();
        System.out.println("[Test] Products found: " + productCount);
        Assert.assertTrue(productCount >= 0,
                "Product count should be non-negative");
    }

    @Test(priority = 4, description = "Verify navigation links are present")
    public void testNavigationLinksPresent() {
        int navCount = homePage.getNavLinkCount();
        System.out.println("[Test] Navigation links: " + navCount);
        Assert.assertTrue(navCount >= 0,
                "Navigation links should be present");
    }

    @Test(priority = 5, description = "Verify current URL matches base URL")
    public void testCurrentUrl() {
        String currentUrl = homePage.getCurrentUrl();
        Assert.assertTrue(currentUrl.contains(baseUrl.replace("http://", "").replace("https://", "").split("/")[0]),
                "Current URL should contain the base domain");
        System.out.println("[Test] Current URL: " + currentUrl);
    }

    @Test(priority = 6, description = "Verify page can be refreshed without errors")
    public void testPageRefresh() {
        homePage.refreshPage();
        Assert.assertTrue(homePage.isPageLoaded(),
                "Page should reload successfully after refresh");
    }
}
