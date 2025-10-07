from selenium import webdriver
from selenium.webdriver.common.by import By
import time

driver = webdriver.Chrome()  # To see UI
driver.get("https://portfolioohub.vercel.app/login")

driver.find_element(By.NAME, "email").send_keys("test@example.com")
driver.find_element(By.NAME, "password").send_keys("samplepassword")
driver.find_element(By.XPATH, "//button[@type='submit']").click()
time.sleep(3)
assert "home" in driver.current_url.lower() or "Invalid" in driver.page_source
driver.quit()
