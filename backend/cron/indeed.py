import os
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional

import django
import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service


def setup_django():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.dirname(current_dir)
    sys.path.append(backend_dir)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.settings")
    django.setup()


class IndeedJobScraper:

    def __init__(self, headless: bool = True, credentials_file: str = None, country: str = "in"):
        self.headless = headless
        # Set base URL based on country
        if country.lower() == "in":
            self.base_url = "https://in.indeed.com"
        elif country.lower() == "us":
            self.base_url = "https://www.indeed.com"
        else:
            self.base_url = f"https://{country.lower()}.indeed.com"

        self.driver = None
        self.scrapper_model = None
        self.cron_record = None

        # Google Sheets credentials
        if credentials_file is None:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            credentials_file = os.path.join(current_dir, "python-jobs-387510-6cdc092003a3.json")
        self.credentials_file = credentials_file

    def __del__(self):
        """Destructor to ensure browser is properly closed"""
        if hasattr(self, "driver") and self.driver:
            try:
                self.driver.quit()
            except:
                pass

    def setup_driver(self):
        try:
            # Try undetected-chromedriver first (best for avoiding detection)
            import undetected_chromedriver as uc

            options = uc.ChromeOptions()
            # Specify Chrome binary location
            options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

            if self.headless:
                options.add_argument("--headless=new")  # New headless mode
            else:
                options.add_argument("--start-maximized")

            # Minimal arguments for better stealth
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_argument("--disable-notifications")

            # Use undetected chromedriver without custom driver path (let it manage itself)
            # use_subprocess=False prevents handle errors on Windows
            self.driver = uc.Chrome(options=options, version_main=142, use_subprocess=False)

            # Monkey-patch the __del__ method to prevent handle errors on Windows
            original_del = self.driver.__class__.__del__

            def safe_del(self_driver):
                try:
                    original_del(self_driver)
                except (OSError, Exception):
                    # Silently ignore cleanup errors
                    pass

            self.driver.__class__.__del__ = safe_del

            print("✅ Using undetected-chromedriver (anti-detection enabled)")

        except ImportError:
            # Fallback to regular Selenium with anti-detection settings
            print("⚠️  undetected-chromedriver not installed, using regular Selenium")
            print("💡 Install it: pip install undetected-chromedriver")

            options = webdriver.ChromeOptions()
            # Specify Chrome binary location
            options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

            if self.headless:
                options.add_argument("--headless=new")

            # Anti-detection settings
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_argument("--disable-gpu")
            options.add_argument("--window-size=1920,1080")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option("useAutomationExtension", False)

            # Random user agent
            user_agents = [
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            ]
            import random

            options.add_argument(f"user-agent={random.choice(user_agents)}")

            service = Service(
                r"C:\WebDrivers\chromedriver-win64\chromedriver.exe",
                log_output=os.path.join(os.path.dirname(__file__), "chromedriver.log"),
            )
            self.driver = webdriver.Chrome(service=service, options=options)

            # Remove webdriver property
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
            print("✅ Using regular Selenium with anti-detection settings")

    def get_existing_urls_from_sheets(self) -> List[str]:
        try:
            if not os.path.exists(self.credentials_file):
                print(f"⚠️  Google credentials not found: {self.credentials_file}")
                return []

            import gspread as gs
            from google.oauth2 import service_account

            SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_file, scopes=SCOPES
            )

            gc = gs.service_account(filename=self.credentials_file)
            sh = gc.open_by_url(
                "https://docs.google.com/spreadsheets/d/1aQhRn1Ju_5Cwi_YWG5TnjUGemUiKkdq1-HIVqDTKSX8/edit#gid=0"
            )
            ws = sh.worksheet("Sheet1")
            df = pd.DataFrame(ws.get_all_records())

            if "APPLY URL" in df.columns:
                return df["APPLY URL"].tolist()
            return []

        except Exception as e:
            print(f"⚠️  Error loading Google Sheets: {e}")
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

            df = pd.DataFrame(
                jobs_data,
                columns=[
                    "company_name",
                    "job_title",
                    "apply_url",
                    "release_date",
                    "scrapper",
                    "scraper_date",
                    "location",
                ],
            )

            body = {"values": df.values.tolist()}
            result = (
                spreadsheet_service.spreadsheets()
                .values()
                .append(
                    spreadsheetId=spreadsheet_id,
                    body=body,
                    valueInputOption="USER_ENTERED",
                    range="sheet1",
                )
                .execute()
            )

            print(f"✅ Updated Google Sheets with {len(df)} jobs")

        except Exception as e:
            print(f"⚠️  Error saving to Google Sheets: {e}")

    def extract_jobs_from_page(self, soup: BeautifulSoup, existing_urls: List[str]) -> Dict:
        from jobs.models import Job, Scrapper

        # Get or create scrapper
        self.scrapper_model, _ = Scrapper.objects.get_or_create(name="Indeed")

        # Date filters (jobs posted in last 7 days)
        valid_dates = [f'PostedPosted {i} day{"s" if i > 1 else ""} ago' for i in range(1, 8)]

        # Data structure for Google Sheets
        jobs_data = {
            "company_name": [],
            "job_title": [],
            "apply_url": [],
            "release_date": [],
            "scrapper": [],
            "scraper_date": [],
            "location": [],
        }

        now = datetime.now()
        date_time_str = now.strftime("%Y-%m-%d %H:%M:%S")

        # Find job listings - try multiple selectors for modern Indeed
        print("🔍 Trying different selectors to find job listings...")
        job_elements = []

        selectors = [
            "ul.jobsearch-ResultsList > li",
            'div[class*="job_"]',
            'div[data-testid="slider_item"]',
            "div.job_seen_beacon",
            'div[class*="jobsearch-ResultsList"] > li',
            'li[class*="result"]',
            'div[id^="job_"]',
            "div.cardOutline",
            'a[id^="job_"]',
            'div[class*="JobCard"]',
            'div[class*="jobsearch-SerpJobCard"]',
        ]

        for selector in selectors:
            job_elements = soup.select(selector)
            if job_elements:
                print(f"✅ Found {len(job_elements)} job elements using selector: {selector}")
                break

        if not job_elements:
            print(f"⚠️  No job elements found with any selector")
            # Save debug info
            debug_file = os.path.join(os.path.dirname(__file__), "indeed_selectors_debug.html")
            with open(debug_file, "w", encoding="utf-8") as f:
                f.write(soup.prettify())
            print(f"💾 Saved prettified HTML to: {debug_file}")
            return jobs_data

        jobs_added = 0
        seen_urls = set()  # Track URLs we've already processed to avoid duplicates

        for element in job_elements:
            try:
                # Extract job URL - try multiple methods
                link = element.find("a")
                if not link:
                    # Try finding link by id or data attributes
                    link = element.find("a", attrs={"id": lambda x: x and x.startswith("job")})
                if not link:
                    link = element.find("a", href=True)

                if not link or "href" not in link.attrs:
                    continue

                apply_url = link["href"]
                if not apply_url.startswith("http"):
                    apply_url = self.base_url + apply_url

                # Check if already processed in this run (avoid duplicates)
                if apply_url in seen_urls:
                    continue

                # Check if already exists in database
                if apply_url in existing_urls:
                    continue

                # Mark as seen
                seen_urls.add(apply_url)

                # Extract date - try multiple methods
                date = None
                date_elem = element.find(
                    "div", attrs={"class": "heading6 tapItem-gutter result-footer"}
                )
                if date_elem and date_elem.span:
                    date = date_elem.span.text.strip()

                # Try alternative date selectors
                if not date:
                    date_elem = element.find("span", attrs={"data-testid": "myJobsStateDate"})
                    if date_elem:
                        date = date_elem.text.strip()

                if not date:
                    date_elem = element.find("span", class_=lambda x: x and "date" in x.lower())
                    if date_elem:
                        date = date_elem.text.strip()

                # If no date found, skip date filtering for now
                if date:
                    # Filter by date
                    if date not in valid_dates and any(chr.isdigit() for chr in date):
                        continue

                # Extract company and title - try multiple methods
                company_elem = element.find(
                    "div", attrs={"class": "heading6 company_location tapItem-gutter companyInfo"}
                )
                if not company_elem or not company_elem.span:
                    # Try alternative selectors
                    company_elem = element.find("span", attrs={"data-testid": "company-name"})
                    if not company_elem:
                        company_elem = element.find(
                            "span", class_=lambda x: x and "company" in x.lower()
                        )
                    if not company_elem:
                        continue

                # Extract company name - try multiple methods
                company = None
                if hasattr(company_elem, "span") and company_elem.span:
                    company = company_elem.span.string
                elif hasattr(company_elem, "text"):
                    company = company_elem.text.strip()
                else:
                    company = str(company_elem).strip()

                if not company or company == "None":
                    company = "Unknown Company"

                # Extract job title - try multiple methods
                title = None
                if link.span:
                    title = link.span.string if link.span.string else link.span.text.strip()
                elif link.get("aria-label"):
                    title = link.get("aria-label")
                elif link.text:
                    title = link.text.strip()

                # Try finding title in h2 tag
                if not title or title == "None":
                    title_elem = element.find("h2")
                    if title_elem:
                        title = title_elem.text.strip()

                # Try data-testid
                if not title or title == "None":
                    title_elem = element.find("span", attrs={"data-testid": "job-title"})
                    if title_elem:
                        title = title_elem.text.strip()

                if not title or title == "None":
                    title = "Unknown Title"

                # Extract location - try multiple methods
                location = ""
                try:
                    # Try to find location in company_location div
                    location_elem = company_elem.find("div", attrs={"data-testid": "text-location"})
                    if location_elem:
                        location = location_elem.text.strip()

                    # Try alternative selectors
                    if not location:
                        location_elem = element.find("div", attrs={"data-testid": "text-location"})
                        if location_elem:
                            location = location_elem.text.strip()

                    if not location:
                        location_elem = element.find(
                            "span", class_=lambda x: x and "location" in x.lower()
                        )
                        if location_elem:
                            location = location_elem.text.strip()

                    if not location:
                        # Alternative: look for location in other common places
                        location_spans = company_elem.find_all("span")
                        if len(location_spans) > 1:
                            location = location_spans[1].text.strip()
                except Exception as e:
                    print(f"⚠️  Error extracting location: {e}")
                    pass

                # Save to database
                Job.objects.create(
                    company_name=company,
                    job_title=title,
                    apply_url=apply_url,
                    release_date=date,
                    location=location,
                    scrapper=self.scrapper_model,
                )

                # Add to Google Sheets data
                jobs_data["company_name"].append(company)
                jobs_data["job_title"].append(title)
                jobs_data["apply_url"].append(apply_url)
                jobs_data["release_date"].append(date)
                jobs_data["scraper_date"].append(date_time_str)
                jobs_data["scrapper"].append("")
                jobs_data["location"].append(location)

                jobs_added += 1
                print(f"✓ Added: {title} at {company} ({location})")

            except Exception as e:
                import traceback

                print(f"⚠️  Error extracting job: {e}")
                print(f"   Traceback: {traceback.format_exc()}")
                continue

        print(f"\n📊 Extraction Summary:")
        print(f"   Total elements found: {len(job_elements)}")
        print(f"   Jobs successfully extracted: {jobs_added}")

        return jobs_data, jobs_added

    def scrape(
        self,
        query: str = "python developer",
        days: int = 15,
        location: str = "Indore, Madhya Pradesh",
        radius: int = 50,
        job_type: str = None,
        remote_type: str = None,
        max_pages: int = 5,
    ) -> Dict:
        from jobs.models import Cron

        try:
            # Create cron record
            self.cron_record = Cron.objects.create(
                name="indeed", data="Starting scraper", is_completed=False
            )
            print(f"✅ Created Cron record: {self.cron_record.id}")

            # Setup driver
            print("🔧 Initializing Chrome driver...")
            self.setup_driver()

            # Build URL with all parameters
            url = f"{self.base_url}/jobs?q={query.replace(' ', '+')}&fromage={days}"

            if location:
                url += f"&l={location.replace(' ', '+')}"

            if radius:
                url += f"&radius={radius}"

            # Build job type and remote filters
            # sc parameter format: sc=0kf:attr(CODE1|CODE2|CODE3,OR);
            filters = []

            # Job type codes
            job_type_codes = {
                "fulltime": "5QWDV",  # Full-time
                "parttime": "75GKK",  # Part-time
                "contract": "CF3CP",  # Contract
                "temporary": "T9BXE",  # Temporary
                "internship": "ZG59D",  # Internship
            }

            # Remote type codes
            remote_type_codes = {
                "remote": "DSQF7",  # Remote
                "hybrid": "CZBVP",  # Hybrid (if available)
                "onsite": None,  # On-site (no filter needed)
            }

            # Add job type filter
            if job_type:
                job_types = [jt.strip().lower() for jt in job_type.split(",")]
                type_codes = [job_type_codes.get(jt) for jt in job_types if jt in job_type_codes]
                if type_codes:
                    filters.extend(type_codes)

            # Add remote type filter
            if remote_type:
                remote_code = remote_type_codes.get(remote_type.lower())
                if remote_code:
                    filters.append(remote_code)

            # Add filters to URL
            if filters:
                filter_str = "|".join(filters)
                if len(filters) > 1:
                    url += f"&sc=0kf%3Aattr%28{filter_str}%2COR%29%3B"
                else:
                    url += f"&sc=0kf%3Aattr%28{filter_str}%29%3B"

            print(f"🌐 Navigating to: {url}")
            self.driver.get(url)

            # Wait for page load with random delay (more human-like)
            import random

            wait_time = random.uniform(8, 12)
            print(f"⏳ Waiting {wait_time:.1f}s for page load...")
            time.sleep(wait_time)

            # Wait for Cloudflare challenge to complete
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.support.ui import WebDriverWait

            # Check for Cloudflare Turnstile challenge
            try:
                cf_challenge = self.driver.find_element(By.ID, "cfCaptcha")
                if cf_challenge:
                    print("🔐 Cloudflare Turnstile challenge detected!")
                    print("⏳ Waiting for automatic challenge completion...")
                    print(
                        "💡 If challenge doesn't auto-complete, you may need to click the checkbox"
                    )
                    # Wait for challenge to disappear or become invisible
                    for i in range(60):  # 60 seconds max
                        try:
                            challenge_elem = self.driver.find_element(By.ID, "cfCaptcha")
                            if not challenge_elem.is_displayed():
                                break
                        except:
                            break  # Element not found = challenge completed
                        time.sleep(1)
                        if i % 10 == 0 and i > 0:
                            print(f"⏳ Still waiting... ({i}s elapsed)")
                    print("✅ Challenge completed!")
                    time.sleep(3)  # Extra wait after challenge
            except:
                pass  # No challenge found, continue

            # Wait for job listings to load (React content)
            try:
                print("⏳ Waiting for job listings to load...")
                WebDriverWait(self.driver, 30).until(
                    EC.presence_of_element_located(
                        (
                            By.CSS_SELECTOR,
                            "ul.jobsearch-ResultsList, ul[class*='ResultsList'], div[id*='mosaic'], div[class*='jobsearch'], div[class*='job_']",
                        )
                    )
                )
                print("✅ Job listings loaded!")
                # Additional wait for React to render
                time.sleep(5)
            except Exception as e:
                print(f"⚠️  Timeout waiting for job listings: {e}")
                print("💡 The page may still be loading or showing a verification challenge")

            # Scroll page (human-like behavior)
            print("📜 Scrolling page...")
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
            time.sleep(random.uniform(2, 4))
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(random.uniform(2, 4))

            # Parse HTML
            html_content = self.driver.page_source
            soup = BeautifulSoup(html_content, "html5lib")

            # Save HTML for debugging
            debug_file = os.path.join(os.path.dirname(__file__), "indeed_debug.html")
            with open(debug_file, "w", encoding="utf-8") as f:
                f.write(html_content)
            print(f"💾 Saved page HTML to: {debug_file}")

            # Check for blocking (more specific patterns)
            if (
                "access denied" in html_content.lower()
                or "you have been blocked" in html_content.lower()
                or "please verify you are a human" in html_content.lower()
                or "<title>Access Denied</title>" in html_content
                or "<title>Just a moment...</title>" in html_content
            ):
                error_msg = "Indeed is blocking automated access - check indeed_debug.html"
                print(f"🚫 {error_msg}")
                self.cron_record.data = error_msg
                self.cron_record.is_completed = True
                self.cron_record.save()
                return {
                    "success": False,
                    "jobs_found": 0,
                    "jobs_saved": 0,
                    "message": error_msg,
                    "error": "BLOCKED",
                }

            # Get existing URLs from Google Sheets
            print("📊 Loading existing URLs from Google Sheets...")
            existing_urls = self.get_existing_urls_from_sheets()
            print(f"✅ Loaded {len(existing_urls)} existing URLs")

            # Initialize aggregated data
            all_jobs_data = {
                "company_name": [],
                "job_title": [],
                "apply_url": [],
                "release_date": [],
                "scraper_date": [],
                "scrapper": [],
                "location": [],
            }
            total_jobs_added = 0
            total_jobs_found = 0

            # Pagination loop
            print(f"📄 Starting pagination (max {max_pages} pages)...")
            for page_num in range(max_pages):
                print(f"\n{'='*60}")
                print(f"📄 Processing Page {page_num + 1}/{max_pages}")
                print(f"{'='*60}")

                # For pages after the first, navigate to next page
                if page_num > 0:
                    # Calculate start parameter (Indeed uses start=0, start=10, start=20, etc.)
                    start = page_num * 10
                    next_page_url = url + f"&start={start}"

                    print(f"🌐 Navigating to page {page_num + 1}: {next_page_url}")
                    self.driver.get(next_page_url)

                    # Wait for page load
                    wait_time = random.uniform(5, 8)
                    print(f"⏳ Waiting {wait_time:.1f}s for page load...")
                    time.sleep(wait_time)

                    # Wait for job listings
                    try:
                        WebDriverWait(self.driver, 20).until(
                            EC.presence_of_element_located(
                                (
                                    By.CSS_SELECTOR,
                                    "ul.jobsearch-ResultsList, ul[class*='ResultsList'], div[id*='mosaic'], div[class*='jobsearch'], div[class*='job_']",
                                )
                            )
                        )
                        print("✅ Job listings loaded!")
                        time.sleep(3)
                    except Exception as e:
                        print(f"⚠️  Timeout waiting for job listings on page {page_num + 1}")
                        break  # No more pages

                    # Scroll page
                    print("📜 Scrolling page...")
                    self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
                    time.sleep(random.uniform(2, 3))
                    self.driver.execute_script("window.scrollTo(0, 0);")
                    time.sleep(random.uniform(2, 3))

                    # Parse HTML
                    html_content = self.driver.page_source
                    soup = BeautifulSoup(html_content, "html5lib")

                # Extract jobs from current page
                print(f"🔍 Extracting jobs from page {page_num + 1}...")
                jobs_data, jobs_added = self.extract_jobs_from_page(soup, existing_urls)

                # Check if we found any jobs
                if not jobs_data["company_name"]:
                    print(f"⚠️  No jobs found on page {page_num + 1}. Stopping pagination.")
                    break

                # Aggregate data
                for key in all_jobs_data.keys():
                    all_jobs_data[key].extend(jobs_data[key])

                total_jobs_added += jobs_added
                total_jobs_found += len(jobs_data["company_name"])

                print(
                    f"✅ Page {page_num + 1}: Found {len(jobs_data['company_name'])} jobs, {jobs_added} new"
                )

                # Update existing URLs to avoid duplicates in next pages
                existing_urls.extend(jobs_data["apply_url"])

                # Check if there's a next page button
                try:
                    # Look for pagination or "Next" button
                    next_button = self.driver.find_elements(
                        By.CSS_SELECTOR,
                        "a[data-testid='pagination-page-next'], a[aria-label='Next Page'], nav[role='navigation'] a[aria-label*='Next']",
                    )
                    if not next_button or page_num + 1 >= max_pages:
                        print(f"✅ Reached last page or max pages limit")
                        break
                except Exception as e:
                    print(f"⚠️  Could not find next page button: {e}")
                    break

            # Save all jobs to Google Sheets
            if all_jobs_data["company_name"]:
                print(
                    f"\n💾 Saving {len(all_jobs_data['company_name'])} total jobs to Google Sheets..."
                )
                self.save_to_google_sheets(all_jobs_data)

            # Update cron record
            success_msg = (
                f"Successfully scraped {total_jobs_added} new jobs from {page_num + 1} pages"
            )
            self.cron_record.data = success_msg
            self.cron_record.is_completed = True
            self.cron_record.save()

            print(f"\n{'='*60}")
            print(f"✅ {success_msg}")
            print(f"📊 Total jobs found: {total_jobs_found}")
            print(f"📊 New jobs saved: {total_jobs_added}")
            print(f"📄 Pages processed: {page_num + 1}")
            print(f"{'='*60}")

            return {
                "success": True,
                "jobs_found": total_jobs_found,
                "jobs_saved": total_jobs_added,
                "pages_processed": page_num + 1,
                "message": success_msg,
            }

        except Exception as e:
            error_msg = f"Error during scraping: {str(e)}"
            print(f"❌ {error_msg}")

            if self.cron_record:
                self.cron_record.data = error_msg
                self.cron_record.is_completed = True
                self.cron_record.save()

            return {
                "success": False,
                "jobs_found": 0,
                "jobs_saved": 0,
                "message": error_msg,
                "error": str(e),
            }

        finally:
            # Cleanup - properly close browser to avoid handle errors
            if self.driver:
                try:
                    self.driver.quit()
                    print("🔒 Browser closed")
                except Exception as e:
                    # Ignore cleanup errors (browser may already be closed)
                    pass
                finally:
                    # Ensure driver reference is cleared
                    self.driver = None


