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


def ziprecruiter_jobs(options, driver):
    print("🚀 Starting ZipRecruiter scraper (2025 structure)...")

    options.binary_location = Constants.BINARY_LOCATION

    start_url = UrlConstants.ZIPRECRUITER_BASE_URL + UrlConstants.ZIPRECRUITER_FILTER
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
    ]

    # while True:
    while page < 2:
        print(f"📄 Scraping page {page}...")
        time.sleep(5)

        soup = BeautifulSoup(driver.page_source, "html.parser")

        job_cards = soup.select("article[id^='job-card-']")
        if not job_cards:
            print("⚠️ No job cards found on this page.")
            break

        for job in job_cards:
            try:
                record = copy.deepcopy(Constants.RECORD)
                # ✅ Job title
                title_tag = job.select_one("h2.text-header-sm")
                if not title_tag:
                    continue
                job_title = title_tag.get_text(strip=True)

                # ✅ Company
                company_tag = job.select_one("a[data-testid='job-card-company']")
                company_name = company_tag.get_text(strip=True) if company_tag else "Unknown"

                # ✅ Location
                location_tag = job.select_one("a[data-testid='job-card-location']")
                location = location_tag.get_text(strip=True) if location_tag else "Remote"

                # ✅ Employment type (full-time, etc.)
                emp_type_tag = job.find(
                    "p",
                    string=lambda s: s
                    and any(t in s for t in ["Full-time", "Part-time", "Contractor"]),
                )
                emp_type = emp_type_tag.get_text(strip=True) if emp_type_tag else None

                description = ""
                # ✅ Try JSON-LD
                script_tag = job.select_one('script[type="application/ld+json"]')
                if script_tag:
                    try:
                        data = json.loads(script_tag.string.strip())
                        description = data.get("description", "").strip()
                    except json.JSONDecodeError:
                        description = None

                # ✅ Fallback — some ZipRecruiter cards include a visible short summary
                if not description:
                    desc_tag = job.find("p", class_="text-body-md")
                    if desc_tag:
                        description = desc_tag.get_text(" ", strip=True)

                # ✅ Date posted
                date_tag = job.find("time")
                date_posted = date_tag.get_text(strip=True) if date_tag else "Unknown"
                if date_posted not in recent_days and "hour" not in date_posted.lower():
                    # continue
                    pass

                date_posted = parse_relative_date(date_posted)
                skills = get_skills(job_title, description)

                record.update(
                    {
                        "company_name": company_name,
                        "job_title": job_title,
                        "apply_url": UrlConstants.ZIPRECRUITER_BASE_URL,  # Facing URL related issue login required tpo get the apply_url
                        "release_date": date_posted if date_posted else Constants.YESTERDAY,
                        "skill": skills,
                        "location": location,
                        "salary": "",
                        "scraper": "ZipRecruiter",
                        "employment_type": emp_type,
                        "image": "",
                    }
                )

                all_jobs.append(record)

            except Exception as e:
                print(f"⚠️ Skipped a job due to error: {e}")

        # ✅ Next Page
        try:
            # Look for button whose title is "Page: {next_page}"
            next_page_title = f"Page: {page + 1}"
            next_button = driver.find_element("xpath", f"//button[@title='{next_page_title}']")

            if next_button.is_enabled():
                print(f"➡️ Moving to {next_page_title} ...")
                driver.execute_script("arguments[0].click();", next_button)
                page += 1
                time.sleep(5)
            else:
                print("🚫 Next page button is disabled.")
                break

        except Exception:
            print("🚫 Reached the last page or next button not clickable.")
            break

    driver.quit()

    print(all_jobs)  # Need to be removed

    print(f"✅ Scraping complete! Found {len(all_jobs)} recent jobs.\n")

    if all_jobs:
        response = save_jobs(all_jobs=all_jobs)
        return response


if __name__ == "__main__":
    options, driver = get_driver()
    ziprecruiter_jobs(options, driver)
