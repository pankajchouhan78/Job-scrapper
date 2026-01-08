import time
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup
from selenium import webdriver


def djangogigs():
    driver_location = "/usr/bin/chromedriver"
    binary_location = "/usr/bin/google-chrome"
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.binary_location = binary_location
    driver = webdriver.Chrome(executable_path=driver_location, chrome_options=options)
    url = "https://djangogigs.com"

    driver.get(url)
    html_content = driver.page_source
    soup = BeautifulSoup(html_content, "html5lib")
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
        response = requests.post(
            "https://api.localhost:8000.co/scraping/alljobs/", data=json_data, headers=headers
        )


djangogigs()
