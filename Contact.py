from selenium import webdriver
from selenium.webdriver.common.by import By
import time

driver = webdriver.Chrome()
driver = webdriver.Chrome()
driver.get("https://portfolioohub.vercel.app/login")
driver.find_element(By.NAME, "email").send_keys("john@gmail.com")
driver.find_element(By.NAME, "password").send_keys("john")
driver.find_element(By.XPATH, "//button[@type='submit']").click()
time.sleep(2)

driver.get("https://portfolioohub.vercel.app/contact")

driver.find_element(By.NAME, "name").send_keys("Contact Test User")
driver.find_element(By.NAME, "email").send_keys("contactuser@example.com")
driver.find_element(By.NAME, "message").send_keys("This is an automation test message.")
driver.find_element(By.XPATH, "//button[@type='submit']").click()
time.sleep(2)
assert "Thank" in driver.page_source or "submitted" in driver.page_source
driver.quit()
