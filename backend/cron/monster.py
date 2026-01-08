import json
import time

from bs4 import BeautifulSoup
from cron.cron_utils.constants import Constants, UrlConstants
from selenium import webdriver
from selenium.webdriver.chrome.service import Service


def monster_jobs():
    print("🚀 Starting Monster.com scraper (2025 structure)...")

    driver_location = r"C:\Tools\chromedriver\chromedriver-win64\chromedriver.exe"
    binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

    options = webdriver.ChromeOptions()
    # options.add_argument("--headless=new")  # Uncomment for headless mode
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.binary_location = binary_location

    service = Service(driver_location)
    driver = webdriver.Chrome(service=service, options=options)

    base_url = "https://www.monster.com"
    start_url = "https://www.monster.com/jobs/search?q=Python+Developer&where=Remote&page=1&recency=last+2+days&so=m.h.sh"
    driver.get(start_url)
    time.sleep(5)

    data_list = []
    page = 1

    while True:
        print(f"📄 Scraping page {page}...")
        time.sleep(5)
        soup = BeautifulSoup(driver.page_source, "html.parser")

        # ✅ Each job card
        job_cards = soup.select("section.card-content") or soup.select("div.summary")

        if not job_cards:
            print(
                "⚠️ No job cards found on this page. Monster may have changed layout or blocked scraping."
            )
            break

        for job in job_cards:
            try:
                dic = {
                    "company_name": "",
                    "job_title": "",
                    "apply_url": "",
                    "release_date": "",
                    "skill": "Python",
                    "location": "",
                    "salary": "",
                    "employment_type": "",
                    "image": "",
                    "scraper": "Monster",
                    "company_url": "",
                }

                # ✅ Job title and link
                title_tag = job.select_one("h2.title a, h2.card-title a")
                if not title_tag:
                    continue
                job_title = title_tag.get_text(strip=True)
                apply_url = title_tag["href"] if "href" in title_tag.attrs else base_url

                # ✅ Company name
                company_tag = job.select_one("div.company span.name, p.company a, p.company")
                company_name = company_tag.get_text(strip=True) if company_tag else "Unknown"

                # ✅ Location
                location_tag = job.select_one("div.location span.name, p.location")
                location = location_tag.get_text(strip=True) if location_tag else "Remote"

                # ✅ Date posted
                date_tag = job.select_one("time, p.meta time")
                date_posted = date_tag.get_text(strip=True) if date_tag else "Unknown"

                # ✅ Salary (if available)
                salary_tag = job.select_one("p.salary, div.salary")
                salary = salary_tag.get_text(strip=True) if salary_tag else None

                # ✅ Company logo
                img_tag = job.select_one("img")
                image_url = img_tag["src"] if img_tag and "src" in img_tag.attrs else ""

                dic.update(
                    {
                        "company_name": company_name,
                        "job_title": job_title,
                        "apply_url": apply_url,
                        "release_date": date_posted if date_posted else Constants.YESTERDAY,
                        "location": location,
                        "salary": salary,
                        "image": image_url,
                    }
                )

                data_list.append(dic)

            except Exception as e:
                print(f"⚠️ Skipped a job due to error: {e}")

        # ✅ Try to move to the next page
        try:
            next_button = driver.find_element(
                "css selector", "a[data-testid='pagination-next'], a.next"
            )
            if next_button and next_button.is_enabled():
                print("➡️ Moving to next page...")
                driver.execute_script("arguments[0].click();", next_button)
                page += 1
                time.sleep(5)
            else:
                print("🚫 No next page found or disabled.")
                break
        except Exception:
            print("🚫 Reached the last page or next button not clickable.")
            break

    driver.quit()

    print(f"✅ Scraping complete! Found {len(data_list)} jobs.\n")

    json_data = json.dumps(data_list, indent=2, ensure_ascii=False)
    print(json_data)

    with open("monster_jobs.json", "w", encoding="utf-8") as f:
        f.write(json_data)
    print("💾 Saved to monster_jobs.json")


# if __name__ == "__main__":
#     monster_jobs()


# Facing access related issues
