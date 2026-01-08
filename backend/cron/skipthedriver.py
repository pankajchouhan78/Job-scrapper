import copy
import json
import time
from datetime import datetime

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
from selenium.webdriver.chrome.service import Service


def fetch_other_detail(options, driver, apply_url):
    options.binary_location = Constants.BINARY_LOCATION
    driver.get(apply_url)
    time.sleep(1)
    internal_html_content = driver.page_source
    soup = BeautifulSoup(internal_html_content, "html5lib")

    record = copy.deepcopy(Constants.RECORD)

    try:
        data = soup.find("article")
        if not data:
            return record

        title_tag = data.find("h1", class_="post-title entry-title")
        if title_tag:
            job_title = title_tag.get_text(strip=True)

        company_div = data.find("div", class_="custom_fields_company_name_display")
        if company_div:
            company_text = company_div.get_text(separator=" ", strip=True)
            company_name = company_text.split("-")[0].strip()

            link_tag = company_div.find("a", href=True)
            if link_tag:
                company_url = link_tag["href"]

        date_div = data.find("div", class_="custom_fields_job_date_display")
        if date_div:
            release_date = date_div.get_text(strip=True)
            # date_posted = datetime.strptime(release_date, "%B %d, %Y").strftime("%Y-%m-%d")
            if release_date not in Constants.POSIBLE_POSTED_DATES and "hour" not in release_date:
                date_posted = format_date_to_ymd(release_date)
            else:
                date_posted = parse_relative_date(release_date)

        location_div = data.find("div", class_="custom_fields_job_location_display")
        if location_div:
            location = location_div.get_text(strip=True)

        apply_button = data.find("div", class_="apply_to_position_div")
        if apply_button and apply_button.a:
            apply_url = apply_button.a["href"]

        text_block = data.get_text(" ", strip=True).lower()
        skills = get_skills(job_title, text_block)

        record.update(
            {
                "company_name": company_name,
                "job_title": job_title,
                "apply_url": apply_url,
                "release_date": date_posted if date_posted else Constants.YESTERDAY,
                "skill": skills,
                "location": location,
                "scraper": "Skip The Driver",
                "company_url": company_url,
                "image": "",
            }
        )

        return record

    except Exception as e:
        print(f"Error parsing details: {e}")
        return record


def skipthedriver(options, driver):

    options.binary_location = Constants.BINARY_LOCATION

    start_url = UrlConstants.SKIPTHEDRIVER_BASE_URL + UrlConstants.SKIPTHEDRIVER_FILTER

    driver.get(start_url)
    time.sleep(2)

    all_jobs = []
    page = 1

    # while True:
    while page < 2:
        print(f"🕸️ Scraping page {page}...")

        html_content = driver.page_source
        soup = BeautifulSoup(html_content, "html5lib")
        job_section = soup.find("div", attrs={"id": "loops-wrapper"})

        if not job_section:
            print("No job section found, stopping.")
            break

        jobs = job_section.find_all("article")
        if not jobs:
            print("No jobs found on this page, stopping.")
            break

        # ✅ Scrape all jobs on the current page
        for row in jobs:
            try:
                title_tag = row.find("h2", class_="post-title entry-title")
                if title_tag and title_tag.a:
                    apply_url = title_tag.a["href"]
                    detail_data = fetch_other_detail(options, driver, apply_url)
                    if detail_data:
                        all_jobs.append(detail_data)
            except Exception as e:
                print(f"Error parsing job: {e}")

        # ✅ After scraping, check for a "Next" link
        pagination_div = soup.find("div", class_="pagenav")
        next_button = None
        if pagination_div:
            next_button = pagination_div.find("a", class_="number nextp")
            if not next_button:
                next_button = pagination_div.find("a", class_="number next")

        if next_button and next_button.get("href"):
            next_url = next_button["href"]
            print(f"➡️ Moving to next page: {next_url}")
            driver.get(next_url)
            time.sleep(2)
            page += 1
        else:
            print("✅ Last page reached — scraping complete.")
            break

    driver.close()

    print("✅ Scraping complete! Found", len(all_jobs), "jobs.")

    if all_jobs:
        response = save_jobs(all_jobs=all_jobs)
        return response


options, driver = get_driver()
skipthedriver(options, driver)
