# import time
# import random
# import re
# import requests
# from datetime import datetime, timedelta
# from selenium import webdriver
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# import undetected_chromedriver as uc
# from cron.cron_utils.constants import Constants


# def parse_relative_date(date_str):
#     """
#     Parse relative date strings like '1 day ago', 'Just posted', etc.
#     Returns date in YYYY-MM-DD format.
#     """
#     if not date_str:
#         return Constants.YESTERDAY

#     date_str = date_str.strip().lower()
#     today = datetime.now()

#     # Today/Just posted
#     if any(keyword in date_str for keyword in ['today', 'just posted', 'just now', 'now', 'posted today']):
#         return today.strftime("%Y-%m-%d")

#     # Hours ago
#     hour_match = re.search(r'(\d+)\s*h(?:our)?s?\s*ago', date_str)
#     if hour_match or 'hour' in date_str:
#         return today.strftime("%Y-%m-%d")

#     # Days ago
#     day_match = re.search(r'(\d+)\s*d(?:ay)?s?\s*ago', date_str)
#     if day_match:
#         days = int(day_match.group(1))
#         return (today - timedelta(days=days)).strftime("%Y-%m-%d")

#     # Weeks ago
#     week_match = re.search(r'(\d+)\s*w(?:ee)?k?s?\s*ago', date_str)
#     if week_match:
#         weeks = int(week_match.group(1))
#         return (today - timedelta(weeks=weeks)).strftime("%Y-%m-%d")

#     # Default to yesterday
#     return Constants.YESTERDAY


# def get_skills(job_title, description):
#     """
#     Extract skills from job title and description.
#     Returns comma-separated string of matched skills.
#     """
#     if not job_title and not description:
#         return "Python"

#     text = f"{job_title} {description}".lower()
#     found_skills = []

#     for skill in Constants.OUR_SKILLS:
#         if skill.lower() in text:
#             found_skills.append(skill.strip())

#     # Remove duplicates and return
#     found_skills = list(dict.fromkeys(found_skills))
#     return ", ".join(found_skills) if found_skills else "Python"


# def get_driver():
#     """
#     Initialize and return Chrome WebDriver with options.
#     Returns tuple of (options, driver).
#     """
#     options = uc.ChromeOptions()

#     # Basic settings
#     options.add_argument('--no-sandbox')
#     options.add_argument('--disable-dev-shm-usage')
#     options.add_argument('--disable-blink-features=AutomationControlled')

#     # Create driver with undetected-chromedriver
#     # Note: binary_location is set after driver creation
#     driver = uc.Chrome(options=options, use_subprocess=False)

#     try:
#         driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
#     except:
#         pass

#     return options, driver


# def save_jobs(all_jobs):
#     """
#     Save jobs to the API endpoint.
#     Returns response from the API.
#     """
#     if not all_jobs:
#         return {"status": "error", "message": "No jobs to save"}

#     try:
#         import json
#         json_data = json.dumps(all_jobs)

#         # Try local first, then production
#         try:
#             response = requests.post(
#                 Constants.JOB_POST_API_LOCAL,
#                 data=json_data,
#                 headers=Constants.HEADERS,
#                 timeout=10
#             )
#         except:
#             response = requests.post(
#                 Constants.JOB_POST_API_PROD,
#                 data=json_data,
#                 headers=Constants.HEADERS,
#                 timeout=10
#             )

#         print(f"✅ Saved {len(all_jobs)} jobs to API")
#         return {"status": "success", "count": len(all_jobs), "response": response.text}

#     except Exception as e:
#         print(f"❌ Error saving jobs: {e}")
#         return {"status": "error", "message": str(e)}


# def handle_recaptcha(driver, max_wait=30):
#     """
#     Wait for user to solve reCAPTCHA if present.
#     """
#     try:
#         # Check if reCAPTCHA is present
#         recaptcha = driver.find_elements(By.CSS_SELECTOR, '.g-recaptcha, iframe[src*="recaptcha"]')
#         if recaptcha:
#             print("⚠️ reCAPTCHA detected. Please solve it manually...")
#             time.sleep(max_wait)
#     except:
#         pass


