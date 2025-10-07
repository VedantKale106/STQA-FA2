from selenium import webdriver
from selenium.webdriver.common.by import By
import time

driver = webdriver.Chrome()
driver.get("https://portfolioohub.vercel.app/login")
driver.find_element(By.NAME, "email").send_keys("john@gmail.com")
driver.find_element(By.NAME, "password").send_keys("john")
driver.find_element(By.XPATH, "//button[@type='submit']").click()
time.sleep(2)

# Go to preview
driver.get("https://portfolioohub.vercel.app/preview")
time.sleep(3)
assert "Resume" in driver.page_source or "profile" in driver.page_source
driver.quit()
