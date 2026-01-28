import json
import os
import random
import sys
import time
from datetime import datetime
from typing import Dict, List

import requests
from bs4 import BeautifulSoup

from cron.cron_utils import get_driver

# List of realistic user agents
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
]


def setup_django():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.dirname(current_dir)
    sys.path.append(backend_dir)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "jobscraper.settings")
    import django
    django.setup()


class GlassdoorJobScraper:
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.base_url = "https://www.glassdoor.com"  # Use .com instead of .co.in
        self.driver = None
        self.scrapper_model = None
        self.cron_record = None

    def setup_driver(self):
        """Initialize Chrome driver with undetected_chromedriver for anti-bot bypass"""
        try:
            # Try to use undetected_chromedriver first
            self.driver = get_driver(
                driver_type="uc",  # Use undetected_chromedriver
                headless=self.headless,
                return_options=False,
                user_agent=random.choice(USER_AGENTS),
                extra_args=[
                    "--disable-gpu",
                    "--window-size=1920,1080",
                    "--start-maximized",
                    "--disable-extensions",
                    "--disable-infobars",
                ],
                uc_use_subprocess=False,
            )
            print("✅ Chrome driver initialized (undetected mode)")
        except Exception as e:
            print(f"⚠️  UC driver failed, falling back to regular driver: {e}")
            self.driver = get_driver(
                headless=self.headless,
                return_options=False,
                prefer_webdriver_manager=True,
                user_agent=random.choice(USER_AGENTS),
            )
            print("✅ Chrome driver initialized (regular mode)")

    def random_delay(self, min_sec: float = 1.0, max_sec: float = 3.0):
        """Add random delay to mimic human behavior"""
        delay = random.uniform(min_sec, max_sec)
        time.sleep(delay)

    def scroll_page(self):
        """Scroll page to mimic human behavior"""
        try:
            # Scroll down slowly
            for _ in range(3):
                self.driver.execute_script("window.scrollBy(0, 300);")
                self.random_delay(0.5, 1.0)
            # Scroll back up a bit
            self.driver.execute_script("window.scrollBy(0, -200);")
            self.random_delay(0.5, 1.0)
        except Exception:
            pass

    def save_to_django(self, data_list: List[Dict]) -> int:
        """Save jobs to Django database via API"""
        if not data_list:
            print("⚠️  No jobs to save")
            return 0

        try:
            json_data = json.dumps(data_list)
            headers = {"Content-Type": "application/json"}

            try:
                from cron.cron_utils.constants import Constants
                api_url = getattr(
                    Constants, "JOB_POST_API_LOCAL", "http://127.0.0.1:8000/scraping/alljobs/"
                )
            except Exception:
                api_url = "http://127.0.0.1:8000/scraping/alljobs/"

            response = requests.post(api_url, data=json_data, headers=headers, timeout=30)

            if response.status_code in [200, 201]:
                result = response.json()
                jobs_created = result.get("jobs_created", len(data_list))
                print(f"✅ Saved {jobs_created} jobs to Django database")
                return jobs_created
            else:
                print(f"⚠️  API returned status {response.status_code}: {response.text}")
                return 0

        except requests.exceptions.RequestException as e:
            print(f"⚠️  Error saving to Django: {e}")
            return 0

    def wait_for_cloudflare(self, max_wait: int = 30) -> bool:
        """Wait for Cloudflare challenge to complete"""
        print("⏳ Waiting for Cloudflare challenge...")
        start_time = time.time()
        while time.time() - start_time < max_wait:
            title = self.driver.title.lower() if self.driver.title else ""
            if "just a moment" not in title and "checking" not in title:
                print("✅ Cloudflare challenge passed")
                return True
            time.sleep(2)
        print("⚠️  Cloudflare challenge timeout")
        return False

    def perform_search(self, query: str) -> bool:
        """Perform search using the search box like a human would"""
        from selenium.webdriver.common.by import By
        from selenium.webdriver.common.keys import Keys
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        try:
            # Try to find and use the search box
            search_selectors = [
                (By.ID, "searchBar-jobTitle"),
                (By.CSS_SELECTOR, "input[data-test='search-bar-keyword-input']"),
                (By.CSS_SELECTOR, "input[placeholder*='job title']"),
                (By.CSS_SELECTOR, "input[name='sc.keyword']"),
            ]

            search_box = None
            for by, selector in search_selectors:
                try:
                    search_box = WebDriverWait(self.driver, 5).until(
                        EC.presence_of_element_located((by, selector))
                    )
                    if search_box:
                        break
                except:
                    continue

            if not search_box:
                print("⚠️  Could not find search box")
                return False

            # Clear and type search query like a human
            search_box.clear()
            self.random_delay(0.5, 1)

            for char in query:
                search_box.send_keys(char)
                time.sleep(random.uniform(0.05, 0.15))

            self.random_delay(1, 2)
            search_box.send_keys(Keys.RETURN)
            print(f"✅ Submitted search for: {query}")
            return True

        except Exception as e:
            print(f"⚠️  Error performing search: {e}")
            return False

    def scrape(self, query: str = "python", location: str = "remote") -> Dict:
        try:
            print("🔧 Initializing Chrome driver...")
            self.setup_driver()

            # First visit the homepage
            print("📍 Visiting homepage first...")
            self.driver.get(self.base_url)

            # Wait for Cloudflare challenge
            if not self.wait_for_cloudflare(max_wait=60):
                print("🚫 Could not bypass Cloudflare protection")
                self.driver.quit()
                return {
                    "success": False,
                    "message": "Cloudflare protection active",
                    "jobs_found": 0,
                    "jobs_saved": 0,
                    "error": "CLOUDFLARE",
                }

            self.random_delay(3, 5)
            self.scroll_page()

            # Try to perform search using the search box
            print(f"🔍 Searching for {query} jobs...")
            if not self.perform_search(query):
                # Fallback to direct URL
                search_url = f"{self.base_url}/Job/jobs.htm?sc.keyword={query}"
                print(f"📍 Falling back to direct URL: {search_url}")
                self.driver.get(search_url)

            # Wait for results to load
            self.random_delay(5, 8)
            self.wait_for_cloudflare(max_wait=30)

            # Scroll to mimic human behavior
            self.scroll_page()

            html_content = self.driver.page_source
            soup = BeautifulSoup(html_content, "html5lib")

            recent_dates = ["1d", "2d", "3d", "4d", "5d", "1 day ago", "2 days ago",
                          "3 days ago", "4 days ago", "5 days ago", "Today", "Just posted"]

            jobs_found = 0
            data_list = []
            existing_urls = []

            # Try multiple selectors for job listings (Glassdoor changes their HTML frequently)
            job_containers = None
            selectors_to_try = [
                ("ul", {"class": "JobsList_jobsList__lqjTr"}),
                ("ul", {"class": "JobsList_jobsList"}),
                ("div", {"class": "JobsList"}),
                ("article", {}),
            ]

            for tag, attrs in selectors_to_try:
                container = soup.find(tag, attrs=attrs) if attrs else soup.find(tag)
                if container:
                    job_containers = container.find_all("li") or container.find_all("div", recursive=False)
                    if job_containers and len(job_containers) > 0:
                        print(f"✅ Found job container using: {tag} {attrs}")
                        break

            if not job_containers:
                # Check if we're blocked
                if "captcha" in html_content.lower() or "blocked" in html_content.lower():
                    print("🚫 Glassdoor is blocking automated access (CAPTCHA detected)")
                else:
                    print("🚫 Could not find job listings - page structure may have changed")
                    # Save HTML for debugging
                    print(f"📄 Page title: {soup.title.string if soup.title else 'No title'}")

                self.driver.quit()
                return {
                    "success": False,
                    "message": "Glassdoor is blocking or page structure changed",
                    "jobs_found": 0,
                    "jobs_saved": 0,
                    "error": "BLOCKED",
                }

            print(f"📊 Found {len(job_containers)} potential job listings")

            for listing in job_containers:
                try:
                    # Try to find job link
                    link_elem = listing.find("a", href=True)
                    if not link_elem:
                        continue

                    href = link_elem.get("href", "")
                    if not href or "/job-listing/" not in href.lower() and "/partner/" not in href.lower():
                        continue

                    apply_url = href if href.startswith("http") else self.base_url + href

                    if apply_url in existing_urls:
                        continue
                    existing_urls.append(apply_url)

                    jobs_found += 1

                    # Extract job title
                    title = "Unknown"
                    title_selectors = [
                        ("a", {"data-test": "job-title"}),
                        ("a", {"class": "JobCard_jobTitle"}),
                        ("div", {"class": "job-title"}),
                    ]
                    for tag, attrs in title_selectors:
                        elem = listing.find(tag, attrs=attrs)
                        if elem and elem.text.strip():
                            title = elem.text.strip()
                            break
                    if title == "Unknown" and link_elem.text.strip():
                        title = link_elem.text.strip()

                    # Extract company name
                    company = "Unknown"
                    company_selectors = [
                        ("span", {"class": "EmployerProfile_compactEmployerName"}),
                        ("div", {"class": "employer-name"}),
                        ("span", {"data-test": "employer-name"}),
                    ]
                    for tag, attrs in company_selectors:
                        elem = listing.find(tag, attrs=attrs)
                        if elem and elem.text.strip():
                            company = elem.text.strip()
                            break

                    # Extract location
                    job_location = location
                    loc_selectors = [
                        ("div", {"data-test": "emp-location"}),
                        ("span", {"class": "location"}),
                    ]
                    for tag, attrs in loc_selectors:
                        elem = listing.find(tag, attrs=attrs)
                        if elem and elem.text.strip():
                            job_location = elem.text.strip()
                            break

                    job_data = {
                        "company_name": company,
                        "job_title": title,
                        "apply_url": apply_url,
                        "release_date": datetime.now().strftime("%Y-%m-%d"),
                        "skill": "",
                        "location": job_location,
                        "image": "",
                        "scraper": "Glassdoor",
                        "company_url": "",
                    }
                    data_list.append(job_data)
                    print(f"✓ Found: {title} at {company}")

                except Exception as e:
                    continue

            # Save to Django via API
            jobs_saved = 0
            if data_list:
                jobs_saved = self.save_to_django(data_list)

            self.driver.quit()
            print("🔒 Browser closed")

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
                try:
                    self.driver.quit()
                except:
                    pass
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