def scrape_indeed_jobs(
    query: str = "python developer",
    days: int = 15,
    location: str = "Indore, Madhya Pradesh",
    headless: bool = True,
    country: str = "in",
    radius: int = 50,
    job_type: str = None,
    remote_type: str = None,
    max_pages: int = 5,
) -> Dict:
    """
    Scrape Indeed jobs with filters and pagination

    Args:
        query: Search query (e.g., "python developer")
        days: Number of days to look back (default: 15)
        location: Location to search (e.g., "Indore, Madhya Pradesh")
        headless: Run browser in headless mode
        country: Country code (e.g., "in" for India, "us" for USA)
        radius: Search radius in km (default: 50)
        job_type: Job types comma-separated (fulltime, parttime, contract, temporary, internship)
        remote_type: Remote work type (remote, hybrid, onsite)
        max_pages: Maximum number of pages to scrape (default: 5)

    Returns:
        Dict with success status, job counts, and pages processed
    """
    scraper = IndeedJobScraper(headless=headless, country=country)
    return scraper.scrape(
        query=query,
        days=days,
        location=location,
        radius=radius,
        job_type=job_type,
        remote_type=remote_type,
        max_pages=max_pages,
    )


if __name__ == "__main__":
    setup_django()
    result = scrape_indeed_jobs(
        query="python developer",
        days=15,
        location="Indore, Madhya Pradesh",
        headless=False,
        country="in",
        radius=50,
        job_type="fulltime,parttime,contract,temporary,internship",  # All job types
        remote_type="remote",  # Remote jobs only
        max_pages=5,  # Scrape up to 5 pages
    )
    if result["success"]:
        print(
            f"✅ Jobs found: {result['jobs_found']}, saved: {result['jobs_saved']}, pages: {result.get('pages_processed', 1)}"
        )
    else:
        print(f"❌ Error: {result['message']}")
