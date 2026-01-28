import time
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup
from bs4.exceptions import FeatureNotFound

from cron.cron_utils import get_driver


def djangogigs():
    driver = get_driver(headless=True, return_options=False)
    url = "https://djangogigs.com"

    driver.get(url)
    html_content = driver.page_source
    try:
        soup = BeautifulSoup(html_content, "html5lib")
    except FeatureNotFound:
        soup = BeautifulSoup(html_content, "html.parser")
    data = soup.find("div", attrs={"id": "list-content"}).find_all("article")
    apply_urls = ""
    errro_url = ""
    error = []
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
            "scraper": "Djangogigs",
            "company_url": "",
        }
        try:
            apply_urls = url + i.a["href"]
            date = i.find("h5", attrs={"class": "date-indicator"}).string
            if (
                datetime.strptime(date, "%d %b %Y").date()
                > (datetime.now() - timedelta(days=5)).date()
            ):
                title = i.a.string
                location = i.find("p", attrs={"class": "attr"}).string
                try:
                    img = i.find("img", attrs={"class": "listing-logo"})["src"]
                    dic["image"] = img
                except:
                    pass
                try:
                    company = i.find("span", attrs={"class": "co"}).string
                    dic["company_name"] = company

                except:
                    pass

                dic["job_title"] = title
                dic["apply_url"] = apply_urls
                dic["release_date"] = date
                dic["location"] = location
                data_list.append(dic)
        except Exception as e:
            pass
    driver.close()
    import json

    json_data = json.dumps(data_list)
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


djangogigs()
