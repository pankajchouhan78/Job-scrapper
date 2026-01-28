import os
import sys
import time

import requests
from bs4 import BeautifulSoup
try:
    # googletrans==4.0.0rc1 breaks on Python 3.13 (dependency chain imports removed stdlib 'cgi')
    from googletrans import Translator  # type: ignore
except Exception:  # pragma: no cover
    Translator = None
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# Add parent directory to path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from cron.cron_utils.constants import Constants
from cron.cron_utils import get_driver


def solidjobs(options=None, driver=None):
    """
    Scrape job listings from Solid Jobs website.
    Can be called standalone or with existing driver/options.
    """
    # If no driver provided, create one
    close_driver = False
    if driver is None:
        close_driver = True
        # Use shared driver factory (keeps UC/webdriver_manager/Selenium Manager fallbacks consistent)
        print("🚀 Starting Solid Jobs scraper...")
        print("📥 Setting up ChromeDriver...")
        driver = get_driver(
            headless=True,
            return_options=False,
            prefer_webdriver_manager=True,
            extra_args=["--lang=en"],
        )
        print("✅ ChromeDriver ready!")
    url = "https://solid.jobs/offers/it;subcategories=Python"
    print(f"🌐 Fetching URL: {url}")
    driver.get(url)

    # Wait for page to load - increase wait time for Angular app
    print("⏳ Waiting for page to load...")
    time.sleep(10)

    html_content = driver.page_source

    # Save HTML for debugging
    debug_file = os.path.join(current_dir, "solid_jobs_debug.html")
    with open(debug_file, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"💾 Saved HTML to {debug_file} for debugging")

    translator = None
    if Translator is not None:
        try:
            translator = Translator(service_urls=["translate.google.com"])
        except Exception:
            translator = None

    applly_url = "https://solid.jobs"
    soup = BeautifulSoup(html_content, "html5lib")
    data = soup.find_all("offer-list-item", attrs={"class": "ng-star-inserted"})
    print(f"🔍 Found {len(data)} job listings with selector 'offer-list-item'")

    # Try alternative selectors if first one doesn't work
    if len(data) == 0:
        print("🔄 Trying alternative selectors...")
        data = soup.find_all("div", attrs={"class": "offer-item"})
        print(f"🔍 Found {len(data)} job listings with selector 'div.offer-item'")

    if len(data) == 0:
        data = soup.find_all("article")
        print(f"🔍 Found {len(data)} job listings with selector 'article'")
    apply_urls = ""
    data_list = []
    for i in data:
        dic = {
            "company_name": "",
            "job_title": "",
            "apply_url": "",
            "release_date": "",
            "skill": "",
            "location": "",
            "image": "",
            "scraper": "Solid Jobs",
            "company_url": "",
        }
        try:
            apply_urls = (
                applly_url
                + i.find("a", attrs={"class": "color-dark-grey color-blue-onhover"})["href"]
            )
            if True:
                company1 = i.find(
                    "a", attrs={"class": "mat-tooltip-trigger mr-1 color-blue-onhover"}
                ).text.strip()
                company = (
                    translator.translate(company1, src="pl", dest="en").text
                    if translator
                    else company1
                )

                title1 = i.find(
                    "a", attrs={"class": "color-dark-grey color-blue-onhover"}
                ).text.strip()
                title = (
                    translator.translate(title1, src="pl", dest="en").text
                    if translator
                    else title1
                )
                skill = ""
                for j in i.find("div", attrs={"class": "display-first"}).find_all(
                    "solidjobs-skill-display"
                ):
                    skill += j.find("a").text.strip() + "," + " "
                try:
                    image = i.find("img")["src"]
                    dic["image"] = image
                except:
                    pass
                try:
                    location = i.find(
                        "span", attrs={"class": "mat-tooltip-trigger ng-star-inserted"}
                    ).text.strip()
                    translated_content = (
                        translator.translate(location, src="pl", dest="en").text
                        if translator
                        else location
                    )
                    dic["location"] = translated_content
                except:
                    pass
                dic["company_name"] = company
                dic["job_title"] = title
                dic["apply_url"] = apply_urls
                dic["skill"] = skill
                data_list.append(dic)
        except Exception as e:
            print(f"⚠️ Error processing job: {e}")

    # Close driver only if we created it
    if close_driver:
        try:
            driver.quit()
        except Exception:
            try:
                driver.close()
            except Exception:
                pass

    import json

    if data_list:
        json_data = json.dumps(data_list)
        headers = Constants.HEADERS
        # Use local API for development
        api_url = Constants.JOB_POST_API_LOCAL
        try:
            response = requests.post(api_url, data=json_data, headers=headers)
            print(f"✅ Posted {len(data_list)} jobs to {api_url}")
            print(f"📊 Response status: {response.status_code}")
        except Exception as e:
            print(f"❌ Error posting jobs: {e}")
    else:
        print("⚠️ No jobs found to post")

    return data_list


# Run standalone if executed directly
if __name__ == "__main__":
    solidjobs()
