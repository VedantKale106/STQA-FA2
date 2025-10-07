from selenium import webdriver
from selenium.webdriver.common.by import By
import time

driver = webdriver.Chrome()
driver.get("https://portfolioohub.vercel.app/register")

driver.find_element(By.NAME, "name").send_keys("New User")
driver.find_element(By.NAME, "email").send_keys("newuser@example.com")
driver.find_element(By.NAME, "password").send_keys("newpassword123")
driver.find_element(By.XPATH, "//button[@type='submit']").click()
time.sleep(2)
assert "login" in driver.current_url.lower() or "exists" in driver.page_source
driver.quit()
