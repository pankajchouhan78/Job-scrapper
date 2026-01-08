"""
Arc.dev Job Scraper
Scrapes remote job listings from Arc.dev with support for different technologies
"""

import os
import platform
import sys
import time
from typing import Dict, List

import pandas as pd

# Django setup
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
sys.path.insert(0, backend_dir)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.settings")

import django

django.setup()

import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from selenium.webdriver.chrome.options import Options


class ArcJobScraper:
    """Arc.dev job scraper with Google Sheets integration"""

    def __init__(self, headless: bool = True, credentials_file: str = None):
        self.base_url = "https://arc.dev/remote-jobs"
        self.headless = headless
        self.driver = None

        # Google Sheets credentials
        if credentials_file is None:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            credentials_file = os.path.join(current_dir, "python-jobs-387510-6cdc092003a3.json")
        self.credentials_file = credentials_file

        # Technology mapping for Arc.dev
        self.tech_mapping = {
            "python": ["Python", "Django", "Flask", "FastAPI"],
            "django": ["Django", "Python"],
            "flask": ["Flask", "Python"],
            "fastapi": ["FastAPI", "Python"],
            "javascript": ["JavaScript", "Node.js", "React", "Vue"],
            "react": ["React", "JavaScript"],
            "node": ["Node.js", "JavaScript"],
            "java": ["Java", "Spring"],
            "golang": ["Go", "Golang"],
            "ruby": ["Ruby", "Rails"],
        }

    def __del__(self):
        """Cleanup Chrome driver on object destruction"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

    def _patch_chrome_cleanup(self):
        """Monkey-patch Chrome driver to fix Windows handle errors"""
        if self.driver and platform.system() == "Windows":

            def patched_del(self_inner):
                try:
                    if hasattr(self_inner, "service") and self_inner.service:
                        self_inner.service.stop()
                except:
                    pass

            self.driver.__class__.__del__ = patched_del

    def setup_driver(self):
        """Initialize Chrome driver with proper configuration"""
        try:
            print("🔧 Initializing Chrome driver...")

            options = Options()
            if self.headless:
                options.add_argument("--headless=new")

            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_argument("--disable-gpu")
            options.add_argument("--window-size=1920,1080")
            options.add_argument(
                "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )

            # Use undetected-chromedriver for better compatibility
            self.driver = uc.Chrome(options=options, use_subprocess=False)

            # Apply Windows cleanup patch
            self._patch_chrome_cleanup()

            print("✅ Chrome driver initialized")

        except Exception as e:
            print(f"❌ Error initializing Chrome driver: {e}")
            raise

    def get_existing_urls_from_sheets(self) -> List[str]:
        """Load existing job URLs from Google Sheets"""
        try:
            if not os.path.exists(self.credentials_file):
                print(f"⚠️  Google credentials not found: {self.credentials_file}")
                return []

            import gspread as gs
            import pandas as pd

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
        """Save jobs to Google Sheets"""
        try:
            if not os.path.exists(self.credentials_file):
                print(f"⚠️  Google credentials not found, skipping Sheets save")
                return

            import pandas as pd
            from google.oauth2 import service_account
            from googleapiclient.discovery import build

            SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_file, scopes=SCOPES
            )

            # Create DataFrame
            df = pd.DataFrame(jobs_data)
            df.columns = [
                "COMPANY NAME",
                "JOB TITLE",
                "APPLY URL",
                "RELEASE DATE",
                "SKILL",
                "LOCATION",
                "IMAGE",
                "SCRAPER",
                "COMPANY URL",
            ]

            service = build("sheets", "v4", credentials=credentials)
            service.spreadsheets().values().append(
                spreadsheetId="1aQhRn1Ju_5Cwi_YWG5TnjUGemUiKkdq1-HIVqDTKSX8",
                body={"values": df.values.tolist()},
                valueInputOption="USER_ENTERED",
                range="sheet1",
            ).execute()

            print(f"✅ Updated Google Sheets with {len(df)} jobs")

        except Exception as e:
            print(f"⚠️  Error saving to Google Sheets: {e}")

    def build_url(self, query: str = "python", page: int = 1) -> str:
        """Build Arc.dev URL with technology filters and pagination"""
        # Get technologies for the query
        technologies = self.tech_mapping.get(query.lower(), [query.capitalize()])

        # Build URL with technology parameters
        url = f"{self.base_url}?jobRoles=engineering&disciplines=back-end&disciplines=full-stack"
        for tech in technologies:
            url += f"&recommendCategoryQueryingNames={tech}"

        # Add pagination (Arc.dev uses page parameter)
        if page > 1:
            url += f"&page={page}"

        return url

    def parse_date(self, date_str: str, days: int = 7) -> bool:
        """Check if job posting is within the specified days"""
        if not date_str:
            return False

        date_str = date_str.strip().lower()

        # Recent postings
        recent_keywords = ["a day ago", "today", "yesterday"]
        if any(keyword in date_str for keyword in recent_keywords):
            return True

        # Check for specific days
        for i in range(1, days + 1):
            if f"{i} day" in date_str:
                return True

        # If no digits in date string, it's likely recent
        if not any(chr.isdigit() for chr in date_str):
            return True

        return False

    def extract_jobs(
        self, html_content: str, days: int = 7, existing_urls: List[str] = None
    ) -> Dict:
        """Extract job listings from HTML and return in Google Sheets format"""
        if existing_urls is None:
            existing_urls = []

        soup = BeautifulSoup(html_content, "html5lib")

        # Data structure for Google Sheets
        jobs_data = {
            "company_name": [],
            "job_title": [],
            "apply_url": [],
            "release_date": [],
            "skill": [],
            "location": [],
            "image": [],
            "scraper": [],
            "company_url": [],
        }

        jobs_added = 0

        print("🔍 Extracting jobs from page...")

        # Find all job containers
        job_containers = soup.find_all("div", attrs={"class": "result-jobs"})

        if not job_containers:
            print("⚠️ No job containers found")
            return jobs_data, jobs_added

        for container in job_containers:
            job_cards = container.find_all("div", attrs={"data-track-resource": "job-card"})

            for card in job_cards:
                try:
                    # Extract date
                    date_elem = card.find("div", attrs={"class": "additional-info"})
                    if not date_elem:
                        continue

                    date_str = date_elem.string
                    if not self.parse_date(date_str, days):
                        continue

                    # Extract job URL
                    link_elem = card.find("a")
                    if not link_elem or not link_elem.get("href"):
                        continue

                    apply_url = self.base_url + link_elem["href"]

                    # Skip if already exists
                    if apply_url in existing_urls:
                        print(f"⊘ Skipped (duplicate): {apply_url[:50]}...")
                        continue

                    # Extract company name
                    company_elem = card.find("div", attrs={"class": "company-name"})
                    company_name = (
                        company_elem.string.strip() if company_elem else "Unknown Company"
                    )

                    # Extract job title
                    title = link_elem.string.strip() if link_elem.string else "Unknown Title"

                    # Extract skills
                    skills = []
                    categories_elem = card.find("div", attrs={"class": "categories"})
                    if categories_elem:
                        skill_links = categories_elem.find_all("a")
                        skills = [skill.string.strip() for skill in skill_links if skill.string]

                    skill_str = ", ".join(skills) if skills else ""

                    # Extract company logo
                    image_url = ""
                    img_elem = card.find("img")
                    if img_elem and img_elem.get("src"):
                        image_url = img_elem["src"]

                    # Add to Google Sheets data
                    jobs_data["company_name"].append(company_name)
                    jobs_data["job_title"].append(title)
                    jobs_data["apply_url"].append(apply_url)
                    jobs_data["release_date"].append(date_str)
                    jobs_data["skill"].append(skill_str)
                    jobs_data["location"].append("Remote")
                    jobs_data["image"].append(image_url)
                    jobs_data["scraper"].append("Arc")
                    jobs_data["company_url"].append("")

                    jobs_added += 1
                    print(f"✓ Added: {title} at {company_name}")

                except Exception as e:
                    print(f"⚠️ Error extracting job: {e}")
                    continue

        print(f"📊 Jobs extracted: {len(jobs_data['company_name'])}, New: {jobs_added}")
        return jobs_data, jobs_added

    def scrape(self, query: str = "python", days: int = 7, max_pages: int = 3) -> Dict:
        """Main scraping method with pagination"""
        try:
            print("🚀 Starting Arc.dev scraper...")

            # Setup driver
            self.setup_driver()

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
                "skill": [],
                "location": [],
                "image": [],
                "scraper": [],
                "company_url": [],
            }
            total_jobs_added = 0
            total_jobs_found = 0

            # Pagination loop
            print(f"📄 Starting pagination (max {max_pages} pages)...")
            for page_num in range(max_pages):
                print(f"\n{'='*60}")
                print(f"📄 Processing Page {page_num + 1}/{max_pages}")
                print(f"{'='*60}")

                # Build URL for current page
                url = self.build_url(query, page=page_num + 1)
                print(f"🌐 Navigating to: {url}")

                # Navigate to page
                self.driver.get(url)

                # Wait for page to load
                wait_time = 8
                print(f"⏳ Waiting {wait_time}s for page load...")
                time.sleep(wait_time)

                # Get page source
                html_content = self.driver.page_source

                # Extract jobs from current page
                print(f"🔍 Extracting jobs from page {page_num + 1}...")
                jobs_data, jobs_added = self.extract_jobs(html_content, days, existing_urls)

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

            # Save all jobs to Google Sheets
            if all_jobs_data["company_name"]:
                print(
                    f"\n💾 Saving {len(all_jobs_data['company_name'])} total jobs to Google Sheets..."
                )
                self.save_to_google_sheets(all_jobs_data)

            success_msg = (
                f"Successfully scraped {total_jobs_added} new jobs from {page_num + 1} pages"
            )

            print(f"\n{'='*60}")
            print(f"✅ {success_msg}")
            print(f"📊 Total jobs found: {total_jobs_found}")
            print(f"📊 New jobs saved: {total_jobs_added}")
            print(f"📄 Pages processed: {page_num + 1}")
            print(f"{'='*60}")

            return {
                "status": "success",
                "jobs_found": total_jobs_found,
                "jobs_saved": total_jobs_added,
                "pages_processed": page_num + 1,
                "message": success_msg,
            }

        except Exception as e:
            error_msg = f"Error during scraping: {str(e)}"
            print(f"❌ {error_msg}")

            return {
                "status": "error",
                "jobs_found": 0,
                "jobs_saved": 0,
                "pages_processed": 0,
                "message": error_msg,
            }

        finally:
            # Cleanup
            if self.driver:
                try:
                    self.driver.quit()
                    print("🔒 Browser closed")
                except:
                    pass


def scrape_arc_jobs(
    query: str = "python", days: int = 7, headless: bool = True, max_pages: int = 3
) -> Dict:
    """
    Scrape Arc.dev jobs with pagination and Google Sheets integration

    Args:
        query: Technology to search for (python, django, react, etc.)
        days: Only get jobs from last N days
        headless: Run browser in headless mode
        max_pages: Maximum number of pages to scrape (default: 3)

    Returns:
        Dict with status, jobs_found, jobs_saved, pages_processed, and message
    """
    scraper = ArcJobScraper(headless=headless)
    return scraper.scrape(query=query, days=days, max_pages=max_pages)


if __name__ == "__main__":
    print("=" * 70)
    print("Arc.dev Job Scraper")
    print("=" * 70)

    result = scrape_arc_jobs(query="python", days=7, headless=False, max_pages=3)

    print("\n" + "=" * 70)
    print("Results")
    print("=" * 70)

    if result["status"] == "success":
        print(f"✅ Success!")
        print(f"Jobs found: {result['jobs_found']}")
        print(f"Jobs saved: {result['jobs_saved']}")
        print(f"Pages processed: {result.get('pages_processed', 1)}")
    else:
        print(f"❌ Error: {result['message']}")

    print("=" * 70)
