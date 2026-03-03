package com.edgepulse.tests;

import com.edgepulse.utils.ConfigReader;
import com.edgepulse.utils.DriverFactory;
import com.edgepulse.utils.ExtentReportManager;
import com.edgepulse.utils.ScreenshotUtil;
import org.openqa.selenium.WebDriver;
import org.testng.ITestResult;
import org.testng.annotations.AfterMethod;
import org.testng.annotations.AfterSuite;
import org.testng.annotations.BeforeMethod;
import org.testng.annotations.BeforeSuite;

/**
 * Base Test class for all EdgePulse tests.
 * Handles WebDriver lifecycle, configuration, and reporting setup.
 */
public class BaseTest {

    protected WebDriver driver;
    protected String baseUrl;

    @BeforeSuite(alwaysRun = true)
    public void suiteSetup() {
        // Initialize ExtentReports
        ExtentReportManager.getInstance();
        System.out.println("[EdgePulse] Suite initialized | Mode: " +
                ConfigReader.get("execution.mode") + " | Browser: " +
                ConfigReader.get("browser"));
    }

    @BeforeMethod(alwaysRun = true)
    public void setUp() {
        driver = DriverFactory.initDriver();
        baseUrl = ConfigReader.get("base.url");
        System.out.println("[EdgePulse] Driver initialized for thread: " +
                Thread.currentThread().getId());
    }

    @AfterMethod(alwaysRun = true)
    public void tearDown(ITestResult result) {
        // Capture screenshot on failure (backup – TestListener also captures)
        if (result.getStatus() == ITestResult.FAILURE) {
            boolean screenshotEnabled = Boolean.parseBoolean(
                    ConfigReader.get("screenshot.on.failure", "true"));
            if (screenshotEnabled && driver != null) {
                ScreenshotUtil.captureScreenshot(driver, result.getMethod().getMethodName());
            }
        }

        // Quit driver
        DriverFactory.quitDriver();
        ExtentReportManager.removeTest();
        System.out.println("[EdgePulse] Driver quit for thread: " +
                Thread.currentThread().getId());
    }

    @AfterSuite(alwaysRun = true)
    public void suiteTearDown() {
        ExtentReportManager.flushReports();
        System.out.println("[EdgePulse] Suite completed. Report: reports/EdgePulse-Report.html");
    }
}
