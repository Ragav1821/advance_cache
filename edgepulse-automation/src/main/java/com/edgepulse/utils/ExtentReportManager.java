package com.edgepulse.utils;

import com.aventstack.extentreports.ExtentReports;
import com.aventstack.extentreports.ExtentTest;
import com.aventstack.extentreports.reporter.ExtentSparkReporter;
import com.aventstack.extentreports.reporter.configuration.Theme;

/**
 * Thread-safe ExtentReports manager.
 * Generates HTML reports with system info, test logs, and embedded screenshots.
 */
public class ExtentReportManager {

    private static ExtentReports extent;
    private static final ThreadLocal<ExtentTest> testThread = new ThreadLocal<>();

    /**
     * Initializes the ExtentReports instance (singleton).
     */
    public static synchronized ExtentReports getInstance() {
        if (extent == null) {
            String reportPath = "reports/EdgePulse-Report.html";

            ExtentSparkReporter sparkReporter = new ExtentSparkReporter(reportPath);
            sparkReporter.config().setDocumentTitle("EdgePulse Automation Report");
            sparkReporter.config().setReportName("EdgePulse Test Execution Report");
            sparkReporter.config().setTheme(Theme.DARK);
            sparkReporter.config().setTimelineEnabled(true);
            sparkReporter.config().setEncoding("UTF-8");

            extent = new ExtentReports();
            extent.attachReporter(sparkReporter);

            // System Info
            extent.setSystemInfo("Framework", "EdgePulse Enterprise Hybrid");
            extent.setSystemInfo("Environment", ConfigReader.get("execution.mode", "local"));
            extent.setSystemInfo("Browser", ConfigReader.get("browser", "chrome"));
            extent.setSystemInfo("Base URL", ConfigReader.get("base.url", "N/A"));
            extent.setSystemInfo("OS", System.getProperty("os.name"));
            extent.setSystemInfo("Java Version", System.getProperty("java.version"));
        }
        return extent;
    }

    /**
     * Creates a new test entry in the report.
     */
    public static ExtentTest createTest(String testName, String description) {
        ExtentTest test = getInstance().createTest(testName, description);
        testThread.set(test);
        return test;
    }

    /**
     * Returns the ExtentTest for the current thread.
     */
    public static ExtentTest getTest() {
        return testThread.get();
    }

    /**
     * Flushes the report (call at suite end).
     */
    public static synchronized void flushReports() {
        if (extent != null) {
            extent.flush();
        }
    }

    /**
     * Removes the thread-local ExtentTest reference.
     */
    public static void removeTest() {
        testThread.remove();
    }
}
