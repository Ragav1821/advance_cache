# 🚀 EdgePulse Enterprise Hybrid Automation Framework

> **Enterprise-grade Selenium 4 Automation Framework** with TestNG, Maven, Docker Grid, and CI/CD — ready for production.

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   EdgePulse Framework                    │
├──────────────┬──────────────┬───────────────────────────┤
│  Test Layer  │  Page Layer  │      Utility Layer        │
│              │              │                           │
│ BaseTest     │ BasePage     │ DriverFactory (ThreadSafe)│
│ HomePageTest │ HomePage     │ ConfigReader              │
│ ProductTest  │ ProductPage  │ ExcelDataReader           │
│ CartPageTest │ CartPage     │ ScreenshotUtil            │
│              │              │ ExtentReportManager       │
│              │              │ TestListener              │
├──────────────┴──────────────┴───────────────────────────┤
│              TestNG Runner (Parallel)                    │
├─────────────────────────────────────────────────────────┤
│         Selenium Grid (Docker) / Local WebDriver         │
├─────────────────────────────────────────────────────────┤
│              GitHub Actions CI/CD Pipeline                │
└─────────────────────────────────────────────────────────┘
```

---

## 📂 Project Structure

```
edgepulse-automation/
├── src/
│   ├── main/java/com/edgepulse/
│   │   ├── pages/
│   │   │   ├── BasePage.java          # Abstract base page
│   │   │   ├── HomePage.java          # Home page POM
│   │   │   ├── ProductPage.java       # Product detail POM
│   │   │   └── CartPage.java          # Shopping cart POM
│   │   └── utils/
│   │       ├── DriverFactory.java     # Thread-safe WebDriver factory
│   │       ├── ConfigReader.java      # Properties reader
│   │       ├── ExcelDataReader.java   # Apache POI data reader
│   │       ├── ScreenshotUtil.java    # Screenshot on failure
│   │       ├── ExtentReportManager.java # HTML reporting
│   │       └── TestListener.java      # TestNG listener
│   └── test/
│       ├── java/com/edgepulse/tests/
│       │   ├── BaseTest.java          # Test lifecycle
│       │   ├── HomePageTest.java      # Home page tests
│       │   ├── ProductPageTest.java   # Product tests (data-driven)
│       │   └── CartPageTest.java      # Cart tests
│       └── resources/
│           ├── config.properties      # Framework configuration
│           └── testdata.xlsx          # Excel test data
├── pom.xml                            # Maven dependencies
├── testng.xml                         # TestNG parallel suite
├── docker-compose.yml                 # Selenium Grid setup
├── .github/workflows/ci.yml          # GitHub Actions pipeline
├── .gitignore
└── README.md
```

---

## ⚙️ Prerequisites

| Tool | Version | Required |
|------|---------|----------|
| Java JDK | 17+ | ✅ |
| Maven | 3.8+ | ✅ |
| Docker & Docker Compose | Latest | For Grid |
| Chrome / Firefox / Edge | Latest | For Local |
| Git | Any | ✅ |

---

## 🔧 Configuration

Edit `src/test/resources/config.properties`:

```properties
# Target application URL
base.url=http://localhost:8000

# Browser: chrome | firefox | edge
browser=chrome

# Mode: local | grid
execution.mode=local

# Selenium Grid URL (grid mode only)
grid.url=http://localhost:4444/wd/hub

# Timeouts (seconds)
implicit.wait=10
explicit.wait=15

# Browser options
headless=false

# Debug
screenshot.on.failure=true
```

---

## 🚀 Execution Guide

### 1️⃣ Local Execution

```bash
# Run all tests locally (default profile)
mvn clean test

# Run with specific browser
mvn clean test -Dbrowser=firefox

# Run headless
mvn clean test -Dheadless=true

# Run specific test class
mvn clean test -Dtest=HomePageTest

# Run with custom TestNG suite
mvn clean test -DsuiteXmlFile=testng.xml
```

### 2️⃣ Selenium Grid Execution

```bash
# Step 1: Start Selenium Grid
docker-compose up -d

# Step 2: Verify Grid is running (open in browser)
# http://localhost:4444/ui

# Step 3: Run tests on Grid
mvn clean test -Pgrid

# OR with explicit parameters
mvn clean test -Dexecution.mode=grid -Dgrid.url=http://localhost:4444/wd/hub

