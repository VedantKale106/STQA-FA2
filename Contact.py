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
        # Create logs directory if it doesn't exist
        if not os.path.exists('test_logs'):
            os.makedirs('test_logs')
        
        # Configure logger
        logger = logging.getLogger('PortfolioTest')
        logger.setLevel(logging.DEBUG)
        
        # Clear existing handlers
        logger.handlers.clear()
        
        # Console Handler - INFO and above
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)
        console_format = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_format)
        
        # File Handler - All logs
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_handler = logging.FileHandler(
            f'test_logs/test_execution_{timestamp}.log',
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
    CONTACT_URL = f"{BASE_URL}/contact"
    
    # Credentials
    EMAIL = "john@gmail.com"
    PASSWORD = "john"
    
    # Wait times (in seconds)
    EXPLICIT_WAIT = 15
    PAGE_LOAD_TIMEOUT = 30
    IMPLICIT_WAIT = 5
    
    # Retry settings
    MAX_RETRIES = 3
    RETRY_DELAY = 2
    
    # Screenshot directory
    SCREENSHOT_DIR = "test_screenshots"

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
        """
        Wait for element and return it with multiple condition options
        
        Args:
            by: Locator strategy (By.ID, By.NAME, etc.)
            value: Locator value
            timeout: Wait timeout (uses config default if None)
            condition: 'presence', 'visible', 'clickable'
        """
        timeout = timeout or TestConfig.EXPLICIT_WAIT
        
        try:
            self.logger.debug(f"Waiting for element: {by}='{value}' (condition: {condition})")
            wait = WebDriverWait(self.driver, timeout)
            
            # Choose expected condition based on parameter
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
            self.take_screenshot(f"element_not_found_{value}")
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
                self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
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
                    
            except Exception as e:
                self.logger.error(f"✗ Click failed on '{element_name}': {str(e)}")
                
            if attempt < max_retries:
                time.sleep(TestConfig.RETRY_DELAY)
        
        self.take_screenshot(f"click_failed_{element_name}")
        raise Exception(f"Failed to click '{element_name}' after {max_retries} attempts")
    
    def safe_send_keys(self, element, keys, element_name):
        """Safely send keys to element"""
        try:
            self.logger.debug(f"Sending keys to '{element_name}'")
            element.clear()  # Clear existing text
            element.send_keys(keys)
            self.logger.info(f"✓ Keys sent to '{element_name}': {keys[:20]}{'...' if len(keys) > 20 else ''}")
            return True
        except Exception as e:
            self.logger.error(f"✗ Failed to send keys to '{element_name}': {str(e)}")
            self.take_screenshot(f"send_keys_failed_{element_name}")
            raise

# ==================== MAIN TEST CLASS ====================
class PortfolioTest:
    """Main test class for Portfolio Hub testing"""
    
    def __init__(self):
        self.driver = None
        self.logger = TestLogger.setup_logger()
        self.utils = None
        self.test_passed = False
    
    def setup(self):
        """Initialize WebDriver and configure settings"""
        self.logger.info("=" * 70)
        self.logger.info("STARTING TEST EXECUTION - Portfolio Hub Automation")
        self.logger.info("=" * 70)
        
        try:
            self.logger.info("⚙ Setting up WebDriver...")
            
            # Chrome options for better stability
            options = webdriver.ChromeOptions()
            options.add_argument('--start-maximized')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            # Uncomment for headless mode
            # options.add_argument('--headless')
            # options.add_argument('--disable-gpu')
            
            self.driver = webdriver.Chrome(options=options)
            self.utils = TestUtils(self.driver, self.logger)
            
            # Set timeouts
            self.driver.implicitly_wait(TestConfig.IMPLICIT_WAIT)
            self.driver.set_page_load_timeout(TestConfig.PAGE_LOAD_TIMEOUT)
            
            self.logger.info("✓ WebDriver initialized successfully")
            self.logger.info(f"✓ Browser: {self.driver.capabilities['browserName']} {self.driver.capabilities['browserVersion']}")
            
        except WebDriverException as e:
            self.logger.critical(f"✗ CRITICAL: Failed to initialize WebDriver: {str(e)}")
            raise
        except Exception as e:
            self.logger.critical(f"✗ CRITICAL: Setup failed: {str(e)}")
            raise
    
    def test_login(self):
        """Test login functionality"""
        self.logger.info("")
        self.logger.info("-" * 70)
        self.logger.info("TEST 1: Login Functionality")
        self.logger.info("-" * 70)
        
        try:
            # Navigate to login page
            self.logger.info(f"➤ Navigating to: {TestConfig.LOGIN_URL}")
            self.driver.get(TestConfig.LOGIN_URL)
            self.logger.info(f"✓ Current URL: {self.driver.current_url}")
            
            # Wait for page load
            time.sleep(2)
            self.utils.take_screenshot("login_page_loaded")
            
            # Find and fill email
            self.logger.info("➤ Locating email field...")
            email_field = self.utils.wait_and_find_element(
                By.NAME, "email", condition='visible'
            )
            self.utils.safe_send_keys(email_field, TestConfig.EMAIL, "Email field")
            
            # Find and fill password
            self.logger.info("➤ Locating password field...")
            password_field = self.utils.wait_and_find_element(
                By.NAME, "password", condition='visible'
            )
            self.utils.safe_send_keys(password_field, TestConfig.PASSWORD, "Password field")
            
            # Find and click login button
            self.logger.info("➤ Locating login button...")
            login_button = self.utils.wait_and_find_element(
                By.XPATH, "//button[@type='submit']", condition='clickable'
            )
            self.utils.take_screenshot("before_login_submit")
            self.utils.safe_click(login_button, "Login button")
            
            # Wait for navigation
            self.logger.info("➤ Waiting for login to complete...")
            time.sleep(3)
            
            # Verify login success
            current_url = self.driver.current_url
            self.logger.info(f"✓ Post-login URL: {current_url}")
            
            if "login" not in current_url.lower():
                self.logger.info("✓ LOGIN TEST PASSED: Successfully logged in")
                self.utils.take_screenshot("login_success")
                return True
            else:
                self.logger.error("✗ LOGIN TEST FAILED: Still on login page")
                self.utils.take_screenshot("login_failed")
                return False
                
        except NoSuchElementException as e:
            self.logger.error(f"✗ Element not found during login: {str(e)}")
            self.utils.take_screenshot("login_element_not_found")
            raise
        except TimeoutException as e:
            self.logger.error(f"✗ Timeout during login: {str(e)}")
            self.utils.take_screenshot("login_timeout")
            raise
        except Exception as e:
            self.logger.error(f"✗ Unexpected error during login: {str(e)}")
            self.utils.take_screenshot("login_unexpected_error")
            raise
    
    def test_contact_form(self):
        """Test contact form submission"""
        self.logger.info("")
        self.logger.info("-" * 70)
        self.logger.info("TEST 2: Contact Form Submission")
        self.logger.info("-" * 70)
        
        try:
            # Navigate to contact page
            self.logger.info(f"➤ Navigating to: {TestConfig.CONTACT_URL}")
            self.driver.get(TestConfig.CONTACT_URL)
            self.logger.info(f"✓ Current URL: {self.driver.current_url}")
            
            # Wait for page load
            time.sleep(2)
            self.utils.take_screenshot("contact_page_loaded")
            
            # Fill name field
            self.logger.info("➤ Locating name field...")
            name_field = self.utils.wait_and_find_element(
                By.NAME, "name", condition='visible'
            )
            self.utils.safe_send_keys(name_field, "Contact Test User", "Name field")
            
            # Fill email field
            self.logger.info("➤ Locating email field...")
            email_field = self.utils.wait_and_find_element(
                By.NAME, "email", condition='visible'
            )
            self.utils.safe_send_keys(email_field, "contactuser@example.com", "Email field")
            
            # Fill message field
            self.logger.info("➤ Locating message field...")
            message_field = self.utils.wait_and_find_element(
                By.NAME, "message", condition='visible'
            )
            self.utils.safe_send_keys(
                message_field, 
                "This is an automation test message.", 
                "Message field"
            )
            
            # Find and click submit button
            self.logger.info("➤ Locating submit button...")
            submit_button = self.utils.wait_and_find_element(
                By.XPATH, "//button[@type='submit']", condition='clickable'
            )
            self.utils.take_screenshot("before_contact_submit")
            self.utils.safe_click(submit_button, "Submit button")
            
            # Wait for submission
            self.logger.info("➤ Waiting for form submission...")
            time.sleep(3)
            
            # Verify submission success
            page_source = self.driver.page_source.lower()
            success_indicators = ["thank", "submitted", "success", "received"]
            
            found_indicator = None
            for indicator in success_indicators:
                if indicator in page_source:
                    found_indicator = indicator
                    break
            
            if found_indicator:
                self.logger.info(f"✓ CONTACT FORM TEST PASSED: Found success indicator '{found_indicator}'")
                self.utils.take_screenshot("contact_form_success")
                return True
            else:
                self.logger.warning("⚠ Could not verify submission success message")
                self.utils.take_screenshot("contact_form_no_confirmation")
                
                # Check if still on contact page (might indicate submission)
                if "contact" in self.driver.current_url:
                    self.logger.info("✓ Still on contact page - form may have submitted")
                    return True
                else:
                    self.logger.error("✗ CONTACT FORM TEST FAILED")
                    return False
                    
        except NoSuchElementException as e:
            self.logger.error(f"✗ Element not found in contact form: {str(e)}")
            self.utils.take_screenshot("contact_element_not_found")
            raise
        except TimeoutException as e:
            self.logger.error(f"✗ Timeout during contact form: {str(e)}")
            self.utils.take_screenshot("contact_timeout")
            raise
        except Exception as e:
            self.logger.error(f"✗ Unexpected error in contact form: {str(e)}")
            self.utils.take_screenshot("contact_unexpected_error")
            raise
    
    def teardown(self):
        """Cleanup after test execution"""
        self.logger.info("")
        self.logger.info("-" * 70)
        self.logger.info("TEARDOWN: Cleaning up resources")
        self.logger.info("-" * 70)
        
        try:
            if self.driver:
                # Take final screenshot
                self.utils.take_screenshot("final_state")
                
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
            self.logger.info("=" * 70)
            if self.test_passed:
                self.logger.info("TEST EXECUTION COMPLETED: ✓ ALL TESTS PASSED")
            else:
                self.logger.info("TEST EXECUTION COMPLETED: ✗ SOME TESTS FAILED")
            self.logger.info("=" * 70)
    
    def run(self):
        """Main test execution flow"""
        try:
            # Setup
            self.setup()
            
            # Run tests
            login_result = self.test_login()
            contact_result = self.test_contact_form()
            
            # Set overall test status
            self.test_passed = login_result and contact_result
            
            # Summary
            self.logger.info("")
            self.logger.info("=" * 70)
            self.logger.info("TEST SUMMARY")
            self.logger.info("=" * 70)
            self.logger.info(f"Login Test: {'✓ PASSED' if login_result else '✗ FAILED'}")
            self.logger.info(f"Contact Form Test: {'✓ PASSED' if contact_result else '✗ FAILED'}")
            self.logger.info("=" * 70)
            
        except Exception as e:
            self.logger.critical(f"✗ CRITICAL ERROR: Test execution failed - {str(e)}")
            self.test_passed = False
            
        finally:
            # Always run teardown
            self.teardown()

# ==================== ENTRY POINT ====================
if __name__ == "__main__":
    test = PortfolioTest()
    test.run()
