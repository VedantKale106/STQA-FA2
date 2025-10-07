from selenium import webdriver
from selenium.webdriver.common.by import By
import time

driver = webdriver.Chrome()
driver.get("https://portfolioohub.vercel.app/login")
driver.find_element(By.NAME, "email").send_keys("john@gmail.com")
driver.find_element(By.NAME, "password").send_keys("john")
driver.find_element(By.XPATH, "//button[@type='submit']").click()
time.sleep(2)

driver.get("https://portfolioohub.vercel.app/view_profile")
# Resume download button (adjust selector as needed)
time.sleep(2)
# Manual check required for actual file download
driver.quit()
