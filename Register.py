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
        
        logger = logging.getLogger('RegistrationTest')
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
            f'test_logs/registration_test_{timestamp}.log',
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
    REGISTER_URL = f"{BASE_URL}/register"
    LOGIN_URL = f"{BASE_URL}/login"
    
    # Test user data
    USER_NAME = "New User11"
    USER_EMAIL = "newuser11@example.com"
    USER_PASSWORD = "newpassword123"
    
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
    SUCCESS_URL_KEYWORD = "login"
    FAILURE_PAGE_KEYWORD = "exists"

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
            
            # Verify text was entered (for non-password fields)
            if not mask_value:
                try:
                    entered_value = element.get_attribute('value')
                    if entered_value == keys:
                        self.logger.debug(f"✓ Value verified in '{element_name}'")
                    else:
                        self.logger.warning(f"⚠ Value mismatch in '{element_name}': expected '{keys}', got '{entered_value}'")
                except:
                    pass
            
            # Log with masking for sensitive data
            display_value = "********" if mask_value else keys[:30] + ('...' if len(keys) > 30 else '')
            self.logger.info(f"✓ Keys sent to '{element_name}': {display_value}")
            
            return True
        except Exception as e:
            self.logger.error(f"✗ Failed to send keys to '{element_name}': {str(e)}")
            self.take_screenshot(f"send_keys_failed_{element_name.replace(' ', '_')}")
            raise
    
    def wait_for_page_load(self, timeout=10):
        """Wait for page to load completely"""
        try:
            self.logger.debug("Waiting for page to load completely...")
            wait = WebDriverWait(self.driver, timeout)
            wait.until(lambda driver: driver.execute_script("return document.readyState") == "complete")
            self.logger.debug("✓ Page load complete")
            return True
        except TimeoutException:
            self.logger.warning("⚠ Page load timeout - proceeding anyway")
            return False
    
    def validate_email_format(self, email):
        """Basic email format validation"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

# ==================== MAIN TEST CLASS ====================
class RegistrationTest:
    """Main test class for User Registration testing"""
    
    def __init__(self):
        self.driver = None
        self.logger = TestLogger.setup_logger()
        self.utils = None
        self.test_passed = False
        self.registration_status = None  # 'success', 'user_exists', or 'error'
    
    def setup(self):
        """Initialize WebDriver and configure settings"""
        self.logger.info("=" * 80)
        self.logger.info("STARTING TEST EXECUTION - User Registration Test")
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
    
    def test_registration_flow(self):
        """Test complete registration flow with assertion validation"""
        self.logger.info("")
        self.logger.info("-" * 80)
        self.logger.info("TEST: User Registration Flow")
        self.logger.info("-" * 80)
        
        try:
            # Step 1: Navigate to registration page
            self.logger.info("➤ STEP 1: Navigate to Registration Page")
            self.logger.info(f"  ├─ Target URL: {TestConfig.REGISTER_URL}")
            self.driver.get(TestConfig.REGISTER_URL)
            self.logger.info(f"  ├─ Current URL: {self.driver.current_url}")
            self.logger.info(f"  └─ Page title: {self.driver.title}")
            
            # Wait for page load
            self.utils.wait_for_page_load()
            time.sleep(1)
            self.utils.take_screenshot("01_registration_page_loaded")
            
            # Verify we're on registration page
            if "register" in self.driver.current_url.lower():
                self.logger.info("✓ Successfully navigated to registration page")
            else:
                self.logger.warning(f"⚠ URL doesn't contain 'register': {self.driver.current_url}")
            
            # Step 2: Validate test data
            self.logger.info("")
            self.logger.info("➤ STEP 2: Validate Test Data")
            self.logger.info(f"  ├─ Name: {TestConfig.USER_NAME}")
            self.logger.info(f"  ├─ Email: {TestConfig.USER_EMAIL}")
            self.logger.info(f"  └─ Password: {'*' * len(TestConfig.USER_PASSWORD)}")
            
            # Validate email format
            if self.utils.validate_email_format(TestConfig.USER_EMAIL):
                self.logger.info("✓ Email format is valid")
            else:
                self.logger.warning(f"⚠ Email format may be invalid: {TestConfig.USER_EMAIL}")
            
            # Validate password strength
            if len(TestConfig.USER_PASSWORD) >= 8:
                self.logger.info(f"✓ Password meets minimum length requirement (8+ characters)")
            else:
                self.logger.warning(f"⚠ Password is short: {len(TestConfig.USER_PASSWORD)} characters")
            
            # Step 3: Fill registration form
            self.logger.info("")
            self.logger.info("➤ STEP 3: Fill Registration Form")
            
            # Fill name field
            self.logger.info("  ├─ Locating name field...")
            name_field = self.utils.wait_and_find_element(
                By.NAME, "name", condition='visible'
            )
            self.utils.safe_send_keys(name_field, TestConfig.USER_NAME, "Name field")
            
            # Fill email field
            self.logger.info("  ├─ Locating email field...")
            email_field = self.utils.wait_and_find_element(
                By.NAME, "email", condition='visible'
            )
            self.utils.safe_send_keys(email_field, TestConfig.USER_EMAIL, "Email field")
            
            # Fill password field
            self.logger.info("  └─ Locating password field...")
            password_field = self.utils.wait_and_find_element(
                By.NAME, "password", condition='visible'
            )
            self.utils.safe_send_keys(password_field, TestConfig.USER_PASSWORD, "Password field", mask_value=True)
            
            # Take screenshot with filled form
            self.utils.take_screenshot("02_registration_form_filled")
            
            # Step 4: Submit registration form
            self.logger.info("")
            self.logger.info("➤ STEP 4: Submit Registration Form")
            
            # Store URL before submission
            url_before_submit = self.driver.current_url
            self.logger.debug(f"  ├─ URL before submit: {url_before_submit}")
            
            # Find and click submit button
            submit_button = self.utils.wait_and_find_element(
                By.XPATH, "//button[@type='submit']", condition='clickable'
            )
            self.utils.safe_click(submit_button, "Registration submit button")
            
            # Step 5: Wait for response
            self.logger.info("")
            self.logger.info("➤ STEP 5: Wait for Server Response")
            self.logger.info("  ├─ Waiting 2 seconds for server response...")
            time.sleep(2)
            self.utils.wait_for_page_load()
            
            url_after_submit = self.driver.current_url
            self.logger.info(f"  ├─ URL after submit: {url_after_submit}")
            self.logger.info(f"  └─ Page title: {self.driver.title}")
            
            self.utils.take_screenshot("03_post_registration_state")
            
            # Step 6: Validate assertion
            self.logger.info("")
            self.logger.info("➤ STEP 6: Validate Registration Outcome (Assertion Check)")
            self.logger.info(f"  ├─ Assertion: '{TestConfig.SUCCESS_URL_KEYWORD}' in URL (success) OR '{TestConfig.FAILURE_PAGE_KEYWORD}' in page (user exists)")
            
            # Check for successful registration (login in URL)
            is_login_in_url = TestConfig.SUCCESS_URL_KEYWORD in url_after_submit.lower()
            self.logger.info(f"  ├─ Check 1: '{TestConfig.SUCCESS_URL_KEYWORD}' in URL? {is_login_in_url}")
            
            # Check for user already exists message
            page_source = self.driver.page_source
            is_exists_in_page = TestConfig.FAILURE_PAGE_KEYWORD in page_source
            self.logger.info(f"  ├─ Check 2: '{TestConfig.FAILURE_PAGE_KEYWORD}' in page source? {is_exists_in_page}")
            
            # Determine outcome
            self.logger.info("")
            self.logger.info("➤ STEP 7: Determine Test Outcome")
            
            if is_login_in_url:
                self.registration_status = 'success'
                self.logger.info("  ├─ Outcome: REGISTRATION SUCCESSFUL")
                self.logger.info(f"  ├─ Evidence: URL contains '{TestConfig.SUCCESS_URL_KEYWORD}'")
                self.logger.info(f"  ├─ Current URL: {url_after_submit}")
                self.logger.info("  ├─ Action: User registered and redirected to login page")
                self.logger.info("  └─ Assertion: ✓ PASSED")
                self.utils.take_screenshot("04_registration_success")
                return True
                
            elif is_exists_in_page:
                self.registration_status = 'user_exists'
                self.logger.info("  ├─ Outcome: USER ALREADY EXISTS")
                self.logger.info(f"  ├─ Evidence: Page contains '{TestConfig.FAILURE_PAGE_KEYWORD}'")
                self.logger.info(f"  ├─ Email: {TestConfig.USER_EMAIL}")
                self.logger.info("  ├─ Action: Registration prevented (duplicate email)")
                self.logger.info("  └─ Assertion: ✓ PASSED (Expected failure detected)")
                
                # Look for the exact error message
                try:
                    page_text_lower = page_source.lower()
                    error_variations = [
                        'user already exists',
                        'email already exists',
                        'account already exists',
                        'already registered',
                        'email is already in use'
                    ]
                    
                    found_messages = []
                    for variation in error_variations:
                        if variation in page_text_lower:
                            found_messages.append(variation)
                    
                    if found_messages:
                        self.logger.info(f"  ↳ Specific error message(s): {found_messages}")
                except:
                    pass
                
                self.utils.take_screenshot("04_user_already_exists")
                return True
                
            else:
                self.registration_status = 'error'
                self.logger.error("  ├─ Outcome: UNEXPECTED STATE")
                self.logger.error("  ├─ Neither success nor expected failure condition met")
                self.logger.error(f"  ├─ Expected: '{TestConfig.SUCCESS_URL_KEYWORD}' in URL OR '{TestConfig.FAILURE_PAGE_KEYWORD}' in page")
                self.logger.error(f"  ├─ Actual URL: {url_after_submit}")
                self.logger.error("  └─ Assertion: ✗ FAILED")
                
                # Additional debugging
                self.logger.error("")
                self.logger.error("  Debug Information:")
                
                # Check if URL changed at all
                if url_before_submit == url_after_submit:
                    self.logger.error("  ├─ ⚠ URL did not change after submission")
                    self.logger.error("  ├─ Possible causes: Form validation error, JavaScript error, network issue")
                else:
                    self.logger.error(f"  ├─ ℹ URL changed: {url_before_submit} → {url_after_submit}")
                
                # Check for validation errors
                validation_keywords = [
                    'required', 'invalid', 'error', 'must be', 'cannot be',
                    'please enter', 'field is required', 'incorrect format'
                ]
                found_validations = []
                page_text_lower = page_source.lower()
                
                for keyword in validation_keywords:
                    if keyword in page_text_lower:
                        found_validations.append(keyword)
                
                if found_validations:
                    self.logger.error(f"  ├─ ⚠ Found validation keywords: {found_validations}")
                    self.logger.error("  ├─ Possible cause: Form validation failed")
                else:
                    self.logger.error("  ├─ ℹ No validation error keywords found")
                
                # Check for common error messages
                error_keywords = ['error', 'fail', 'problem', 'issue', 'try again']
                found_errors = []
                for keyword in error_keywords:
                    if keyword in page_text_lower:
                        found_errors.append(keyword)
                
                if found_errors:
                    self.logger.error(f"  ├─ ⚠ Found error keywords: {found_errors}")
                
                # Get visible text preview
                try:
                    visible_text = self.driver.find_element(By.TAG_NAME, "body").text
                    if visible_text.strip():
                        preview = visible_text[:200].replace('\n', ' ')
                        self.logger.error(f"  ├─ Page text preview: '{preview}...'")
                    else:
                        self.logger.error("  ├─ ⚠ Page appears to have no visible text")
                except:
                    pass
                
                # Check page source length
                self.logger.error(f"  └─ ℹ Page source length: {len(page_source)} characters")
                
                self.utils.take_screenshot("04_unexpected_state")
                return False
                
        except NoSuchElementException as e:
            self.logger.error(f"✗ Element not found during registration: {str(e)}")
            self.logger.error("  └─ This usually means the page structure is different than expected")
            self.utils.take_screenshot("error_element_not_found")
            raise
        except TimeoutException as e:
            self.logger.error(f"✗ Timeout during registration: {str(e)}")
            self.logger.error("  └─ Element took too long to appear or page didn't load")
            self.utils.take_screenshot("error_timeout")
            raise
        except Exception as e:
            self.logger.error(f"✗ Unexpected error during registration: {str(e)}")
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
            
            if self.registration_status == 'success':
                self.logger.info("Result: ✓✓✓ REGISTRATION SUCCESSFUL ✓✓✓")
                self.logger.info("Status: New user registered and redirected to login page")
                self.logger.info(f"User: {TestConfig.USER_NAME} ({TestConfig.USER_EMAIL})")
            elif self.registration_status == 'user_exists':
                self.logger.info("Result: ✓✓✓ USER ALREADY EXISTS (EXPECTED) ✓✓✓")
                self.logger.info("Status: System correctly detected duplicate email")
                self.logger.info(f"Email: {TestConfig.USER_EMAIL}")
            elif self.registration_status == 'error':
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
            test_result = self.test_registration_flow()
            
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
    print(" User Registration Test")
    print(" Testing both successful registration and duplicate user scenarios")
    print("="*80 + "\n")
    
    test = RegistrationTest()
    test.run()
    
    # Exit with appropriate code
    import sys
    sys.exit(0 if test.test_passed else 1)
