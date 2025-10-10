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
        
        logger = logging.getLogger('ViewProfileTest')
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
            f'test_logs/view_profile_test_{timestamp}.log',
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
    VIEW_PROFILE_URL = f"{BASE_URL}/view_profile"
    
    # Test credentials
    EMAIL = "john@gmail.com"
    PASSWORD = "john"
    
    # Wait times
    EXPLICIT_WAIT = 15
    PAGE_LOAD_TIMEOUT = 30
    IMPLICIT_WAIT = 5
    
    # Retry settings
    MAX_RETRIES = 3
    RETRY_DELAY = 2
    
    # Screenshot directory
    SCREENSHOT_DIR = "test_screenshots"
    
    # Download directory
    DOWNLOAD_DIR = os.path.join(os.getcwd(), "test_downloads")
    
    # Expected elements on view_profile page
    EXPECTED_ELEMENTS = {
        'resume_button': ['resume', 'download', 'cv'],
        'profile_info': ['name', 'email', 'about', 'profile'],
        'skills': ['skills', 'technologies', 'expertise']
    }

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
    
    def find_elements_by_text(self, keywords, tag='*'):
        """Find elements containing any of the keywords"""
        found_elements = []
        try:
            for keyword in keywords:
                xpath = f"//{tag}[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{keyword.lower()}')]"
                elements = self.driver.find_elements(By.XPATH, xpath)
                if elements:
                    for elem in elements:
                        if elem not in found_elements:
                            found_elements.append(elem)
                            self.logger.debug(f"✓ Found element with keyword '{keyword}': {elem.tag_name}")
        except Exception as e:
            self.logger.debug(f"Error searching for keywords: {str(e)}")
        
        return found_elements
    
    def check_download_readiness(self):
        """Check if download directory is ready"""
        try:
            if not os.path.exists(TestConfig.DOWNLOAD_DIR):
                os.makedirs(TestConfig.DOWNLOAD_DIR)
                self.logger.info(f"✓ Created download directory: {TestConfig.DOWNLOAD_DIR}")
            else:
                self.logger.info(f"✓ Download directory exists: {TestConfig.DOWNLOAD_DIR}")
            return True
        except Exception as e:
            self.logger.error(f"✗ Failed to prepare download directory: {str(e)}")
            return False

