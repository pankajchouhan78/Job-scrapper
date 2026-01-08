import time

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


def talent():
    driver_location = "/usr/bin/chromedriver"
    binary_location = "/usr/bin/google-chrome"
    options = Options()
    options.add_argument("--lang=en")
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.binary_location = binary_location

    driver = webdriver.Chrome(executable_path=driver_location, chrome_options=options)
    url = "https://www.talent.com/jobs?context=&k=Python&l=Remote&workplace=remote&radius=100&date=7d&id=f8919c162a21"
    time.sleep(5)
    driver.get(url)
    html_content = driver.page_source

    soup = BeautifulSoup(html_content, "html5lib")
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
        response = requests.post(
            "https://api.localhost:8000.co/scraping/alljobs/", data=json_data, headers=headers
        )


talent()
