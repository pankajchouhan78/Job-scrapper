import copy
import json
import random
import sys
import time
from datetime import datetime

import undetected_chromedriver as uc
from cron.cron_utils.constants import Constants, UrlConstants
from cron.cron_utils.get_release_date_and_skills import (
    get_driver,
    get_skills,
    is_cloudflare_challenge,
    parse_relative_date,
    random_sleep,
    save_jobs,
    scroll_page,
)
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

start_url = UrlConstants.JOBGETHER_BASE_URL + UrlConstants.JOBGETHER_FILTER


def scrape_jobs_on_page(driver, wait):
    jobs = []
    try:
        job_cards = wait.until(
            EC.presence_of_all_elements_located(
                (By.XPATH, "//div[contains(@class,'new-opportunity')]")
            )
        )
    except TimeoutException:
        print("Timeout waiting for job cards.")
        return jobs

    job_links = []
    for card in job_cards:
        try:
            title = card.find_element(By.TAG_NAME, "h3").text.strip()
            company = card.find_element(By.TAG_NAME, "p").text.strip()
            link = card.find_element(By.TAG_NAME, "a").get_attribute("href")

            # 🔥 Extract release date from job card span
            try:
                date_elem = card.find_element(By.XPATH, ".//span[contains(@class,'text-xs')]")
                raw_date_text = date_elem.text.strip()
                release_date = parse_relative_date(raw_date_text)
            except Exception:
                release_date = datetime.now().strftime("%Y-%m-{}")

            job_links.append((title, company, link, release_date))
        except Exception:
            continue

    for job_title, company_name, apply_urls, date_posted in job_links:
        record = copy.deepcopy(Constants.RECORD)

        try:
            driver.get(apply_urls)
            random_sleep(2, 4)

            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located(
                        (By.XPATH, "//div[contains(@class,'offer_info')]")
                    )
                )
            except TimeoutException:
                print(f"offer_info block not found in time for {link}")

            # ✅ Extract skills from skill tag block
            try:
                skill_div = driver.find_element(
                    By.XPATH,
                    "//div[contains(@class,'font-roboto') and contains(@class,'text-[14px]')]",
                )
                skill_links = skill_div.find_elements(By.TAG_NAME, "a")
                skills_list = [s.text.strip() for s in skill_links if s.text.strip()]

                skills = get_skills(job_title, ", ".join(skills_list))
            except Exception:
                skills = "Python"

            # Apply URL
            try:
                apply_button = driver.find_element(
                    By.XPATH, "//a[contains(@class,'btn-primary') or contains(text(),'Apply')]"
                )
                apply_urls = apply_button.get_attribute("href")
            except Exception:
                pass

            # Location
            try:
                loc_elem = driver.find_element(
                    By.XPATH, "//div[contains(@class,'offer_info')]//div[@data-tip]"
                )
                location = loc_elem.get_attribute("data-tip") or loc_elem.text
                location = location.strip()
            except Exception:
                location = "Remote"

            # Company URL
            try:
                comp_link = driver.find_element(By.XPATH, "//a[contains(@href,'/company/')]")
                company_url = comp_link.get_attribute("href")
            except Exception:
                company_url = ""

            # Company image/logo
            try:
                img_elem = driver.find_element(By.XPATH, "//img[contains(@alt,'Logo for')]")
                image = img_elem.get_attribute("src")
            except Exception:
                image = ""

        except Exception as e:
            print(f"Failed to open job detail: {link} {e}")

        record.update(
            {
                "company_name": company_name,
                "job_title": job_title,
                "apply_url": apply_urls,
                "release_date": date_posted if date_posted else Constants.YESTERDAY,
                "skill": skills,
                "location": location,
                "scraper": "JobGether",
                "salary": "",
                "employment_type": "",
                "image": image,
                "company_url": company_url,
            }
        )

        jobs.append(record)
        random_sleep(0.8, 1.5)

    return jobs


def jobgether(driver):
    try:
        wait = WebDriverWait(driver, Constants.JOB_WAIT_TIMEOUT)
        all_jobs = []
        page = 1

        # while True: # Need to use this line
        while page < 2:
            page_url = start_url + str(page)
            print(f"Scraping page {page}: {page_url}")

            retry = 0
            while retry <= Constants.MAX_CHALLENGE_RETRIES:
                try:
                    driver.get(page_url)
                except WebDriverException as e:
                    print(f"WebDriver.get() raised: {e}")
                    random_sleep(2, 4)

                time.sleep(Constants.PAGE_LOAD_WAIT)

                if is_cloudflare_challenge(driver):
                    retry += 1
                    wait_seconds = Constants.CHALLENGE_BACKOFF * retry + random.uniform(1.0, 3.0)
                    print(
                        f"Cloudflare challenge detected (attempt {retry}/{Constants.MAX_CHALLENGE_RETRIES}) Waiting :  {wait_seconds}"
                    )
                    time.sleep(wait_seconds)
                    try:
                        driver.execute_script("window.scrollTo(0, 200);")
                        random_sleep(0.5, 1.5)
                        driver.execute_script("window.scrollTo(0, 0);")
                    except Exception:
                        pass

                    if retry >= Constants.MAX_CHALLENGE_RETRIES:
                        print("Too many Cloudflare challenge retries. Stopping.")
                        page = None
                        break
                    continue
                else:
                    break

            if page is None:
                break

            scroll_page(driver)
            page_jobs = scrape_jobs_on_page(driver, wait)

            if not page_jobs:
                print(f"No jobs found on page {page}. Stopping.")
                break

            all_jobs.extend(page_jobs)
            print(f"Found {len(page_jobs)} jobs on page {page}. Total so far: {len(all_jobs)}")
            random_sleep(3.0, 6.0)
            page += 1

        print(f"Displayed {len(all_jobs)} jobs in terminal.")

    except Exception as e:
        print("Unhandled exception in main: %s", e)
    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass

    if all_jobs:
        response = save_jobs(all_jobs=all_jobs)
        return response


driver = get_driver(driver_type="uc")
jobgether(driver)
