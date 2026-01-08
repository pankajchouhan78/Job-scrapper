import time
import warnings

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

warnings.filterwarnings("ignore", category=UserWarning, message="pkg_resources is deprecated")
warnings.filterwarnings("ignore", category=DeprecationWarning)
import copy

import undetected_chromedriver as uc
from cron.cron_utils.constants import Constants, UrlConstants
from cron.cron_utils.get_release_date_and_skills import (
    get_driver,
    get_skills,
    parse_relative_date,
    save_jobs,
)


def jobbyworkable(driver):

    start_url = UrlConstants.JOBBYWORKABLE_BASE_URL + UrlConstants.JOBBYWORKABLE_FILTER
    driver.get(start_url)

    try:
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Decline all')]"))
        ).click()
    except:
        try:
            WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Accept all')]"))
            ).click()
        except:
            pass

    # Wait for any backdrop/overlay to disappear
    time.sleep(2)

    try:
        # Wait for backdrop to disappear
        WebDriverWait(driver, 10).until(
            EC.invisibility_of_element_located((By.CSS_SELECTOR, "div[data-ui='backdrop']"))
        )
    except:
        pass

    # Try to click the search button with JavaScript if normal click fails
    try:
        search_button = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "button[data-ui='search-button']"))
        )
        # Use JavaScript click to bypass overlay issues
        driver.execute_script("arguments[0].click();", search_button)
    except:
        # Fallback to normal click
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[data-ui='search-button']"))
        ).click()

    time.sleep(20)

    html_context = driver.page_source
    soup = BeautifulSoup(html_context, "html5lib")

    data = soup.find("ul", attrs={"class": "jobsList__list-container--2L__X"}).find_all(
        "li", attrs={"class": "jobsList__list-item--3HLIF"}
    )

    li = [
        "Posted today",
        "today",
        "a day ago",
        "1 day ago",
        "2 days ago",
        "3 days ago",
        "4 days ago",
        "5 days ago",
        "Posted 1 day ago",
        "Posted 2 days ago",
        "Posted 3 days ago",
        "Posted 4 days ago",
        "Posted 5 days ago",
    ]
    apply_urls = ""
    all_jobs = []

    for job in data:

        record = copy.deepcopy(Constants.RECORD)

        try:
            apply_urls = UrlConstants.JOBBYWORKABLE_BASE_URL + job.find("a")["href"]

            date_posted = job.find(
                "div", attrs={"class": "jobCardDetails__last-row-container--2ijYN"}
            ).get_text()
            if date_posted in li or not any(chr.isdigit() for chr in date_posted):
                job_title = job.find(
                    "a",
                    class_="button__button--2de5X button__normal--14TuV tertiary__default--1JsWJ jobCardDetails__link--fXxEi",
                ).get_text()
                company_name = job.find(
                    "a",
                    class_="button__button--2de5X button__normal--14TuV tertiary__default--1JsWJ companyName__link--2ntbf",
                ).get_text()
                location = job.find_all("span")[2].string
                description = ""

                try:
                    #  Extract description text (the actual container class may vary)
                    desc_container = job.find("div", {"class": "parsedHtml__content--OWD2W"})
                    description = (
                        desc_container.get_text(separator="\n", strip=True)
                        if desc_container
                        else ""
                    )
                except:
                    pass

                date_posted = parse_relative_date(date_posted)
                skills = get_skills(job_title, description)

                record.update(
                    {
                        "company_name": company_name,
                        "job_title": job_title,
                        "apply_url": apply_urls,
                        "release_date": date_posted if date_posted else Constants.YESTERDAY,
                        "skill": skills,
                        "location": location,
                        "scraper": "Job By Workable",
                        "salary": "",
                        "employment_type": "",
                        "image": "",
                    }
                )

                all_jobs.append(record)
        except Exception as e:
            pass

    driver.close()

    print("✅ Scraping complete! Found", len(all_jobs), "jobs.")

    if all_jobs:
        response = save_jobs(all_jobs=all_jobs)
        return response


driver = get_driver(driver_type="uc")
jobbyworkable(driver)
