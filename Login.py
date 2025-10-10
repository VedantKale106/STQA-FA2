import logging
import time
import os
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
    WebDriverException,
    ElementNotInteractableException
)

# ==================== LOGGING CONFIGURATION ====================
class TestLogger:
    """Configure and manage logging for test execution"""
    
    @staticmethod
    def setup_logger():
        """Setup logger with detailed formatting"""
        if not os.path.exists('test_logs'):
            os.makedirs('test_logs')
        
        logger = logging.getLogger('LoginTest')
        logger.setLevel(logging.DEBUG)
        logger.handlers.clear()
        
        # Console Handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)
        console_format = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_format)
        
        # File Handler
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_handler = logging.FileHandler(
            f'test_logs/login_test_{timestamp}.log',
            mode='w',
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(funcName)s:%(lineno)d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)
        
        return logger

# ==================== TEST CONFIGURATION ====================
class TestConfig:
    """Configuration settings for the test"""
    BASE_URL = "https://portfolioohub.vercel.app"
    LOGIN_URL = f"{BASE_URL}/login"
    
    # Test credentials
    EMAIL = "test@example.com"
    PASSWORD = "samplepassword"
    
    # Wait times
    EXPLICIT_WAIT = 15
    PAGE_LOAD_TIMEOUT = 30
    IMPLICIT_WAIT = 5
    
    # Retry settings
    MAX_RETRIES = 3
    RETRY_DELAY = 2
    
    # Screenshot directory
    SCREENSHOT_DIR = "test_screenshots"
    
    # Expected outcomes
    SUCCESS_URL_KEYWORD = "home"
    FAILURE_PAGE_KEYWORD = "Invalid"

# ==================== UTILITY FUNCTIONS ====================
class TestUtils:
    """Utility functions for test execution"""
    
    def __init__(self, driver, logger):
        self.driver = driver
        self.logger = logger
    
    def take_screenshot(self, name):
        """Take screenshot and save with timestamp"""
        try:
            if not os.path.exists(TestConfig.SCREENSHOT_DIR):
                os.makedirs(TestConfig.SCREENSHOT_DIR)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{TestConfig.SCREENSHOT_DIR}/{name}_{timestamp}.png"
            self.driver.save_screenshot(filename)
            self.logger.info(f"✓ Screenshot saved: {filename}")
            return filename
        except Exception as e:
            self.logger.error(f"✗ Failed to take screenshot: {str(e)}")
            return None
    
    def wait_and_find_element(self, by, value, timeout=None, condition='presence'):
        """Wait for element and return it with multiple condition options"""
        timeout = timeout or TestConfig.EXPLICIT_WAIT
        
        try:
            self.logger.debug(f"Waiting for element: {by}='{value}' (condition: {condition})")
            wait = WebDriverWait(self.driver, timeout)
            
            if condition == 'presence':
                element = wait.until(EC.presence_of_element_located((by, value)))
            elif condition == 'visible':
                element = wait.until(EC.visibility_of_element_located((by, value)))
            elif condition == 'clickable':
                element = wait.until(EC.element_to_be_clickable((by, value)))
            else:
                raise ValueError(f"Invalid condition: {condition}")
            
            self.logger.debug(f"✓ Element found: {by}='{value}'")
            return element
            
        except TimeoutException:
            self.logger.error(f"✗ Timeout: Element not found - {by}='{value}'")
            self.take_screenshot(f"element_not_found_{value.replace('/', '_')}")
            raise
        except Exception as e:
            self.logger.error(f"✗ Error finding element {by}='{value}': {str(e)}")
            raise
    
    def safe_click(self, element, element_name, max_retries=3):
        """Safely click element with retry mechanism"""
        for attempt in range(1, max_retries + 1):
            try:
                self.logger.debug(f"Attempting to click '{element_name}' (attempt {attempt}/{max_retries})")
                
                # Scroll element into view
                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", element)
                time.sleep(0.5)
                
                # Try regular click
                element.click()
                self.logger.info(f"✓ Successfully clicked: {element_name}")
                return True
                
            except ElementClickInterceptedException:
                self.logger.warning(f"⚠ Click intercepted on '{element_name}', trying JavaScript click")
                try:
                    self.driver.execute_script("arguments[0].click();", element)
                    self.logger.info(f"✓ JavaScript click successful: {element_name}")
                    return True
                except Exception as js_error:
                    self.logger.error(f"✗ JavaScript click failed: {str(js_error)}")
                    
            except StaleElementReferenceException:
                self.logger.warning(f"⚠ Stale element '{element_name}', retrying...")
                time.sleep(TestConfig.RETRY_DELAY)
                if attempt < max_retries:
                    continue
                    
            except ElementNotInteractableException:
                self.logger.warning(f"⚠ Element not interactable '{element_name}', waiting...")
                time.sleep(TestConfig.RETRY_DELAY)
                if attempt < max_retries:
                    continue
                    
            except Exception as e:
                self.logger.error(f"✗ Click failed on '{element_name}': {str(e)}")
                
            if attempt < max_retries:
                time.sleep(TestConfig.RETRY_DELAY)
        
        self.take_screenshot(f"click_failed_{element_name.replace(' ', '_')}")
        raise Exception(f"Failed to click '{element_name}' after {max_retries} attempts")
    
    def safe_send_keys(self, element, keys, element_name, clear_first=True, mask_value=False):
        """Safely send keys to element with error handling"""
        try:
            self.logger.debug(f"Sending keys to '{element_name}'")
            
            if clear_first:
                try:
                    element.clear()
                    self.logger.debug(f"✓ Cleared existing text in '{element_name}'")
                except:
                    self.logger.debug(f"⚠ Could not clear '{element_name}', proceeding...")
            
            element.send_keys(keys)
            
            # Log with masking for sensitive data
            display_value = "********" if mask_value else keys[:30] + ('...' if len(keys) > 30 else '')
            self.logger.info(f"✓ Keys sent to '{element_name}': {display_value}")
            
            return True
        except Exception as e:
            self.logger.error(f"✗ Failed to send keys to '{element_name}': {str(e)}")
            self.take_screenshot(f"send_keys_failed_{element_name.replace(' ', '_')}")
            raise

