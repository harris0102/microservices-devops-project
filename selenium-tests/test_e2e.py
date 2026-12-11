import os
import time
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

VOTE_URL = os.getenv("VOTE_URL", "http://vote:80")
RESULT_URL = os.getenv("RESULT_URL", "http://result:4000")
SELENIUM_HUB = os.getenv("SELENIUM_HUB", "http://selenium-chrome:4444/wd/hub")

def open_with_retry(driver, url, retries=10, delay=2):
    for i in range(retries):
        try:
            driver.get(url)
            return
        except Exception as e:
            if i == retries - 1:
                raise e
            time.sleep(delay)

def test_voting_end_to_end():
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Remote(command_executor=SELENIUM_HUB, options=opts)
    os.makedirs("selenium-tests/screenshots", exist_ok=True)
    try:
        # Workflow 1: Load Vote UI and cast a vote for Option A (Cats)
        open_with_retry(driver, VOTE_URL)
        time.sleep(2)
        assert "Cats" in driver.page_source or "Dogs" in driver.page_source
        driver.find_element(By.ID, "a").click()
        time.sleep(2)
        driver.save_screenshot("selenium-tests/screenshots/01_vote_cast.png")

        # Workflow 2: Load Result UI and verify vote tally renders
        open_with_retry(driver, RESULT_URL)
        time.sleep(3)
        body = driver.find_element(By.TAG_NAME, "body").text
        assert "VOTE" in body.upper() or "%" in body
        driver.save_screenshot("selenium-tests/screenshots/02_result_verified.png")
    except Exception as exc:
        driver.save_screenshot("selenium-tests/screenshots/failed_e2e_test.png")
        raise exc
    finally:
        driver.quit()