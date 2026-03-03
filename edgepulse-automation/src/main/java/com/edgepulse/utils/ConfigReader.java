package com.edgepulse.utils;

import java.io.FileInputStream;
import java.io.IOException;
import java.util.Properties;

/**
 * Configuration reader for config.properties.
 * Provides centralized access to all framework configuration values.
 */
public class ConfigReader {

    private static final Properties properties = new Properties();

    static {
        try (FileInputStream fis = new FileInputStream("src/test/resources/config.properties")) {
            properties.load(fis);
        } catch (IOException e) {
            throw new RuntimeException("Failed to load config.properties", e);
        }
    }

    /**
     * Retrieves a property value by key.
     *
     * @param key the property key
     * @return the property value, or null if not found
     */
    public static String get(String key) {
        // Allow system property override (for CI/CD)
        String systemProp = System.getProperty(key);
        if (systemProp != null && !systemProp.isEmpty()) {
            return systemProp;
        }
        return properties.getProperty(key);
    }

    /**
     * Retrieves a property value with a default fallback.
     *
     * @param key          the property key
     * @param defaultValue the default value if key is not found
     * @return the property value or default
     */
    public static String get(String key, String defaultValue) {
        String value = get(key);
        return (value != null) ? value : defaultValue;
    }
}