# def scrape_skills_from_job_detail(driver, job_url):
#     """
#     Scrape skills from a job detail page.
#     """
#     try:
#         driver.get(job_url)
#         time.sleep(2)
#         text = driver.find_element(By.TAG_NAME, 'body').text.lower()
#         return get_skills("", text)
#     except:
#         return "Python"


# def format_date_to_ymd(date_str):
#     """
#     Convert various date formats to YYYY-MM-DD.
#     """
#     if not date_str:
#         return Constants.YESTERDAY

#     try:
#         # Try common date formats
#         for fmt in ["%B %d, %Y", "%b %d, %Y", "%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"]:
#             try:
#                 return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
#             except:
#                 continue

#         # If no format matches, return yesterday
#         return Constants.YESTERDAY
#     except:
#         return Constants.YESTERDAY


# def random_sleep(min_seconds=1, max_seconds=3):
#     """
#     Sleep for a random duration to avoid detection.
#     """
#     time.sleep(random.uniform(min_seconds, max_seconds))


# def is_cloudflare_challenge(driver):
#     """
#     Check if Cloudflare challenge is present.
#     """
#     try:
#         page_source = driver.page_source.lower()
#         return any(keyword in page_source for keyword in [
#             'cloudflare', 'checking your browser', 'just a moment'
#         ])
#     except:
#         return False


# def scroll_page(driver, scrolls=3):
#     """
#     Scroll the page to load dynamic content.
#     """
#     try:
#         for i in range(scrolls):
#             driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
#             time.sleep(1)
#     except:
#         pass


import json
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta

import django
import requests
import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from dateutil.parser import parse
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .constants import Constants


def parse_relative_date(date_str: str, fmt: str = "%Y-%m-%d") -> str:
    """Convert relative posted dates from job portals to a standard date."""

    if not date_str:
        return datetime.today().strftime(fmt)

    text = date_str.lower().strip()

    today = datetime.today()

    direct_today_patterns = Constants.POSIBLE_POSTED_DATE_TODAY

    if any(p in text for p in direct_today_patterns):
        return today.strftime(fmt)

    # "active today"
    if "active today" in text:
        return today.strftime(fmt)

    # "posted this week" → assume 3 days ago (middle of week)
    if "posted this week" in text:
        return (today - timedelta(days=3)).strftime(fmt)

    if text.startswith("a day ago"):
        return (today - timedelta(days=1)).strftime(fmt)

    if text.startswith("a week ago"):
        return (today - timedelta(weeks=1)).strftime(fmt)

    # "active 1 day ago"
    if "active 1 day ago" in text:
        return (today - timedelta(days=1)).strftime(fmt)

    match = re.search(r"(\d+)\s*(hour|hours|h|day|days|d|week|weeks|wk)", text)
    if match:
        num = int(match.group(1))
        unit = match.group(2)

        # Hours → return today (jobs within hours are treated as today's jobs)
        if unit in ("hour", "hours", "h"):
            return today.strftime(fmt)

        # Days
        if unit in ("day", "days", "d"):
            return (today - timedelta(days=num)).strftime(fmt)

        # Weeks
        if unit in ("week", "weeks", "wk"):
            return (today - timedelta(weeks=num)).strftime(fmt)

    shorthand_match = re.match(r"(\d+)(d|h|wk|w)", text)
    if shorthand_match:
        num = int(shorthand_match.group(1))
        unit = shorthand_match.group(2)

        if unit == "h":
            return today.strftime(fmt)
        if unit == "d":
            return (today - timedelta(days=num)).strftime(fmt)
        if unit in ("wk", "w"):
            return (today - timedelta(weeks=num)).strftime(fmt)

    return today.strftime(fmt)


def get_skills(title: str, description: str):
    title_lower = title.lower()
    desc_text = description.lower()

    # Skill extraction (you can expand this list)
    our_skills = Constants.OUR_SKILLS

    found_skills = [
        skill.title() for skill in our_skills if skill in desc_text or skill in title_lower
    ]
    skills = ", ".join(found_skills)
    if not skills:
        return "Python"
    return skills


