package com.edgepulse.utils;

import org.apache.poi.ss.usermodel.*;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;

import java.io.FileInputStream;
import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Excel Data Reader utility using Apache POI.
 * Reads test data from .xlsx files for data-driven testing with TestNG @DataProvider.
 */
public class ExcelDataReader {

    /**
     * Reads all rows from a specified sheet in an Excel file.
     * Returns Object[][] suitable for TestNG @DataProvider.
     *
     * @param filePath  path to the .xlsx file
     * @param sheetName name of the sheet to read
     * @return Object[][] with each row as a Map of column-header → cell-value
     */
    public static Object[][] getTestData(String filePath, String sheetName) {
        List<Map<String, String>> data = new ArrayList<>();

        try (FileInputStream fis = new FileInputStream(filePath);
             Workbook workbook = new XSSFWorkbook(fis)) {

            Sheet sheet = workbook.getSheet(sheetName);
            if (sheet == null) {
                throw new RuntimeException("Sheet '" + sheetName + "' not found in " + filePath);
            }

            Row headerRow = sheet.getRow(0);
            int columnCount = headerRow.getLastCellNum();

            // Read headers
            String[] headers = new String[columnCount];
            for (int col = 0; col < columnCount; col++) {
                headers[col] = getCellValueAsString(headerRow.getCell(col));
            }

            // Read data rows
            for (int rowIdx = 1; rowIdx <= sheet.getLastRowNum(); rowIdx++) {
                Row row = sheet.getRow(rowIdx);
                if (row == null) continue;

                Map<String, String> rowData = new LinkedHashMap<>();
                for (int col = 0; col < columnCount; col++) {
                    Cell cell = row.getCell(col);
                    rowData.put(headers[col], getCellValueAsString(cell));
                }
                data.add(rowData);
            }

        } catch (IOException e) {
            throw new RuntimeException("Error reading Excel file: " + filePath, e);
        }

        // Convert to Object[][]
        Object[][] result = new Object[data.size()][1];
        for (int i = 0; i < data.size(); i++) {
            result[i][0] = data.get(i);
        }
        return result;
    }

    /**
     * Converts a cell to its String representation.
     */
    private static String getCellValueAsString(Cell cell) {
        if (cell == null) return "";

        switch (cell.getCellType()) {
            case STRING:
                return cell.getStringCellValue().trim();
            case NUMERIC:
                if (DateUtil.isCellDateFormatted(cell)) {
                    return cell.getDateCellValue().toString();
                }
                double numVal = cell.getNumericCellValue();
                if (numVal == Math.floor(numVal)) {
                    return String.valueOf((int) numVal);
                }
                return String.valueOf(numVal);
            case BOOLEAN:
                return String.valueOf(cell.getBooleanCellValue());
            case FORMULA:
                return cell.getCellFormula();
            case BLANK:
            default:
                return "";
        }
    }
}