# Step 4: Stop Grid when done
docker-compose down
```

### 3️⃣ Parallel Execution

Configured in `testng.xml`:
- `parallel="methods"` — runs test methods in parallel
- `thread-count="3"` — 3 concurrent threads

Override from command line:
```bash
mvn clean test -Dparallel=classes -DthreadCount=5
```

---

## 🐳 Docker Selenium Grid

### Start Grid
```bash
docker-compose up -d
```

### Grid Dashboard
Open **http://localhost:4444/ui** to monitor:
- Active sessions
- Node health (Chrome, Firefox, Edge)
- Queue status

### Scale Nodes
```bash
# Add more Chrome nodes
docker-compose up -d --scale chrome-node=3

# Add more Firefox nodes
docker-compose up -d --scale firefox-node=2
```

### Stop Grid
```bash
docker-compose down
```

---

## 📊 Reports

### ExtentReports HTML
After test execution, open:
```
reports/EdgePulse-Report.html
```

Features:
- ✅ Dark theme dashboard
- 📸 Embedded failure screenshots
- 📈 Pass/Fail/Skip statistics
- ⏱ Execution timeline
- 💻 System info (OS, Browser, Java)

### TestNG Reports
```
target/surefire-reports/index.html
```

### Screenshots
Failure screenshots saved to:
```
screenshots/<TestName>_<timestamp>.png
```

---

## 🔄 CI/CD — GitHub Actions

The pipeline (`.github/workflows/ci.yml`) triggers on:
- Push to `main` or `develop`
- Pull requests to `main`
- Manual dispatch

**Pipeline steps:**
1. Checkout code
2. Setup JDK 17
3. Start Selenium Grid (service containers)
4. Wait for Grid readiness
5. Run Maven tests with Grid config
6. Upload reports & screenshots as artifacts

---

## 📋 Maven Profiles

| Profile | Command | Description |
|---------|---------|-------------|
| `local` | `mvn test -Plocal` | Local browser (default) |
| `grid` | `mvn test -Pgrid` | Selenium Grid |
| `headless` | `mvn test -Pheadless` | Headless local |

---

## 📝 Adding New Tests

### 1. Create a Page Object

```java
package com.edgepulse.pages;

public class LoginPage extends BasePage {
    private final By usernameField = By.id("username");
    private final By passwordField = By.id("password");
    private final By loginButton   = By.id("login-btn");

    public LoginPage(WebDriver driver) { super(driver); }

    public void login(String user, String pass) {
        type(usernameField, user);
        type(passwordField, pass);
        click(loginButton);
    }
}
```

### 2. Create a Test Class

```java
package com.edgepulse.tests;

public class LoginPageTest extends BaseTest {
    @Test
    public void testValidLogin() {
        LoginPage loginPage = new LoginPage(driver);
        loginPage.navigateTo(baseUrl + "/login");
        loginPage.login("admin", "password");
        Assert.assertEquals(driver.getTitle(), "Dashboard");
    }
}
```

### 3. Register in `testng.xml`

```xml
<test name="Login Tests">
    <classes>
        <class name="com.edgepulse.tests.LoginPageTest"/>
    </classes>
</test>
```

---

## 🔍 Troubleshooting

| Issue | Solution |
|-------|----------|
| `WebDriverException` | Ensure browser is installed & WebDriverManager has internet |
| Grid not reachable | Check `docker-compose up -d` and `http://localhost:4444/ui` |
| Excel file not found | Create `testdata.xlsx` in `src/test/resources/` |
| Parallel conflicts | Ensure Page Objects use `ThreadLocal` WebDriver via DriverFactory |
| CI timeout | Increase `timeout-minutes` in GitHub Actions YAML |

---

## 🛡 Tech Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Language | Java | 17 |
| Test Framework | TestNG | 7.9.0 |
| Browser Automation | Selenium | 4.18.1 |
| Driver Management | WebDriverManager | 5.7.0 |
| Data-Driven | Apache POI | 5.2.5 |
| Reporting | ExtentReports | 5.1.1 |
| Build Tool | Maven | 3.8+ |
| Containerization | Docker Compose | Latest |
| CI/CD | GitHub Actions | Free |

---

**EdgePulse Enterprise Hybrid Automation Framework Complete.** ✅
