import os
import sys
import time
from datetime import datetime
from typing import Dict, List

import django
import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


def setup_django():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.dirname(current_dir)
    sys.path.append(backend_dir)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.settings")
    django.setup()


class GlassdoorJobScraper:
    def __init__(self, headless: bool = True, credentials_file: str = None):
        self.headless = headless
        self.base_url = "https://www.glassdoor.co.in"
        self.driver = None
        self.scrapper_model = None
        self.cron_record = None
        if credentials_file is None:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            credentials_file = os.path.join(current_dir, "python-jobs-387510-6cdc092003a3.json")
        self.credentials_file = credentials_file

    def setup_driver(self):
        options = webdriver.ChromeOptions()
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        print("✅ Chrome driver initialized")

    def get_existing_urls_from_sheets(self) -> List[str]:
        try:
            if not os.path.exists(self.credentials_file):
                print(f"⚠️  Google credentials not found")
                return []

            import gspread as gs

            gc = gs.service_account(filename=self.credentials_file)
            sh = gc.open_by_url(
                "https://docs.google.com/spreadsheets/d/1aQhRn1Ju_5Cwi_YWG5TnjUGemUiKkdq1-HIVqDTKSX8/edit#gid=0"
            )
            ws = sh.worksheet("Sheet1")
            df = pd.DataFrame(ws.get_all_records())
            return df["APPLY URL"].tolist() if "APPLY URL" in df.columns else []
        except Exception as e:
            print(f"⚠️  Could not fetch existing URLs: {str(e)}")
            return []

    def save_to_google_sheets(self, jobs_data: Dict):
        try:
            if not os.path.exists(self.credentials_file):
                return

            from google.oauth2 import service_account
            from googleapiclient.discovery import build

            SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_file, scopes=SCOPES
            )
            spreadsheet_service = build("sheets", "v4", credentials=credentials)
            spreadsheet_id = "1aQhRn1Ju_5Cwi_YWG5TnjUGemUiKkdq1-HIVqDTKSX8"

            df = pd.DataFrame(jobs_data)
            body = {"values": df.values.tolist()}
            spreadsheet_service.spreadsheets().values().append(
                spreadsheetId=spreadsheet_id,
                body=body,
                valueInputOption="USER_ENTERED",
                range="sheet1",
            ).execute()
            print("✅ Saved to Google Sheets")
        except Exception as e:
            print(f"⚠️  Could not save to Google Sheets: {str(e)}")

    def scrape(self, query: str = "python", location: str = "remote") -> Dict:
        from jobs.models import Cron, Job, Scrapper

        try:
            self.scrapper_model, _ = Scrapper.objects.get_or_create(name="glassdoor")
            self.cron_record = Cron.objects.create(name="Glassdoor Scraper", data={})
            print(f"✅ Created Cron record: {self.cron_record.id}")

            print("🔧 Initializing Chrome driver...")
            self.setup_driver()

            search_url = (
                f"{self.base_url}/Job/{location}-{query}-jobs-SRCH_IL.0,6_IS12563_KO7,24.htm"
            )
            print(f"🌐 Navigating to: {search_url}")
            self.driver.get(search_url)
            time.sleep(5)

            html_content = self.driver.page_source
            soup = BeautifulSoup(html_content, "html5lib")

            existing_urls = self.get_existing_urls_from_sheets()
            recent_dates = [
                "1d",
                "2d",
                "3d",
                "1 day ago",
                "2 days ago",
                "3 days ago",
                "4 days ago",
                "5 days",
            ]

            jobs_found = 0
            jobs_saved = 0
            jobs_data = {
                "company_name": [],
                "job_title": [],
                "apply_url": [],
                "release_date": [],
                "scrapper": [],
                "scraper_date": [],
                "location": [],
            }
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            try:
                article = soup.find("article", attrs={"class": "p-0 css-1ez0wsz exy0tjh1"})
                if not article:
                    print("🚫 Glassdoor is blocking automated access")
                    return {
                        "success": False,
                        "message": "Glassdoor is blocking",
                        "jobs_found": 0,
                        "jobs_saved": 0,
                        "error": "BLOCKED",
                    }

                job_listings = article.ul.find_all("li")
                print(f"📊 Found {len(job_listings)} job listings")

                for listing in job_listings:
                    jobs_found += 1
                    try:
                        apply_link = listing.find("a")["href"]
                        apply_url = self.base_url + apply_link

                        if apply_url in existing_urls:
                            continue

                        try:
                            date = listing.find(
                                "div", attrs={"class": "d-flex align-items-end pl-std css-1vfumx3"}
                            ).text.strip()
                        except:
                            try:
                                date = listing.find(
                                    "div",
                                    attrs={"class": "d-flex align-items-end ml-xsm listing-age"},
                                ).text.strip()
                            except:
                                date = "Unknown"

                        if (
                            date not in recent_dates
                            and any(chr.isdigit() for chr in date)
                            and "h" not in date
                        ):
                            continue

                        try:
                            company = listing.find(
                                "a", attrs={"class": "css-l2wjgv e1n63ojh0 jobLink"}
                            ).text.strip()
                        except:
                            try:
                                company = listing.find(
                                    "div", attrs={"class": "ml-xsm job-search-1bgdn7m"}
                                ).text.strip()
                            except:
                                company = "Unknown"

                        try:
                            title = listing.find(
                                "div", attrs={"class": "job-title mt-xsm"}
                            ).text.strip()
                        except:
                            try:
                                title = listing.find(
                                    "a", attrs={"class": "jobLink css-1rd3saf eigr9kq2"}
                                ).text.strip()
                            except:
                                title = "Unknown"

                        Job.objects.create(
                            company_name=company,
                            job_title=title,
                            apply_url=apply_url,
                            release_date=datetime.now().date(),
                            scrapper=self.scrapper_model,
                            location=location,
                        )
                        jobs_saved += 1
                        print(f"✅ Saved: {title} at {company}")

                        jobs_data["company_name"].append(company)
                        jobs_data["job_title"].append(title)
                        jobs_data["apply_url"].append(apply_url)
                        jobs_data["release_date"].append(date)
                        jobs_data["scrapper"].append("glassdoor")
                        jobs_data["scraper_date"].append(now)
                        jobs_data["location"].append(location)

                    except Exception as e:
                        print(f"⚠️  Error parsing job: {str(e)}")
                        continue

                if jobs_saved > 0:
                    self.save_to_google_sheets(jobs_data)

            except Exception as e:
                print(f"❌ Error parsing page: {str(e)}")

            self.driver.quit()
            print("🔒 Browser closed")

            self.cron_record.data = {"jobs_found": jobs_found, "jobs_saved": jobs_saved}
            self.cron_record.is_completed = True
            self.cron_record.save()

            print(f"\n✅ Glassdoor scraping completed!")
            print(f"Jobs found: {jobs_found}")
            print(f"Jobs saved: {jobs_saved}")

            return {
                "success": True,
                "message": f"Successfully scraped {jobs_saved} jobs",
                "jobs_found": jobs_found,
                "jobs_saved": jobs_saved,
            }

        except Exception as e:
            print(f"❌ Error during scraping: {str(e)}")
            if self.driver:
                self.driver.quit()
            if self.cron_record:
                self.cron_record.data = {"error": str(e)}
                self.cron_record.is_completed = True
                self.cron_record.save()
            return {
                "success": False,
                "message": f"Error: {str(e)}",
                "jobs_found": 0,
                "jobs_saved": 0,
            }


def scrape_glassdoor_jobs(
    query: str = "python", location: str = "remote", headless: bool = True
) -> Dict:
    scraper = GlassdoorJobScraper(headless=headless)
    return scraper.scrape(query=query, location=location)


if __name__ == "__main__":
    setup_django()
    result = scrape_glassdoor_jobs(query="python", location="remote", headless=True)
    if result["success"]:
        print(f"✅ Jobs found: {result['jobs_found']}, saved: {result['jobs_saved']}")
    else:
        print(f"❌ Error: {result['message']}")
