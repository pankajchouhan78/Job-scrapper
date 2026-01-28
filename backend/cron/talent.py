import time

import requests
from bs4 import BeautifulSoup
from bs4.exceptions import FeatureNotFound

from cron.cron_utils import get_driver


def talent():
    driver = get_driver(headless=True, return_options=False, extra_args=["--lang=en"])
    url = "https://www.talent.com/jobs?context=&k=Python&l=Remote&workplace=remote&radius=100&date=7d&id=f8919c162a21"
    time.sleep(5)
    driver.get(url)
    html_content = driver.page_source

    try:
        soup = BeautifulSoup(html_content, "html5lib")
    except FeatureNotFound:
        soup = BeautifulSoup(html_content, "html.parser")
    errro_url = ""
    error = []
    data = soup.find("div", attrs={"class": "joblist"}).find_all("section")
    apply_urls = ""
    li = [
        "a day ago",
        "1 day ago",
        "2 days ago",
        "3 days ago",
        "4 days ago",
        "5 days ago",
        "6 days ago",
        "7 days ago",
    ]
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
            "scraper": "Talent",
            "company_url": "",
        }
        try:
            apply_urls = f'https://www.talent.com/view?id={i["data-id"]}&nb=true'
            date = i.find("div", attrs={"class": "c-card__jobDatePosted"}).string.strip()
            if (
                date in li
                or not any(chr.isdigit() for chr in date)
                and "year" not in date
                and "month" not in date
                or "hour" in date
            ):
                company = i.find("div", attrs={"class": "card__job-empname-label"}).string.strip()
                title = i.find(
                    "h2", attrs={"class": "card__job-title card__job-link gojob"}
                ).string.strip()
                location = i.find("div", attrs={"class": "card__job-location"}).text.strip()
                try:
                    image = i.find("img", attrs={"class": "card__job-logo"})["src"]
                    dic["image"] = image
                except:
                    pass
                dic["company_name"] = company
                dic["job_title"] = title
                dic["apply_url"] = apply_urls
                dic["release_date"] = date
                dic["location"] = location
                data_list.append(dic)

        except Exception as e:
            pass
    driver.close()
    import json

    if data_list:
        json_data = json.dumps(data_list)
        headers = {"Content-Type": "application/json"}

        try:
            from cron.cron_utils.constants import Constants

            api_url = getattr(
                Constants, "JOB_POST_API_LOCAL", "http://127.0.0.1:8000/scraping/alljobs/"
            )
        except Exception:
            api_url = "http://127.0.0.1:8000/scraping/alljobs/"

        try:
            requests.post(api_url, data=json_data, headers=headers, timeout=30)
        except requests.exceptions.RequestException as e:
            print(f"Warning: Failed to POST results to {api_url}: {e}")


talent()
