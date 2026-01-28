import time

import requests
from bs4 import BeautifulSoup
from bs4.exceptions import FeatureNotFound

from cron.cron_utils import get_driver


def remotive():
    driver = get_driver(headless=True, return_options=False)
    url = "https://remotive.com"
    driver.get("https://remotive.com/remote-django-jobs?tags=python%2Bdjango")
    html_context = driver.page_source
    try:
        soup = BeautifulSoup(html_context, "html5lib")
    except FeatureNotFound:
        soup = BeautifulSoup(html_context, "html.parser")
    data = soup.find_all("div", attrs={"class": "tw-cursor-pointer"})
    li = ["1d ago", "2d ago", "3d ago", "4d ago", "5d ago"]
    errro_url = ""
    error = []
    apply_urls = ""
    data_list = []
    for j in data:
        dic = {
            "company_name": "",
            "job_title": "",
            "apply_url": "",
            "release_date": "",
            "skill": "",
            "location": "",
            "image": "",
            "scraper": "Remotive",
            "company_url": "",
        }
        try:
            anchor = j.find(
                "a",
                attrs={
                    "class": "job-tile-apply tw-hidden remotive-btn-info tw-mr-2 tw-ml-auto sm:tw-ml-0"
                },
            )
            apply_urls = anchor["href"]
            date = j.find(
                "div",
                attrs={
                    "class": "tw-hidden sm:tw-flex tw-items-center tw-justify-between tw-w-auto"
                },
            ).span.text.strip()
            if date in li or not any(chr.isdigit() for chr in date):
                company = j.find("span", attrs={"class": "tw-block md:tw-hidden"}).string
                title = j.find("div", attrs={"class": "job-tile-title"}).find("span").text.strip()
                location = j.find(
                    "div", attrs={"class": "tw-inline-flex tw-text-xs tw-uppercase"}
                ).span.text.strip()
                try:
                    image = j.find("img")["data-lazyload"]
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


remotive()