def scrape_skills_from_job_detail(job_url, driver):
    try:
        driver.execute_script("window.open(arguments[0], '_blank');", job_url)
        driver.switch_to.window(driver.window_handles[1])

        # Wait until skills section is present
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.Skills_chipContainer__mlLa7"))
        )

        html = driver.page_source
        soup = BeautifulSoup(html, "html.parser")
        skills_div = soup.find("div", class_="Skills_chipContainer__mlLa7")
        skills = []
        if skills_div:
            for span in skills_div.find_all("span"):
                skills.append(span.get_text(strip=True))
    except Exception as e:
        print(f"⚠️ Error scraping skills: {e}")
        skills = []
    finally:
        driver.close()
        driver.switch_to.window(driver.window_handles[0])

    return ", ".join(skills)


def random_sleep(a=1.0, b=3.0):
    time.sleep(random.uniform(a, b))


def is_cloudflare_challenge(driver):
    try:
        url = driver.current_url.lower() or ""
        title = driver.title.lower() or ""
        page = driver.page_source.lower() or ""
        return any(
            [
                "challenges.cloudflare.com" in url,
                "please unblock" in page,
                "just a moment" in title,
                "cf-chl-bypass" in page,
                "hcaptcha" in page or "h-captcha" in page,
            ]
        )
    except WebDriverException:
        return False


def scroll_page(driver):
    try:
        last_height = driver.execute_script("return document.body.scrollHeight")
        while True:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
    except Exception as e:
        print("Scrolling failed: %s", e)


def handle_recaptcha(driver, timeout=10):
    try:
        # Wait for the reCAPTCHA iframe
        iframe = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "iframe[src*='recaptcha']"))
        )

        driver.switch_to.frame(iframe)

        checkbox = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, ".recaptcha-checkbox-border"))
        )
        checkbox.click()

        driver.switch_to.default_content()
        time.sleep(5)
        return True

    except Exception as e:
        driver.switch_to.default_content()
        return False


def get_driver(driver_type=""):
    if driver_type == "uc" or driver_type == "UC":
        PROXY = None
        HEADLESS = False
        options = uc.ChromeOptions()
        options.add_argument("--no-sandbox")
        options.add_argument("--start-maximized")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-popup-blocking")
        if HEADLESS:
            options.add_argument("--headless=new")
        if PROXY:
            options.add_argument(f"--proxy-server={PROXY}")

        driver = uc.Chrome(options=options)
        return driver

    else:
        options = webdriver.ChromeOptions()
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        service = Service(Constants.DRIVER_LOCATION)
        driver = webdriver.Chrome(service=service, options=options)
        return options, driver


month_corrections = Constants.MONTH_CORRECTION_MAP


def normalize_month(date_str):
    """
    Replace garbled month names with correct 3-letter abbreviation.
    """
    for wrong, correct in month_corrections.items():
        # Replace ignoring case
        date_str = re.sub(re.escape(wrong), correct, date_str, flags=re.IGNORECASE)
    return date_str


def parse_date_to_ymd(date_str):
    """
    Convert a single date string to YYYY-MM-DD.
    """
    normalized = normalize_month(date_str)
    try:
        dt = parse(normalized, fuzzy=True)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return None


def format_date_to_ymd(date_str: str) -> str:
    """
    Extract all dates from a text and convert to YYYY-MM-DD.
    Returns a list of dates.
    """
    # Regex to roughly match dates (numeric or month-based)
    date_regex = r"\b(?:\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{4}[-/]\d{1,2}[-/]\d{1,2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|January|February|March|April|May|June|July|August|September|October|November|December)[\w\.\s,]+\d{4})\b"

    matches = re.findall(date_regex, date_str, flags=re.IGNORECASE)

    formatted_dates = ""
    for m in matches:
        parsed = parse_date_to_ymd(m)
        if parsed:
            formatted_dates = parsed

    return formatted_dates


def save_jobs(all_jobs: list):
    """
    Sends all scraped jobs to DB to  save
    """
    json_data = json.dumps(all_jobs, indent=2)
    headers = Constants.HEADERS
    response = requests.post(Constants.JOB_POST_API_LOCAL, data=json_data, headers=headers)
    return response
