package com.edgepulse.utils;

import com.aventstack.extentreports.ExtentTest;
import com.aventstack.extentreports.MediaEntityBuilder;
import com.aventstack.extentreports.Status;
import org.openqa.selenium.WebDriver;
import org.testng.ITestContext;
import org.testng.ITestListener;
import org.testng.ITestResult;

/**
 * TestNG Listener for ExtentReport integration.
 * Automatically logs test results and captures screenshots on failure.
 */
public class TestListener implements ITestListener {

    @Override
    public void onStart(ITestContext context) {
        System.out.println("======================================");
        System.out.println(" EdgePulse Test Suite Started");
        System.out.println(" Suite: " + context.getSuite().getName());
        System.out.println("======================================");
    }

    @Override
    public void onTestStart(ITestResult result) {
        String testName = result.getMethod().getMethodName();
        String description = result.getMethod().getDescription();
        if (description == null || description.isEmpty()) {
            description = "Test: " + testName;
        }
        ExtentReportManager.createTest(testName, description);
        ExtentReportManager.getTest().log(Status.INFO, "▶ Test Started: " + testName);
    }

    @Override
    public void onTestSuccess(ITestResult result) {
        ExtentTest test = ExtentReportManager.getTest();
        if (test != null) {
            test.log(Status.PASS, "✅ Test Passed: " + result.getMethod().getMethodName());
        }
    }

    @Override
    public void onTestFailure(ITestResult result) {
        ExtentTest test = ExtentReportManager.getTest();
        if (test != null) {
            test.log(Status.FAIL, "❌ Test Failed: " + result.getMethod().getMethodName());
            test.log(Status.FAIL, "Cause: " + result.getThrowable().getMessage());

            // Capture screenshot on failure
            boolean screenshotEnabled = Boolean.parseBoolean(
                    ConfigReader.get("screenshot.on.failure", "true"));

            if (screenshotEnabled) {
                WebDriver driver = DriverFactory.getDriver();
                if (driver != null) {
                    // File-based screenshot
                    String screenshotPath = ScreenshotUtil.captureScreenshot(
                            driver, result.getMethod().getMethodName());

                    // Embed Base64 in report
                    String base64 = ScreenshotUtil.captureScreenshotAsBase64(driver);
                    if (base64 != null) {
                        test.fail("Screenshot",
                                MediaEntityBuilder.createScreenCaptureFromBase64String(base64).build());
                    }
                }
            }
        }
    }

    @Override
    public void onTestSkipped(ITestResult result) {
        ExtentTest test = ExtentReportManager.getTest();
        if (test != null) {
            test.log(Status.SKIP, "⏭ Test Skipped: " + result.getMethod().getMethodName());
            if (result.getThrowable() != null) {
                test.log(Status.SKIP, "Reason: " + result.getThrowable().getMessage());
            }
        }
    }

    @Override
    public void onFinish(ITestContext context) {
        ExtentReportManager.flushReports();
        System.out.println("======================================");
        System.out.println(" EdgePulse Test Suite Finished");
        System.out.println(" Passed:  " + context.getPassedTests().size());
        System.out.println(" Failed:  " + context.getFailedTests().size());
        System.out.println(" Skipped: " + context.getSkippedTests().size());
        System.out.println("======================================");
    }
}
