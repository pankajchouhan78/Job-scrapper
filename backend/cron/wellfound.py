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


def wellfound_jobs():
    print("🚀 Starting Wellfound scraper...")

    # Use the get_driver helper function
    options, driver = get_driver()

    start_url = "https://wellfound.com/role/r/software-engineer"
    driver.get(start_url)
    time.sleep(20)

    data_list = []
    page = 1

    recent_days = [
        "a day ago",
        "1 day ago",
        "2 days ago",
        "3 days ago",
        "4 days ago",
        "5 days ago",
        "6 days ago",
        "7 days ago",
    ]

    while True:
        print(f"📄 Scraping page {page}...")
        time.sleep(5)
        html_content = driver.page_source
        soup = BeautifulSoup(html_content, "html.parser")

        job_cards = soup.find_all("div", {"class": "styles__JobCardWrapper-sc"})

        if not job_cards:
            print("⚠️ No job cards found on this page.")
            break

        for job in job_cards:
            dic = {
                "company_name": "",
                "job_title": "",
                "apply_url": "",
                "release_date": "",
                "skill": "Django",
                "location": "",
                "image": "",
                "scraper": "Wellfound",
                "company_url": "",
            }
            try:
                # Job URL and title
                a_tag = job.find("a", {"class": "styles__JobCardLink-sc"})
                if not a_tag:
                    continue
                apply_url = "https://wellfound.com" + a_tag["href"]
                title = a_tag.get_text(strip=True)

                # Company Name
                company_tag = job.find("span", {"class": "styles__CompanyName-sc"})
                company_name = company_tag.get_text(strip=True) if company_tag else "Unknown"

                # Location
                location_tag = job.find("span", {"class": "styles__Location-sc"})
                location = location_tag.get_text(strip=True) if location_tag else "Remote"

                # Posted date
                date_tag = job.find("span", {"class": "styles__TimePosted-sc"})
                date_posted = date_tag.get_text(strip=True) if date_tag else "Unknown"

                if date_posted not in recent_days and "hour" not in date_posted:
                    continue

                # Parse the date and extract skills
                formatted_date = parse_relative_date(date_posted)
                skills = get_skills(title, "")

                dic.update(
                    {
                        "company_name": company_name,
                        "job_title": title,
                        "apply_url": apply_url,
                        "release_date": formatted_date,
                        "location": location,
                        "skill": skills,
                    }
                )

                data_list.append(dic)

            except Exception as e:
                print(f"⚠️ Skipped a job due to error: {e}")

        # Try to click "Next page"
        try:
            next_button = driver.find_element("css selector", "button[aria-label='Next page']")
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

    print(f"✅ Scraping complete! Found {len(data_list)} recent jobs.\n")

    if data_list:
        # Save jobs to API
        response = save_jobs(all_jobs=data_list)
        print(f"📤 Save response: {response}")
    else:
        print("⚠️ No jobs to save.")

    # Also print the data for debugging
    json_data = json.dumps(data_list, indent=2, ensure_ascii=False)
    print(json_data)


if __name__ == "__main__":
    wellfound_jobs()


# Facing access related issues
