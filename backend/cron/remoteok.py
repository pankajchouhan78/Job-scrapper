import copy
import json
import time

from bs4 import BeautifulSoup
from cron.cron_utils.constants import Constants, UrlConstants
from cron.cron_utils.get_release_date_and_skills import (
    get_driver,
    get_skills,
    parse_relative_date,
    save_jobs,
)
from selenium import webdriver
from selenium.webdriver.chrome.service import Service


def remoteok_jobs(options, driver):
    print("🚀 Starting RemoteOK scraper (2025 structure)...")

    options.binary_location = Constants.BINARY_LOCATION

    start_url = UrlConstants.REMOTEOK_BASE_URL + UrlConstants.REMOTEOK_FILTER

    driver.get(start_url)
    time.sleep(5)

    all_jobs = []
    page = 1

    recent_days = [
        "Just posted",
        "1 day ago",
        "2 days ago",
        "3 days ago",
        "4 days ago",
        "5 days ago",
        "Today",
        "Yesterday",
    ]

    print(f"📄 Scraping page {page}...")
    soup = BeautifulSoup(driver.page_source, "html.parser")

    # ✅ Each job post is inside a <tr class="job"> tag
    job_cards = soup.select("tr.job")

    if not job_cards:
        print(
            "⚠️ No job cards found! RemoteOK may have changed its structure or requires scrolling."
        )
    else:
        print(f"✅ Found {len(job_cards)} jobs on this page.")

    for job in job_cards:
        try:
            record = copy.deepcopy(Constants.RECORD)

            # ✅ Job title and link
            title_tag = job.select_one("td.position a.preventLink h2")
            if not title_tag:
                continue
            job_title = title_tag.get_text(strip=True)

            apply_tag = job.select_one("td.position a.preventLink")
            apply_url = (
                UrlConstants.REMOTEOK_BASE_URL + apply_tag["href"]
                if apply_tag and "href" in apply_tag.attrs
                else UrlConstants.REMOTEOK_BASE_URL
            )

            # ✅ Company name
            company_tag = job.select_one("td.company h3")
            company_name = company_tag.get_text(strip=True) if company_tag else "Unknown"

            # ✅ Location
            location_tag = job.select_one("div.location")
            location = location_tag.get_text(strip=True) if location_tag else "Worldwide"

            # ✅ Description (from JSON-LD script tag)
            description_tag = job.select_one('script[type="application/ld+json"]')
            if description_tag:
                try:
                    job_json = json.loads(description_tag.string.strip())
                    description = job_json.get("description", "").strip()
                except json.JSONDecodeError:
                    description = ""
            else:
                description = ""

            # ✅ Date posted
            date_tag = job.select_one("time")
            date_posted = date_tag.get_text(strip=True) if date_tag else "Unknown"
            if date_posted not in recent_days and "hour" not in date_posted.lower():
                # continue
                pass

            date_posted = parse_relative_date(date_posted)

            # ✅ Employment type (sometimes in tags)
            tags = [tag.get_text(strip=True) for tag in job.select("div.tags a")]
            emp_type = next(
                (t for t in tags if "Full-Time" in t or "Part-Time" in t or "Contract" in t), None
            )

            skills = get_skills(job_title, description)

            record.update(
                {
                    "company_name": company_name,
                    "job_title": job_title,
                    "apply_url": apply_url,
                    "release_date": date_posted if date_posted else Constants.YESTERDAY,
                    "skill": skills,
                    "location": location,
                    "scraper": "RemoteOK",
                    "salary": "",
                    "employment_type": emp_type,
                }
            )

            all_jobs.append(record)

        except Exception as e:
            print(f"⚠️ Skipped a job due to error: {e}")

    driver.quit()

    print(f"✅ Scraping complete! Found {len(all_jobs)} recent jobs.\n")

    if all_jobs:
        response = save_jobs(all_jobs=all_jobs)
        return response


options, driver = get_driver()
remoteok_jobs(options, driver)
