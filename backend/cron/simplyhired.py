import copy
import json
import random
import time

import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from cron.cron_utils.constants import Constants, UrlConstants
from cron.cron_utils.get_release_date_and_skills import (
    get_driver,
    get_skills,
    handle_recaptcha,
    parse_relative_date,
    save_jobs,
)

all_jobs = []


def parse_simplyhired_job_detail(driver, job_url):
    """
    Extract detailed job information from a SimplyHired job page.
    """
    driver.get(job_url)
    time.sleep(2)
    soup = BeautifulSoup(driver.page_source, "html5lib")

    record = copy.deepcopy(Constants.RECORD)

    try:
        title_tag = soup.find("h1", class_="chakra-heading css-yvgnf2")
        if title_tag:
            job_title = title_tag.get_text(strip=True)

        company_div = soup.find("span", {"data-testid": "viewJobCompanyName"})
        if company_div:
            company_name = company_div.get_text(strip=True)

        date_div = soup.find("span", {"data-testid": "viewJobBodyJobPostingTimestamp"})
        if date_div:
            release_date = date_div.get_text(strip=True)
            date_posted = parse_relative_date(release_date)

        location_div = soup.find("span", {"data-testid": "viewJobCompanyLocation"})
        if location_div:
            location = location_div.get_text(strip=True)

        apply_button = soup.find("a", class_="chakra-button css-24yw96")
        if apply_button:
            apply_url = apply_button["href"]

        skills_tags = soup.find_all("span", {"data-testid": "viewJobQualificationItem"})
        skills = get_skills(job_title, ", ".join([s.get_text(strip=True) for s in skills_tags]))

        record.update(
            {
                "company_name": company_name,
                "job_title": job_title,
                "apply_url": UrlConstants.SIMPLYHIRED_BASE_URL + apply_url,
                "release_date": date_posted if date_posted else Constants.YESTERDAY,
                "skill": skills,
                "location": location,
                "scraper": "Simply Hired",
            }
        )

        all_jobs.append(record)

    except Exception as e:
        print(f"⚠️ Error parsing job detail: {e}")


def simplyhired_jobs(options, driver):
    """
    Scrape SimplyHired for recent jobs.
    """
    print("🚀 Starting SimplyHired scraper...")

    options.binary_location = Constants.BINARY_LOCATION
    start_url = UrlConstants.SIMPLYHIRED_BASE_URL + UrlConstants.SIMPLYHIRED_FILTER

    driver.get(start_url)
    time.sleep(5)

    handle_recaptcha(driver)  # in case of any CAPTCHA

    page = 1

    # while True:
    while page < 2:
        print(f"🕸️ Scraping page {page}...")
        soup = BeautifulSoup(driver.page_source, "html5lib")
        job_section = soup.find("div", class_="css-12595yo")

        if not job_section:
            print("⚠️ No job section found. Ending scraping.")
            break

        jobs = job_section.find_all("li", class_="css-0")
        if not jobs:
            print("⚠️ No jobs found on this page. Ending scraping.")
            break

        for job in jobs:
            try:
                title_tag = job.find("h2", class_="chakra-text css-8rdtm5")
                if title_tag and title_tag.a:
                    job_url = UrlConstants.SIMPLYHIRED_BASE_URL + title_tag.a["href"]
                    parse_simplyhired_job_detail(driver, job_url)

            except Exception as e:
                print(f"⚠️ Skipped a job due to error: {e}")

        # Check for next page
        pagination_div = soup.find("div", class_="pagenav")
        next_button = pagination_div.find("a", class_="number nextp") if pagination_div else None

        if next_button and next_button.get("href"):
            next_url = UrlConstants.SIMPLYHIRED_BASE_URL + next_button["href"]
            print(f"➡️ Moving to next page: {next_url}")
            driver.get(next_url)
            time.sleep(3)
            page += 1
        else:
            print("✅ Last page reached. Scraping complete.")
            break

    driver.quit()

    print(f"✅ Total jobs scraped: {len(all_jobs)}")

    if all_jobs:
        response = save_jobs(all_jobs=all_jobs)
        return response


options, driver = get_driver()
simplyhired_jobs(options, driver)
