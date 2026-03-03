package com.edgepulse.utils;

import org.apache.commons.io.FileUtils;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.WebDriver;

import java.io.File;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.Date;

/**
 * Screenshot utility for capturing browser state on test failure.
 * Saves screenshots to the /screenshots directory with timestamped filenames.
 */
public class ScreenshotUtil {

    private static final String SCREENSHOT_DIR = "screenshots";

    /**
     * Captures a screenshot and saves to the screenshots directory.
     *
     * @param driver   the WebDriver instance
     * @param testName the name of the failed test
     * @return the absolute path of the saved screenshot
     */
    public static String captureScreenshot(WebDriver driver, String testName) {
        if (driver == null) return null;

        // Create directory if not exists
        File dir = new File(SCREENSHOT_DIR);
        if (!dir.exists()) {
            dir.mkdirs();
        }

        // Generate timestamped filename
        String timestamp = new SimpleDateFormat("yyyyMMdd_HHmmss").format(new Date());
        String fileName = testName + "_" + timestamp + ".png";
        String filePath = SCREENSHOT_DIR + File.separator + fileName;

        try {
            File srcFile = ((TakesScreenshot) driver).getScreenshotAs(OutputType.FILE);
            File destFile = new File(filePath);
            FileUtils.copyFile(srcFile, destFile);
            System.out.println("[EdgePulse] Screenshot saved: " + destFile.getAbsolutePath());
            return destFile.getAbsolutePath();
        } catch (IOException e) {
            System.err.println("[EdgePulse] Failed to capture screenshot: " + e.getMessage());
            return null;
        }
    }

    /**
     * Captures screenshot as Base64 string for embedding in reports.
     *
     * @param driver the WebDriver instance
     * @return Base64-encoded screenshot string
     */
    public static String captureScreenshotAsBase64(WebDriver driver) {
        if (driver == null) return null;
        return ((TakesScreenshot) driver).getScreenshotAs(OutputType.BASE64);
    }
}
