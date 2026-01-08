import copy
import json
import time

import requests
from bs4 import BeautifulSoup
from cron.cron_utils.constants import Constants, UrlConstants
from cron.cron_utils.get_release_date_and_skills import (
    format_date_to_ymd,
    get_driver,
    get_skills,
    parse_relative_date,
    save_jobs,
)
from selenium import webdriver


def remotepython_jobs(options, driver):
    print("🚀 Starting RemotePython scraper...")

    options.binary_location = Constants.BINARY_LOCATION

    start_url = UrlConstants.REMOTEPYTHON_BASE_URL + UrlConstants.REMOTEPYTHON_FILTER
    driver.get(start_url)
    time.sleep(5)

    all_jobs = []

    html = driver.page_source
    soup = BeautifulSoup(html, "html5lib")

    job_list_section = soup.find("div", class_="box-list")
    if not job_list_section:
        print("⚠️ Couldn’t find job list section.")
        return

    job_items = job_list_section.find_all("div", class_="item")

    print(f"🔍 Found {len(job_items)} jobs on RemotePython")

    for job in job_items:

        record = copy.deepcopy(Constants.RECORD)

        try:
            # Build apply URL
            relative_url = job.find("a")["href"]
            apply_url = UrlConstants.REMOTEPYTHON_BASE_URL + relative_url

            # Extract date
            date_raw = job.find("div", class_="col-md-11").div.span.get_text(strip=True)
            date_raw = date_raw.replace("Posted: ", "").strip()

            # Only allow recent jobs
            if date_raw not in Constants.POSIBLE_POSTED_DATES and "hour" not in date_raw:
                date_posted = format_date_to_ymd(date_raw)
            else:
                date_posted = parse_relative_date(date_raw)

            # Open job page using same driver
            driver.get(apply_url)
            time.sleep(3)

            html2 = driver.page_source
            soup2 = BeautifulSoup(html2, "html5lib")

            job_title = soup2.find("h2", class_="title").get_text(strip=True)

            # company + location
            info_list = soup2.find("ul", class_="list-inline").find_all("li")
            company_name = info_list[0].get_text(strip=True)
            location = info_list[1].get_text(strip=True)

            # company URL
            detail_sections = soup2.find("div", class_="block-section box-item-details").find_all(
                "ul"
            )
            company_url = detail_sections[-1].a.get_text(strip=True)

            # Skills
            skills = ""
            for li in detail_sections[-2].find_all("li"):
                skills += li.get_text(strip=True) + ", "

            # infer extra skills using helper
            full_desc = soup2.get_text(" ", strip=True).lower()
            skills = get_skills(job_title, full_desc + skills)

            # Save record
            record.update(
                {
                    "company_name": company_name,
                    "job_title": job_title,
                    "apply_url": apply_url,
                    "release_date": date_posted if date_posted else Constants.YESTERDAY,
                    "location": location,
                    "skill": skills,
                    "company_url": company_url,
                    "scraper": "RemotePython",
                }
            )

            all_jobs.append(record)

        except Exception as e:
            print(f"⚠️ Error parsing job: {e}")
            continue

    driver.quit()

    print(f"✅ Scraping complete! Found {len(all_jobs)} recent RemotePython jobs.\n")

    if all_jobs:
        response = save_jobs(all_jobs=all_jobs)
        return response


options, driver = get_driver()
remotepython_jobs(options, driver)