# ==================== MAIN TEST CLASS ====================
class LoginTest:
    """Main test class for Login functionality testing"""
    
    def __init__(self):
        self.driver = None
        self.logger = TestLogger.setup_logger()
        self.utils = None
        self.test_passed = False
        self.login_status = None  # 'success', 'invalid_credentials', or 'error'
    
    def setup(self):
        """Initialize WebDriver and configure settings"""
        self.logger.info("=" * 80)
        self.logger.info("STARTING TEST EXECUTION - Login Authentication Test")
        self.logger.info("=" * 80)
        
        try:
            self.logger.info("⚙ Setting up WebDriver...")
            
            # Chrome options
            options = webdriver.ChromeOptions()
            options.add_argument('--start-maximized')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            # Suppress DevTools logs
            options.add_experimental_option('excludeSwitches', ['enable-logging'])
            
            # Uncomment for headless mode
            # options.add_argument('--headless')
            # options.add_argument('--disable-gpu')
            # options.add_argument('--no-sandbox')
            
            self.driver = webdriver.Chrome(options=options)
            self.utils = TestUtils(self.driver, self.logger)
            
            # Set timeouts
            self.driver.implicitly_wait(TestConfig.IMPLICIT_WAIT)
            self.driver.set_page_load_timeout(TestConfig.PAGE_LOAD_TIMEOUT)
            
            self.logger.info("✓ WebDriver initialized successfully")
            self.logger.info(f"✓ Browser: {self.driver.capabilities['browserName']} {self.driver.capabilities.get('browserVersion', 'Unknown')}")
            self.logger.info(f"✓ Window size: {self.driver.get_window_size()['width']}x{self.driver.get_window_size()['height']}")
            
        except WebDriverException as e:
            self.logger.critical(f"✗ CRITICAL: Failed to initialize WebDriver: {str(e)}")
            raise
        except Exception as e:
            self.logger.critical(f"✗ CRITICAL: Setup failed: {str(e)}")
            raise
    
    def test_login_flow(self):
        """Test complete login flow with assertion validation"""
        self.logger.info("")
        self.logger.info("-" * 80)
        self.logger.info("TEST: Login Authentication Flow")
        self.logger.info("-" * 80)
        
        try:
            # Step 1: Navigate to login page
            self.logger.info("➤ STEP 1: Navigate to Login Page")
            self.logger.info(f"  ├─ Target URL: {TestConfig.LOGIN_URL}")
            self.driver.get(TestConfig.LOGIN_URL)
            self.logger.info(f"  ├─ Current URL: {self.driver.current_url}")
            self.logger.info(f"  └─ Page title: {self.driver.title}")
            
            # Wait for page load
            time.sleep(1)
            self.utils.take_screenshot("01_login_page_loaded")
            
            # Verify we're on login page
            if "login" in self.driver.current_url.lower():
                self.logger.info("✓ Successfully navigated to login page")
            else:
                self.logger.warning(f"⚠ URL doesn't contain 'login': {self.driver.current_url}")
            
            # Step 2: Fill login credentials
            self.logger.info("")
            self.logger.info("➤ STEP 2: Enter Login Credentials")
            self.logger.info(f"  ├─ Email: {TestConfig.EMAIL}")
            self.logger.info(f"  └─ Password: {'*' * len(TestConfig.PASSWORD)}")
            
            # Find and fill email
            email_field = self.utils.wait_and_find_element(
                By.NAME, "email", condition='visible'
            )
            self.utils.safe_send_keys(email_field, TestConfig.EMAIL, "Email field")
            
            # Find and fill password
            password_field = self.utils.wait_and_find_element(
                By.NAME, "password", condition='visible'
            )
            self.utils.safe_send_keys(password_field, TestConfig.PASSWORD, "Password field", mask_value=True)
            
            self.utils.take_screenshot("02_credentials_entered")
            
            # Step 3: Submit login form
            self.logger.info("")
            self.logger.info("➤ STEP 3: Submit Login Form")
            
            # Store URL before submission
            url_before_submit = self.driver.current_url
            self.logger.debug(f"  ├─ URL before submit: {url_before_submit}")
            
            login_button = self.utils.wait_and_find_element(
                By.XPATH, "//button[@type='submit']", condition='clickable'
            )
            self.utils.safe_click(login_button, "Login submit button")
            
            # Step 4: Wait for response
            self.logger.info("")
            self.logger.info("➤ STEP 4: Wait for Authentication Response")
            self.logger.info("  ├─ Waiting 3 seconds for server response...")
            time.sleep(3)
            
            url_after_submit = self.driver.current_url
            self.logger.info(f"  ├─ URL after submit: {url_after_submit}")
            self.logger.info(f"  └─ Page title: {self.driver.title}")
            
            self.utils.take_screenshot("03_post_login_state")
            
            # Step 5: Validate assertion
            self.logger.info("")
            self.logger.info("➤ STEP 5: Validate Login Outcome (Assertion Check)")
            self.logger.info("  ├─ Assertion: 'home' in URL (success) OR 'Invalid' in page (failure)")
            
            # Check for successful login (home in URL)
            is_home_in_url = TestConfig.SUCCESS_URL_KEYWORD in url_after_submit.lower()
            self.logger.info(f"  ├─ Check 1: '{TestConfig.SUCCESS_URL_KEYWORD}' in URL? {is_home_in_url}")
            
            # Check for invalid credentials message
            page_source = self.driver.page_source
            is_invalid_in_page = TestConfig.FAILURE_PAGE_KEYWORD in page_source
            self.logger.info(f"  ├─ Check 2: '{TestConfig.FAILURE_PAGE_KEYWORD}' in page source? {is_invalid_in_page}")
            
            # Determine outcome
            self.logger.info("")
            self.logger.info("➤ STEP 6: Determine Test Outcome")
            
            if is_home_in_url:
                self.login_status = 'success'
                self.logger.info("  ├─ Outcome: LOGIN SUCCESSFUL")
                self.logger.info(f"  ├─ Evidence: URL contains '{TestConfig.SUCCESS_URL_KEYWORD}'")
                self.logger.info(f"  ├─ Current URL: {url_after_submit}")
                self.logger.info("  └─ Assertion: ✓ PASSED")
                self.utils.take_screenshot("04_login_success")
                return True
                
            elif is_invalid_in_page:
                self.login_status = 'invalid_credentials'
                self.logger.info("  ├─ Outcome: INVALID CREDENTIALS")
                self.logger.info(f"  ├─ Evidence: Page contains '{TestConfig.FAILURE_PAGE_KEYWORD}'")
                self.logger.info("  ├─ Current URL: {url_after_submit}")
                self.logger.info("  └─ Assertion: ✓ PASSED (Expected failure detected)")
                self.utils.take_screenshot("04_invalid_credentials")
                return True
                
            else:
                self.login_status = 'error'
                self.logger.error("  ├─ Outcome: UNEXPECTED STATE")
                self.logger.error("  ├─ Neither success nor failure condition met")
                self.logger.error(f"  ├─ Expected: '{TestConfig.SUCCESS_URL_KEYWORD}' in URL OR '{TestConfig.FAILURE_PAGE_KEYWORD}' in page")
                self.logger.error(f"  ├─ Actual URL: {url_after_submit}")
                self.logger.error("  └─ Assertion: ✗ FAILED")
                
                # Additional debugging
                self.logger.error("")
                self.logger.error("  Debug Information:")
                
                # Check if URL changed at all
                if url_before_submit == url_after_submit:
                    self.logger.error("  ├─ ⚠ URL did not change after submission")
                else:
                    self.logger.error(f"  ├─ ℹ URL changed: {url_before_submit} → {url_after_submit}")
                
                # Check for common error indicators
                error_keywords = ['error', 'fail', 'wrong', 'incorrect', 'required']
                found_errors = []
                for keyword in error_keywords:
                    if keyword in page_source.lower():
                        found_errors.append(keyword)
                
                if found_errors:
                    self.logger.error(f"  ├─ ⚠ Found error keywords in page: {found_errors}")
                else:
                    self.logger.error("  ├─ ℹ No common error keywords found")
                
                # Check page source length
                self.logger.error(f"  └─ ℹ Page source length: {len(page_source)} characters")
                
                self.utils.take_screenshot("04_unexpected_state")
                return False
                
        except NoSuchElementException as e:
            self.logger.error(f"✗ Element not found during login: {str(e)}")
            self.logger.error("  └─ This usually means the page structure is different than expected")
            self.utils.take_screenshot("error_element_not_found")
            raise
        except TimeoutException as e:
            self.logger.error(f"✗ Timeout during login: {str(e)}")
            self.logger.error("  └─ Element took too long to appear or page didn't load")
            self.utils.take_screenshot("error_timeout")
            raise
        except Exception as e:
            self.logger.error(f"✗ Unexpected error during login: {str(e)}")
            self.logger.error(f"  └─ Error type: {type(e).__name__}")
            self.utils.take_screenshot("error_unexpected")
            raise
    
    def teardown(self):
        """Cleanup after test execution"""
        self.logger.info("")
        self.logger.info("-" * 80)
        self.logger.info("TEARDOWN: Cleaning up resources")
        self.logger.info("-" * 80)
        
        try:
            if self.driver:
                # Get final state information
                try:
                    final_url = self.driver.current_url
                    final_title = self.driver.title
                    self.logger.info(f"✓ Final URL: {final_url}")
                    self.logger.info(f"✓ Final page title: {final_title}")
                except:
                    self.logger.warning("⚠ Could not retrieve final browser state")
                
                # Take final screenshot
                self.utils.take_screenshot("05_final_state")
                
                # Close browser
                self.logger.info("⚙ Closing browser...")
                self.driver.quit()
                self.logger.info("✓ Browser closed successfully")
            else:
                self.logger.warning("⚠ No driver instance to clean up")
                
        except Exception as e:
            self.logger.error(f"✗ Error during teardown: {str(e)}")
        finally:
            self.logger.info("")
            self.logger.info("=" * 80)
            self.logger.info("TEST EXECUTION SUMMARY")
            self.logger.info("=" * 80)
            
            if self.login_status == 'success':
                self.logger.info("Result: ✓✓✓ LOGIN SUCCESSFUL ✓✓✓")
                self.logger.info("Status: User authenticated and redirected to home page")
            elif self.login_status == 'invalid_credentials':
                self.logger.info("Result: ✓✓✓ INVALID CREDENTIALS DETECTED ✓✓✓")
                self.logger.info("Status: System correctly rejected invalid credentials")
            elif self.login_status == 'error':
                self.logger.info("Result: ✗✗✗ UNEXPECTED STATE ✗✗✗")
                self.logger.info("Status: Neither success nor failure condition was met")
            else:
                self.logger.info("Result: ✗✗✗ TEST FAILED ✗✗✗")
                self.logger.info("Status: Test did not complete successfully")
            
            self.logger.info("=" * 80)
            
            # Log file location
            log_files = [h.baseFilename for h in self.logger.handlers if hasattr(h, 'baseFilename')]
            if log_files:
                self.logger.info(f"📄 Detailed logs saved to: {log_files[0]}")
                self.logger.info(f"📷 Screenshots saved to: {TestConfig.SCREENSHOT_DIR}/")
    
    def run(self):
        """Main test execution flow"""
        try:
            # Setup
            self.setup()
            
            # Run test
            test_result = self.test_login_flow()
            
            # Set overall test status
            self.test_passed = test_result
            
        except Exception as e:
            self.logger.critical(f"✗ CRITICAL ERROR: Test execution failed - {str(e)}")
            import traceback
            self.logger.critical(f"Stack trace:\n{traceback.format_exc()}")
            self.test_passed = False
            
        finally:
            # Always run teardown
            self.teardown()

# ==================== ENTRY POINT ====================
if __name__ == "__main__":
    print("\n" + "="*80)
    print(" Login Authentication Test")
    print(" Testing both success and failure scenarios")
    print("="*80 + "\n")
    
    test = LoginTest()
    test.run()
    
    # Exit with appropriate code
    import sys
    sys.exit(0 if test.test_passed else 1)