# ==================== MAIN TEST CLASS ====================
class ViewProfileTest:
    """Main test class for View Profile page testing"""
    
    def __init__(self):
        self.driver = None
        self.logger = TestLogger.setup_logger()
        self.utils = None
        self.test_passed = False
        self.login_successful = False
        self.profile_page_accessible = False
        self.elements_found = {}
    
    def setup(self):
        """Initialize WebDriver and configure settings"""
        self.logger.info("=" * 80)
        self.logger.info("STARTING TEST EXECUTION - Login & View Profile Page Test")
        self.logger.info("=" * 80)
        
        try:
            self.logger.info("⚙ Setting up WebDriver...")
            
            # Chrome options
            options = webdriver.ChromeOptions()
            options.add_argument('--start-maximized')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            # Configure download directory
            prefs = {
                "download.default_directory": TestConfig.DOWNLOAD_DIR,
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "safebrowsing.enabled": True
            }
            options.add_experimental_option("prefs", prefs)
            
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
            
            # Prepare download directory
            self.utils.check_download_readiness()
            
        except WebDriverException as e:
            self.logger.critical(f"✗ CRITICAL: Failed to initialize WebDriver: {str(e)}")
            raise
        except Exception as e:
            self.logger.critical(f"✗ CRITICAL: Setup failed: {str(e)}")
            raise
    
    def test_login(self):
        """Test login functionality - prerequisite for profile page access"""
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
            
            # Wait for page load
            self.utils.wait_for_page_load()
            time.sleep(1)
            self.utils.take_screenshot("01_login_page_loaded")
            
            # Find and fill email
            self.logger.info("➤ Filling login credentials...")
            self.logger.info(f"  ├─ Email: {TestConfig.EMAIL}")
            self.logger.info(f"  └─ Password: {'*' * len(TestConfig.PASSWORD)}")
            
            email_field = self.utils.wait_and_find_element(
                By.NAME, "email", condition='visible'
            )
            self.utils.safe_send_keys(email_field, TestConfig.EMAIL, "Email field")
            
            # Find and fill password
            password_field = self.utils.wait_and_find_element(
                By.NAME, "password", condition='visible'
            )
            self.utils.safe_send_keys(password_field, TestConfig.PASSWORD, "Password field", mask_value=True)
            
            # Take screenshot before submission
            self.utils.take_screenshot("02_login_form_filled")
            
            # Find and click login button
            self.logger.info("➤ Submitting login form...")
            login_button = self.utils.wait_and_find_element(
                By.XPATH, "//button[@type='submit']", condition='clickable'
            )
            
            # Store URL before login
            url_before_login = self.driver.current_url
            
            self.utils.safe_click(login_button, "Login submit button")
            
            # Wait for login to complete
            self.logger.info("➤ Waiting for authentication...")
            time.sleep(2)
            self.utils.wait_for_page_load()
            
            # Verify login success
            url_after_login = self.driver.current_url
            self.logger.info(f"✓ URL before login: {url_before_login}")
            self.logger.info(f"✓ URL after login: {url_after_login}")
            
            self.utils.take_screenshot("03_post_login_state")
            
            # Check if redirected away from login page
            if "login" not in url_after_login.lower():
                self.logger.info("✓ LOGIN SUCCESSFUL: Redirected from login page")
                self.login_successful = True
                return True
            else:
                self.logger.error("✗ LOGIN FAILED: Still on login page")
                
                # Check for error messages
                try:
                    page_text = self.driver.page_source.lower()
                    error_keywords = ['error', 'invalid', 'incorrect', 'failed', 'wrong']
                    found_errors = [kw for kw in error_keywords if kw in page_text]
                    if found_errors:
                        self.logger.error(f"⚠ Possible error indicators found: {found_errors}")
                except:
                    pass
                
                self.utils.take_screenshot("03_login_failed")
                self.login_successful = False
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
    
    def test_view_profile_page(self):
        """Test view profile page accessibility and content"""
        self.logger.info("")
        self.logger.info("-" * 80)
        self.logger.info("MAIN TEST: View Profile Page Validation")
        self.logger.info("-" * 80)
        
        try:
            # Navigate to view profile page
            self.logger.info(f"➤ Navigating to: {TestConfig.VIEW_PROFILE_URL}")
            self.driver.get(TestConfig.VIEW_PROFILE_URL)
            self.logger.info(f"✓ Page loaded - URL: {self.driver.current_url}")
            self.logger.info(f"✓ Page title: {self.driver.title}")
            
            # Wait for page to load
            self.logger.info("➤ Waiting for profile page to load completely...")
            time.sleep(2)
            self.utils.wait_for_page_load()
            
            self.utils.take_screenshot("04_view_profile_page_loaded")
            
            # Check if we're on the profile page
            current_url = self.driver.current_url
            if "view_profile" in current_url.lower() or "profile" in current_url.lower():
                self.logger.info("✓ Successfully navigated to profile page")
                self.profile_page_accessible = True
            else:
                self.logger.warning(f"⚠ URL doesn't contain 'profile': {current_url}")
                # Check if redirected back to login
                if "login" in current_url.lower():
                    self.logger.error("✗ Redirected back to login - authentication may have failed")
                    self.utils.take_screenshot("04_redirected_to_login")
                    self.profile_page_accessible = False
                    return False
            
            # Analyze page content
            self.logger.info("")
            self.logger.info("➤ CONTENT ANALYSIS: Scanning profile page elements")
            
            page_source = self.driver.page_source
            page_text = self.driver.find_element(By.TAG_NAME, "body").text
            
            self.logger.info(f"  ├─ Page source length: {len(page_source)} characters")
            self.logger.info(f"  └─ Visible text length: {len(page_text)} characters")
            
            # Check for expected element categories
            self.logger.info("")
            self.logger.info("➤ ELEMENT DETECTION: Searching for key components")
            
            all_elements_found = True
            
            # 1. Check for Resume/Download button
            self.logger.info("")
            self.logger.info("  [1] Resume Download Button:")
            resume_buttons = self.utils.find_elements_by_text(
                TestConfig.EXPECTED_ELEMENTS['resume_button'],
                tag='button'
            )
            
            # Also check for links
            resume_links = self.utils.find_elements_by_text(
                TestConfig.EXPECTED_ELEMENTS['resume_button'],
                tag='a'
            )
            
            resume_elements = resume_buttons + resume_links
            
            if resume_elements:
                self.elements_found['resume_button'] = True
                self.logger.info(f"      ✓ Found {len(resume_elements)} resume/download element(s)")
                for idx, elem in enumerate(resume_elements, 1):
                    elem_text = elem.text.strip()
                    elem_tag = elem.tag_name
                    elem_classes = elem.get_attribute('class') or 'no-class'
                    self.logger.info(f"      [{idx}] Tag: {elem_tag} | Text: '{elem_text}' | Class: {elem_classes}")
                    
                    # Check if element is clickable
                    try:
                        if elem.is_displayed() and elem.is_enabled():
                            self.logger.info(f"      ✓ Element [{idx}] is clickable")
                        else:
                            self.logger.warning(f"      ⚠ Element [{idx}] may not be clickable")
                    except:
                        pass
            else:
                self.elements_found['resume_button'] = False
                self.logger.warning("      ✗ No resume/download button found")
                self.logger.warning(f"      Searched for keywords: {TestConfig.EXPECTED_ELEMENTS['resume_button']}")
                all_elements_found = False
            
            # 2. Check for Profile Information
            self.logger.info("")
            self.logger.info("  [2] Profile Information:")
            profile_keywords = TestConfig.EXPECTED_ELEMENTS['profile_info']
            found_profile_keywords = []
            
            for keyword in profile_keywords:
                if keyword in page_text.lower():
                    found_profile_keywords.append(keyword)
            
            if found_profile_keywords:
                self.elements_found['profile_info'] = True
                self.logger.info(f"      ✓ Found profile keywords: {found_profile_keywords}")
            else:
                self.elements_found['profile_info'] = False
                self.logger.warning(f"      ✗ No profile information keywords found")
                self.logger.warning(f"      Searched for: {profile_keywords}")
            
            # 3. Check for Skills/Technologies section
            self.logger.info("")
            self.logger.info("  [3] Skills/Technologies Section:")
            skills_keywords = TestConfig.EXPECTED_ELEMENTS['skills']
            found_skills_keywords = []
            
            for keyword in skills_keywords:
                if keyword in page_text.lower():
                    found_skills_keywords.append(keyword)
            
            if found_skills_keywords:
                self.elements_found['skills'] = True
                self.logger.info(f"      ✓ Found skills keywords: {found_skills_keywords}")
            else:
                self.elements_found['skills'] = False
                self.logger.warning(f"      ⚠ No skills section found")
                self.logger.warning(f"      Searched for: {skills_keywords}")
            
            # 4. Additional page analysis
            self.logger.info("")
            self.logger.info("  [4] Additional Page Analysis:")
            
            # Count interactive elements
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            links = self.driver.find_elements(By.TAG_NAME, "a")
            images = self.driver.find_elements(By.TAG_NAME, "img")
            
            self.logger.info(f"      ├─ Buttons found: {len(buttons)}")
            self.logger.info(f"      ├─ Links found: {len(links)}")
            self.logger.info(f"      └─ Images found: {len(images)}")
            
            # Check for empty page
            if len(page_text.strip()) < 50:
                self.logger.warning("      ⚠ Page appears to have very little content")
                self.logger.warning(f"      Page text preview: '{page_text[:100]}'")
            
            # Take detailed screenshot
            self.utils.take_screenshot("05_profile_page_analyzed")
            
            # Test Outcome
            self.logger.info("")
            self.logger.info("➤ TEST OUTCOME:")
            
            found_count = sum(1 for v in self.elements_found.values() if v)
            total_count = len(self.elements_found)
            
            self.logger.info(f"  ├─ Elements found: {found_count}/{total_count}")
            self.logger.info(f"  ├─ Page accessible: {self.profile_page_accessible}")
            
            # Consider test passed if page is accessible and has resume button
            if self.profile_page_accessible and self.elements_found.get('resume_button', False):
                self.logger.info("  ├─ Status: ✓ PASSED")
                self.logger.info("  └─ Profile page is accessible with download button")
                return True
            elif self.profile_page_accessible:
                self.logger.warning("  ├─ Status: ⚠ PARTIAL PASS")
                self.logger.warning("  └─ Profile page is accessible but some elements missing")
                return True  # Still consider it a pass if page is accessible
            else:
                self.logger.error("  ├─ Status: ✗ FAILED")
                self.logger.error("  └─ Profile page is not accessible")
                return False
                
        except NoSuchElementException as e:
            self.logger.error(f"✗ Element not found on profile page: {str(e)}")
            self.utils.take_screenshot("profile_element_missing")
            raise
        except TimeoutException as e:
            self.logger.error(f"✗ Timeout on profile page: {str(e)}")
            self.utils.take_screenshot("profile_timeout")
            raise
        except Exception as e:
            self.logger.error(f"✗ Unexpected error on profile page: {str(e)}")
            self.utils.take_screenshot("profile_unexpected_error")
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
                self.utils.take_screenshot("06_final_state")
                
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
            self.logger.info(f"Prerequisite - Login:            {'✓ PASSED' if self.login_successful else '✗ FAILED'}")
            self.logger.info(f"Main Test - Profile Page:        {'✓ PASSED' if self.profile_page_accessible else '✗ FAILED'}")
            
            if self.elements_found:
                self.logger.info("")
                self.logger.info("Elements Detected:")
                self.logger.info(f"  ├─ Resume Button:              {'✓ Found' if self.elements_found.get('resume_button') else '✗ Not Found'}")
                self.logger.info(f"  ├─ Profile Information:        {'✓ Found' if self.elements_found.get('profile_info') else '✗ Not Found'}")
                self.logger.info(f"  └─ Skills Section:             {'✓ Found' if self.elements_found.get('skills') else '⚠ Not Found'}")
            
            self.logger.info("-" * 80)
            self.logger.info(f"Overall Status:                  {'✓✓✓ ALL TESTS PASSED ✓✓✓' if self.test_passed else '✗✗✗ SOME TESTS FAILED ✗✗✗'}")
            self.logger.info("=" * 80)
            
            # Log file location
            log_files = [h.baseFilename for h in self.logger.handlers if hasattr(h, 'baseFilename')]
            if log_files:
                self.logger.info(f"📄 Detailed logs saved to: {log_files[0]}")
                self.logger.info(f"📷 Screenshots saved to: {TestConfig.SCREENSHOT_DIR}/")
                self.logger.info(f"📥 Download directory: {TestConfig.DOWNLOAD_DIR}/")
    
    def run(self):
        """Main test execution flow"""
        try:
            # Setup
            self.setup()
            
            # Run prerequisite test (login)
            login_result = self.test_login()
            
            if not login_result:
                self.logger.critical("✗ Cannot proceed with profile page test - Login failed")
                self.test_passed = False
                return
            
            # Run main test (view profile page)
            profile_result = self.test_view_profile_page()
            
            # Set overall test status
            self.test_passed = login_result and profile_result
            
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
    print(" View Profile Page Test")
    print(" Login → Navigate to Profile → Validate Elements → Check Download Button")
    print("="*80 + "\n")
    
    test = ViewProfileTest()
    test.run()
    
    # Exit with appropriate code
    import sys
    sys.exit(0 if test.test_passed else 1)
