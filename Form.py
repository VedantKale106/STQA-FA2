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
        
        logger = logging.getLogger('ProfileSetupTest')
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
            f'test_logs/profile_setup_test_{timestamp}.log',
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
    STEP1_URL = f"{BASE_URL}/step1"
    STEP2_URL = f"{BASE_URL}/step2"
    
    # Test credentials
    EMAIL = "test@example.com"
    PASSWORD = "samplepassword"
    
    # Test data for profile setup
    PROFILE_NAME = "Test User"
    PROFILE_ABOUT = "About Test User"
    PROFILE_SKILLS = "Python, Selenium, Flask"
    
    # Wait times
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
        """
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
    
    def safe_send_keys(self, element, keys, element_name, clear_first=True):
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
            
            # Verify text was entered
            entered_value = element.get_attribute('value')
            if entered_value == keys:
                self.logger.info(f"✓ Keys sent to '{element_name}': {keys[:30]}{'...' if len(keys) > 30 else ''}")
            else:
                self.logger.warning(f"⚠ Entered text may not match expected: '{entered_value}' vs '{keys}'")
            
            return True
        except Exception as e:
            self.logger.error(f"✗ Failed to send keys to '{element_name}': {str(e)}")
            self.take_screenshot(f"send_keys_failed_{element_name.replace(' ', '_')}")
            raise
    
    def wait_for_url_change(self, expected_url_part, timeout=10):
        """Wait for URL to change to expected URL"""
        try:
            self.logger.debug(f"Waiting for URL to contain: '{expected_url_part}'")
            wait = WebDriverWait(self.driver, timeout)
            wait.until(EC.url_contains(expected_url_part))
            self.logger.info(f"✓ URL changed to: {self.driver.current_url}")
            return True
        except TimeoutException:
            self.logger.error(f"✗ Timeout: URL did not change to contain '{expected_url_part}'")
            self.logger.error(f"Current URL: {self.driver.current_url}")
            self.take_screenshot("url_change_timeout")
            return False

# ==================== MAIN TEST CLASS ====================
class ProfileSetupTest:
    """Main test class for Profile Setup testing"""
    
    def __init__(self):
        self.driver = None
        self.logger = TestLogger.setup_logger()
        self.utils = None
        self.test_passed = False
    
    def setup(self):
        """Initialize WebDriver and configure settings"""
        self.logger.info("=" * 80)
        self.logger.info("STARTING TEST EXECUTION - Profile Setup Flow (Step 1)")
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
            
        except WebDriverException as e:
            self.logger.critical(f"✗ CRITICAL: Failed to initialize WebDriver: {str(e)}")
            raise
        except Exception as e:
            self.logger.critical(f"✗ CRITICAL: Setup failed: {str(e)}")
            raise
    
    def test_login(self):
        """Test login functionality - prerequisite for profile setup"""
        self.logger.info("")
        self.logger.info("-" * 80)
        self.logger.info("PREREQUISITE TEST: Login Authentication")
        self.logger.info("-" * 80)
        
        try:
            # Navigate to login page
            self.logger.info(f"➤ Navigating to: {TestConfig.LOGIN_URL}")
            self.driver.get(TestConfig.LOGIN_URL)
            self.logger.info(f"✓ Page loaded - URL: {self.driver.current_url}")
            self.logger.info(f"✓ Page title: {self.driver.title}")
            
            # Wait for page elements to load
            time.sleep(1)
            self.utils.take_screenshot("01_login_page_loaded")
            
            # Find and fill email
            self.logger.info("➤ Filling login credentials...")
            email_field = self.utils.wait_and_find_element(
                By.NAME, "email", condition='visible'
            )
            self.utils.safe_send_keys(email_field, TestConfig.EMAIL, "Email field")
            
            # Find and fill password
            password_field = self.utils.wait_and_find_element(
                By.NAME, "password", condition='visible'
            )
            self.utils.safe_send_keys(password_field, TestConfig.PASSWORD, "Password field")
            
            # Take screenshot before submission
            self.utils.take_screenshot("02_login_form_filled")
            
            # Find and click login button
            self.logger.info("➤ Submitting login form...")
            login_button = self.utils.wait_and_find_element(
                By.XPATH, "//button[@type='submit']", condition='clickable'
            )
            self.utils.safe_click(login_button, "Login submit button")
            
            # Wait for login to complete
            self.logger.info("➤ Waiting for authentication...")
            time.sleep(3)
            
            # Verify login success
            current_url = self.driver.current_url
            self.logger.info(f"✓ Post-login URL: {current_url}")
            
            self.utils.take_screenshot("03_post_login_state")
            
            if "login" not in current_url.lower():
                self.logger.info("✓ LOGIN SUCCESSFUL: Redirected from login page")
                return True
            else:
                self.logger.error("✗ LOGIN FAILED: Still on login page")
                
                # Check for error messages
                try:
                    page_text = self.driver.page_source.lower()
                    error_keywords = ['error', 'invalid', 'incorrect', 'failed']
                    found_errors = [kw for kw in error_keywords if kw in page_text]
                    if found_errors:
                        self.logger.error(f"⚠ Possible error indicators found: {found_errors}")
                except:
                    pass
                
                self.utils.take_screenshot("03_login_failed")
                return False
                
        except NoSuchElementException as e:
            self.logger.error(f"✗ Element not found during login: {str(e)}")
            self.utils.take_screenshot("login_element_missing")
            raise
        except TimeoutException as e:
            self.logger.error(f"✗ Timeout during login: {str(e)}")
            self.utils.take_screenshot("login_timeout")
            raise
        except Exception as e:
            self.logger.error(f"✗ Unexpected error during login: {str(e)}")
            self.utils.take_screenshot("login_unexpected_error")
            raise
    
    def test_profile_setup_step1(self):
        """Test Step 1 profile setup form"""
        self.logger.info("")
        self.logger.info("-" * 80)
        self.logger.info("MAIN TEST: Profile Setup - Step 1")
        self.logger.info("-" * 80)
        
        try:
            # Navigate to Step 1
            self.logger.info(f"➤ Navigating to: {TestConfig.STEP1_URL}")
            self.driver.get(TestConfig.STEP1_URL)
            self.logger.info(f"✓ Page loaded - URL: {self.driver.current_url}")
            self.logger.info(f"✓ Page title: {self.driver.title}")
            
            # Wait for page to load
            time.sleep(2)
            self.utils.take_screenshot("04_step1_page_loaded")
            
            # Check if we're actually on step1 page
            if "step1" not in self.driver.current_url.lower():
                self.logger.warning(f"⚠ Current URL does not contain 'step1': {self.driver.current_url}")
            
            # Fill name field
            self.logger.info("➤ Filling profile information...")
            self.logger.info(f"  ├─ Name: {TestConfig.PROFILE_NAME}")
            name_field = self.utils.wait_and_find_element(
                By.NAME, "name", condition='visible'
            )
            self.utils.safe_send_keys(name_field, TestConfig.PROFILE_NAME, "Name field")
            
            # Fill about field
            self.logger.info(f"  ├─ About: {TestConfig.PROFILE_ABOUT}")
            about_field = self.utils.wait_and_find_element(
                By.NAME, "about", condition='visible'
            )
            self.utils.safe_send_keys(about_field, TestConfig.PROFILE_ABOUT, "About field")
            
            # Fill skills field
            self.logger.info(f"  └─ Skills: {TestConfig.PROFILE_SKILLS}")
            skills_field = self.utils.wait_and_find_element(
                By.NAME, "skills", condition='visible'
            )
            self.utils.safe_send_keys(skills_field, TestConfig.PROFILE_SKILLS, "Skills field")
            
            # Take screenshot with filled form
            self.utils.take_screenshot("05_step1_form_filled")
            
            # Find and click submit button
            self.logger.info("➤ Submitting Step 1 form...")
            submit_button = self.utils.wait_and_find_element(
                By.XPATH, "//button[@type='submit']", condition='clickable'
            )
            
            # Store current URL before submission
            url_before_submit = self.driver.current_url
            self.logger.debug(f"URL before submit: {url_before_submit}")
            
            self.utils.safe_click(submit_button, "Step 1 submit button")
            
            # Wait for redirect
            self.logger.info("➤ Waiting for redirect to Step 2...")
            time.sleep(3)
            
            # Get URL after submission
            url_after_submit = self.driver.current_url
            self.logger.info(f"✓ Post-submission URL: {url_after_submit}")
            
            self.utils.take_screenshot("06_post_step1_submission")
            
            # Verify redirect to step2
            self.logger.info("➤ Verifying redirect...")
            if "step2" in url_after_submit.lower():
                self.logger.info("✓ STEP 1 TEST PASSED: Successfully redirected to Step 2")
                self.logger.info(f"✓ Assertion verified: 'step2' found in URL")
                return True
            else:
                self.logger.error("✗ STEP 1 TEST FAILED: Not redirected to Step 2")
                self.logger.error(f"✗ Assertion failed: 'step2' NOT found in URL: {url_after_submit}")
                
                # Check if URL changed at all
                if url_before_submit == url_after_submit:
                    self.logger.error("⚠ URL did not change after form submission")
                else:
                    self.logger.warning(f"⚠ URL changed but not to step2: {url_before_submit} → {url_after_submit}")
                
                # Check for error messages
                try:
                    page_text = self.driver.page_source.lower()
                    error_keywords = ['error', 'required', 'invalid', 'failed']
                    found_errors = [kw for kw in error_keywords if kw in page_text]
                    if found_errors:
                        self.logger.error(f"⚠ Possible error indicators found on page: {found_errors}")
                except:
                    pass
                
                self.utils.take_screenshot("06_step1_redirect_failed")
                return False
                
        except NoSuchElementException as e:
            self.logger.error(f"✗ Element not found in Step 1: {str(e)}")
            self.utils.take_screenshot("step1_element_missing")
            raise
        except TimeoutException as e:
            self.logger.error(f"✗ Timeout during Step 1: {str(e)}")
            self.utils.take_screenshot("step1_timeout")
            raise
        except Exception as e:
            self.logger.error(f"✗ Unexpected error in Step 1: {str(e)}")
            self.utils.take_screenshot("step1_unexpected_error")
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
                self.utils.take_screenshot("07_final_state")
                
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
            if self.test_passed:
                self.logger.info("TEST EXECUTION COMPLETED: ✓✓✓ ALL TESTS PASSED ✓✓✓")
            else:
                self.logger.info("TEST EXECUTION COMPLETED: ✗✗✗ SOME TESTS FAILED ✗✗✗")
            self.logger.info("=" * 80)
            
            # Log file location
            log_files = [h.baseFilename for h in self.logger.handlers if hasattr(h, 'baseFilename')]
            if log_files:
                self.logger.info(f"📄 Detailed logs saved to: {log_files[0]}")
    
    def run(self):
        """Main test execution flow"""
        try:
            # Setup
            self.setup()
            
            # Run prerequisite test (login)
            login_result = self.test_login()
            
            if not login_result:
                self.logger.critical("✗ Cannot proceed with Step 1 test - Login failed")
                self.test_passed = False
                return
            
            # Run main test (Step 1 profile setup)
            step1_result = self.test_profile_setup_step1()
            
            # Set overall test status
            self.test_passed = login_result and step1_result
            
            # Summary
            self.logger.info("")
            self.logger.info("=" * 80)
            self.logger.info("TEST EXECUTION SUMMARY")
            self.logger.info("=" * 80)
            self.logger.info(f"Prerequisite - Login Test:      {'✓ PASSED' if login_result else '✗ FAILED'}")
            self.logger.info(f"Main Test - Step 1 Setup:        {'✓ PASSED' if step1_result else '✗ FAILED'}")
            self.logger.info("-" * 80)
            self.logger.info(f"Overall Status:                  {'✓ PASSED' if self.test_passed else '✗ FAILED'}")
            self.logger.info("=" * 80)
            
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
    print(" Profile Setup Test - Step 1 Flow")
    print("="*80 + "\n")
    
    test = ProfileSetupTest()
    test.run()
    
    # Exit with appropriate code
    import sys
    sys.exit(0 if test.test_passed else 1)
