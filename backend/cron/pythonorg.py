import copy
import json
import time
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup
from cron.cron_utils.constants import Constants, UrlConstants
from cron.cron_utils.get_release_date_and_skills import (
    get_driver,
    get_skills,
    save_jobs,
)
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By


def pythonorg(options, driver):
    print("🚀 Starting PythonOrg scraper...")

    options.binary_location = Constants.BINARY_LOCATION

    start_url = UrlConstants.PYTHONORG_BASE_URL + UrlConstants.PYTHONORG_FILTER
    driver.get(start_url)
    time.sleep(5)
    html_content = driver.page_source

    soup = BeautifulSoup(html_content, "html5lib")
    data = soup.find("ol", class_="list-recent-jobs list-row-container menu")

    if not data:
        print("No job listings found.")
        return

    apply_urls = ""
    all_jobs = []
    for row in data:
        record = copy.deepcopy(Constants.RECORD)

        try:
            company = row.find("h2", attrs={"class": "listing-company"})
            apply_urls = UrlConstants.PYTHONORG_BASE_URL + company.span.a["href"]
            date = row.find("span", attrs={"class": "listing-posted"}).time.string.strip()

            if (
                datetime.strptime(date, "%d %B %Y").date()
                > (datetime.now() - timedelta(days=30)).date()
            ):
                # ✅ date formatting
                date_posted = datetime.strptime(date, "%d %B %Y").strftime("%Y-%m-%d")

                # ✅ company name
                company_name = company.br.nextSibling.strip()

                # ✅ title
                job_title = company.a.string.strip()

                # ✅ location
                location = row.find("span", attrs={"class": "listing-location"}).a.string.strip()

                # ✅ description
                description = ""

                # ✅ skills
                skills = get_skills(job_title, description)

                record.update(
                    {
                        "company_name": company_name,
                        "job_title": job_title,
                        "apply_url": apply_urls,
                        "release_date": date_posted if date_posted else Constants.YESTERDAY,
                        "skill": skills,
                        "location": location,
                        "salary": "",
                        "scraper": "PythonOrg",
                        "employment_type": "",
                    }
                )

                all_jobs.append(record)

        except:
            pass

    driver.quit()

    print("✅ Scraping complete! Found", len(all_jobs), "jobs.")

    if all_jobs:
        response = save_jobs(all_jobs=all_jobs)
        return response


options, driver = get_driver()
pythonorg(options, driver)
