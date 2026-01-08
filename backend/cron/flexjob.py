import copy
import json
import time

import requests
import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from cron.cron_utils.constants import Constants, UrlConstants
from cron.cron_utils.get_release_date_and_skills import (
    get_driver,
    get_skills,
    parse_relative_date,
    save_jobs,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

start_url = UrlConstants.FLEXJOB_BASE_URL + UrlConstants.FLEXJOB_FILTER


def flexjobs_scraper(driver):

    all_jobs = []
    page = 1

    # while True:
    while page < 2:
        print(f"Scraping FlexJobs page {page}")

        # Load page
        if page == 1:
            driver.get(start_url)
        else:
            driver.get(f"{start_url}&page={page}")

        # Wait for job cards to appear
        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'a[id^="job-name"]'))
            )
        except:
            print("No job cards found — stopping.")
            break

        time.sleep(2)

        try:
            # Parse the page
            soup = BeautifulSoup(driver.page_source, "html.parser")
            job_cards = soup.select("div[data-index]")

            if not job_cards:
                print("No jobs found on this page — ending.")
                break

            for card in job_cards:
                record = copy.deepcopy(Constants.RECORD)

                company_name = "On Subscription"
                # Job title + apply url
                title_el = card.select_one('a[id^="job-name"]')
                if title_el:
                    job_title = title_el.text.strip()
                    apply_url = UrlConstants.FLEXJOB_BASE_URL + title_el.get("href", "")

                # Release date
                date_el = card.select_one('span[id^="date-diff"]')
                if date_el:
                    release_date = parse_relative_date(date_el.text.strip())
                    date_posted = parse_relative_date(release_date)
                # Location
                location_el = card.select_one('span[id^="allowedlocation"]')
                if location_el:
                    location = location_el.text.strip()

                desc_el = card.select_one("p.sc-jv5lm6-4.dAsgtY")
                desc = desc_el.get_text(" ", strip=True).lower() if desc_el else ""

                skills = get_skills(job_title, desc)

                record.update(
                    {
                        "company_name": company_name,
                        "job_title": job_title,
                        "apply_url": apply_url,
                        "release_date": date_posted if date_posted else Constants.YESTERDAY,
                        "skill": skills,
                        "location": location,
                        "scraper": "FlexJobs",
                        "salary": "",
                        "employment_type": "",
                        "image": "",
                    }
                )

                all_jobs.append(record)

            page += 1
            time.sleep(2)
        except Exception as e:
            print(f"An error occurred: {e}")
        finally:
            if driver:
                driver.close()

    if all_jobs:
        response = save_jobs(all_jobs=all_jobs)
        return response


driver = get_driver(driver_type="uc")
flexjobs_scraper(driver)
