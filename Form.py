from selenium import webdriver
from selenium.webdriver.common.by import By
import time

driver = webdriver.Chrome()
driver.get("https://portfolioohub.vercel.app/login")
# Login First
driver.find_element(By.NAME, "email").send_keys("test@example.com")
driver.find_element(By.NAME, "password").send_keys("samplepassword")
driver.find_element(By.XPATH, "//button[@type='submit']").click()
time.sleep(2)

# Step 1 - Profile setup page
driver.get("https://portfolioohub.vercel.app/step1")
driver.find_element(By.NAME, "name").send_keys("Test User")
driver.find_element(By.NAME, "about").send_keys("About Test User")
driver.find_element(By.NAME, "skills").send_keys("Python, Selenium, Flask")
driver.find_element(By.XPATH, "//button[@type='submit']").click()
# Check redirect
time.sleep(2)
assert "step2" in driver.current_url
driver.quit()
