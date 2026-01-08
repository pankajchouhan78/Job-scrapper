import copy
import json
import time

import requests
from bs4 import BeautifulSoup
from cron.cron_utils.constants import Constants, UrlConstants
from cron.cron_utils.get_release_date_and_skills import (
    get_driver,
    get_skills,
    handle_recaptcha,
    parse_relative_date,
    save_jobs,
)
from selenium import webdriver
from selenium.webdriver.chrome.service import Service


def careerjet_jobs(options, driver):
    print("🚀 Starting CareerJet scraper...")

    options.binary_location = Constants.BINARY_LOCATION

    start_url = UrlConstants.CAREERJET_BASE_URL + UrlConstants.CAREERJET_FILTER
    driver.get(start_url)
    time.sleep(5)

    handle_recaptcha(driver)

    all_jobs = []
    page = 1

    # while True:
    while page < 2:
        print(f"Scraping page {page}")
        time.sleep(5)
        html_content = driver.page_source
        soup = BeautifulSoup(html_content, "html5lib")

        jobs_section = soup.find("ul", class_="jobs")
        if not jobs_section:
            print("⚠️ No job section found on this page.")
            break

        job_cards = jobs_section.find_all("article", class_="job clicky")

        for job in job_cards:
            record = copy.deepcopy(Constants.RECORD)
            try:
                apply_url = UrlConstants.CAREERJET_BASE_URL + job.header.a["href"]
                job_title = job.header.a["title"]
                date_tag = job.find("span", class_="badge badge-r badge-s")
                if not date_tag:
                    date_tag = job.find("span", class_="badge badge-r badge-s badge-icon")
                date_posted = date_tag.get_text(strip=True) if date_tag else "Unknown"

                if date_posted not in Constants.POSIBLE_POSTED_DATES and "hour" not in date_posted:
                    continue

                date_posted = parse_relative_date(date_posted)
                company_tag = job.find("p", class_="company")
                company_name = company_tag.get_text(strip=True) if company_tag else "Unknown"

                location_tag = job.find("ul", class_="location")
                location = (
                    location_tag.li.get_text(strip=True)
                    if location_tag and location_tag.li
                    else "Remote"
                )

                # Extract job description text to infer skills
                desc_tag = job.find("div", class_="desc")
                desc_text = desc_tag.get_text(" ", strip=True).lower() if desc_tag else ""

                skills = get_skills(job_title, desc_text)

                record.update(
                    {
                        "company_name": company_name,
                        "job_title": job_title,
                        "apply_url": apply_url,
                        "release_date": date_posted if date_posted else Constants.YESTERDAY,
                        "skill": skills,
                        "location": location,
                        "scraper": "CareerJet",
                    }
                )
                all_jobs.append(record)

            except Exception as e:
                print(f"⚠️ Skipped a job due to error: {e}")

        # ✅ Try to click "Next page"
        try:
            next_button = driver.find_element("css selector", "button.next.btn")
            if next_button.is_enabled():
                print("➡️ Moving to next page...")
                driver.execute_script("arguments[0].click();", next_button)
                page += 1
                time.sleep(5)
            else:
                print("🚫 Next page button is disabled. Ending loop.")
                break
        except Exception:
            print("🚫 Reached the last page or next button not clickable.")
            break

    driver.quit()

    print(f"✅ Scraping complete! Found {len(all_jobs)} recent jobs.\n")

    if all_jobs:
        response = save_jobs(all_jobs=all_jobs)
        return response


if __name__ == "__main__":
    options, driver = get_driver()
    careerjet_jobs(options, driver)
