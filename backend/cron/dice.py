import json
import os
import sys
import time
from datetime import datetime
from typing import Dict, List

import django
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


def setup_django():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.dirname(current_dir)
    sys.path.append(backend_dir)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.settings")
    django.setup()


class DiceJobScraper:

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.base_url = "https://www.dice.com"
        self.driver = None
        self.scrapper_model = None
        self.cron_record = None

    def setup_driver(self):
        options = webdriver.ChromeOptions()
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

    def setup_django_models(self):
        setup_django()
        from jobs.models import Cron, Scrapper

        self.scrapper_model, _ = Scrapper.objects.get_or_create(name="Dice")
        self.cron_record = Cron.objects.create(name="Dice", data={})
        print(f"✅ Created Cron record: {self.cron_record.id}")

    def scrape(self, query: str = "python", location: str = "remote", days: int = 7) -> Dict:
        try:
            self.setup_django_models()
            self.setup_driver()

            # Build URL
            filters_posted = "SEVEN" if days <= 7 else "THIRTY"
            is_remote = "true" if location.lower() == "remote" else "false"
            url = f"{self.base_url}/jobs?q={query}&countryCode=US&radius=30&radiusUnit=mi&page=1&pageSize=20&filters.postedDate={filters_posted}&filters.isRemote={is_remote}&language=en&eid=S2Q_"

            print(f"🌐 Navigating to: {url}")
            self.driver.get(url)

            print("⏳ Waiting for JavaScript to load...")
            time.sleep(10)

            html_content = self.driver.page_source
            self.driver.quit()

            # Check for blocking
            if "cloudflare" in html_content.lower() or "access denied" in html_content.lower():
                print("🚫 Dice is blocking automated access")
                self.cron_record.data = {"status": "blocked", "message": "Dice is blocking"}
                self.cron_record.is_completed = True
                self.cron_record.save()
                return {
                    "success": False,
                    "message": "Dice is blocking automated access",
                    "jobs_found": 0,
                    "jobs_saved": 0,
                }

            # Extract JSON data from Next.js page
            print("📊 Extracting JSON data from page...")

            # Find the JSON array containing job data (it's escaped in the HTML)
            start_marker = '\\"data\\":['
            start_idx = html_content.find(start_marker)

            if start_idx == -1:
                print("❌ Could not find JSON data marker in page")
                self.cron_record.data = {"status": "error", "message": "No JSON data found"}
                self.cron_record.is_completed = True
                self.cron_record.save()
                return {
                    "success": False,
                    "message": "Could not find JSON data in page",
                    "jobs_found": 0,
                    "jobs_saved": 0,
                }

            # Find the matching closing bracket
            bracket_count = 0
            json_start = start_idx + len('\\"data\\":')
            i = json_start

            while i < len(html_content):
                if html_content[i] == "[":
                    bracket_count += 1
                elif html_content[i] == "]":
                    bracket_count -= 1
                    if bracket_count == 0:
                        json_end = i + 1
                        break
                i += 1
            else:
                print("❌ Could not find end of JSON array")
                self.cron_record.data = {"status": "error", "message": "Invalid JSON structure"}
                self.cron_record.is_completed = True
                self.cron_record.save()
                return {
                    "success": False,
                    "message": "Could not parse JSON array",
                    "jobs_found": 0,
                    "jobs_saved": 0,
                }

            # Extract and unescape the JSON string
            json_str = html_content[json_start:json_end]
            json_str = json_str.replace('\\"', '"').replace("\\\\", "\\")

            jobs_data = json.loads(json_str)

            if not jobs_data or not isinstance(jobs_data, list):
                print("❌ Could not parse jobs data from JSON")
                self.cron_record.data = {"status": "error", "message": "Invalid jobs data"}
                self.cron_record.is_completed = True
                self.cron_record.save()
                return {
                    "success": False,
                    "message": "Invalid jobs data format",
                    "jobs_found": 0,
                    "jobs_saved": 0,
                }

            print(f"✅ Found {len(jobs_data)} jobs in JSON")

            # Parse jobs
            from jobs.models import Job

            jobs_saved = 0

            for job in jobs_data:
                try:
                    # Parse posted date
                    posted_date = job.get("postedDate", "")
                    if posted_date:
                        date_obj = datetime.fromisoformat(posted_date.replace("Z", "+00:00"))
                        days_ago = (datetime.now(date_obj.tzinfo) - date_obj).days
                        if days_ago == 0:
                            release_date = "Posted today"
                        elif days_ago == 1:
                            release_date = "Posted 1 day ago"
                        else:
                            release_date = f"Posted {days_ago} days ago"
                    else:
                        release_date = "Unknown"

                    # Extract location
                    job_location = job.get("jobLocation", {})
                    if isinstance(job_location, dict):
                        location_str = job_location.get("displayName", "")
                    else:
                        location_str = ""

                    # Build apply URL
                    details_url = job.get("detailsPageUrl", "")
                    if details_url.startswith("http"):
                        apply_url = details_url
                    else:
                        apply_url = self.base_url + details_url

                    # Check if job already exists
                    if Job.objects.filter(apply_url=apply_url).exists():
                        continue

                    # Create job
                    Job.objects.create(
                        company_name=job.get("companyName", ""),
                        job_title=job.get("title", ""),
                        apply_url=apply_url,
                        release_date=release_date,
                        location=location_str,
                        company_logo=job.get("companyLogoUrl", ""),
                        scrapper=self.scrapper_model,
                        company_url="",
                        skill="",
                    )
                    jobs_saved += 1

                except Exception as e:
                    print(f"⚠️  Error saving job: {e}")
                    continue

            print(f"✅ Saved {jobs_saved} new jobs to database")

            self.cron_record.data = {
                "status": "success",
                "jobs_found": len(jobs_data),
                "jobs_saved": jobs_saved,
                "query": query,
                "location": location,
            }
            self.cron_record.is_completed = True
            self.cron_record.save()

            return {
                "success": True,
                "message": f"Successfully scraped {jobs_saved} jobs",
                "jobs_found": len(jobs_data),
                "jobs_saved": jobs_saved,
            }

        except json.JSONDecodeError as e:
            print(f"❌ JSON decode error: {e}")
            if self.cron_record:
                self.cron_record.data = {"status": "error", "message": f"JSON error: {str(e)}"}
                self.cron_record.is_completed = True
                self.cron_record.save()
            return {
                "success": False,
                "message": f"JSON parsing error: {str(e)}",
                "jobs_found": 0,
                "jobs_saved": 0,
            }
        except Exception as e:
            print(f"❌ Error: {e}")
            if self.cron_record:
                self.cron_record.data = {"status": "error", "message": str(e)}
                self.cron_record.is_completed = True
                self.cron_record.save()
            if self.driver:
                self.driver.quit()
            return {"success": False, "message": str(e), "jobs_found": 0, "jobs_saved": 0}


def scrape_dice_jobs(
    query: str = "python", location: str = "remote", days: int = 7, headless: bool = True
) -> Dict:
    scraper = DiceJobScraper(headless=headless)
    return scraper.scrape(query=query, location=location, days=days)


if __name__ == "__main__":
    result = scrape_dice_jobs()
    print("\n" + "=" * 70)
    print("Results")
    print("=" * 70)
    if result["success"]:
        print(f"✅ Success! Found: {result['jobs_found']}, Saved: {result['jobs_saved']}")
    else:
        print(f"❌ {result['message']}")
    print("=" * 70)
