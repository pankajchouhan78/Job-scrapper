import requests
from bs4 import BeautifulSoup
from selenium import webdriver


def skywoker():
    driver_location = "/usr/bin/chromedriver"
    binary_location = "/usr/bin/google-chrome"
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.binary_location = binary_location
    driver = webdriver.Chrome(executable_path=driver_location, chrome_options=options)
    driver.get("https://skyworker.ai/vacancies-python-developer/")
    html_context = driver.page_source
    soup = BeautifulSoup(html_context, "html5lib")
    applly_url = "https://skyworker.ai"
    data = soup.find("div", attrs={"class": "jss108 jss87"}).find_all("a")
    errro_url = ""
    error = []
    apply_urls = ""
    data_list = []
    driver2 = webdriver.Chrome(executable_path=driver_location, chrome_options=options)
    for j in data:
        dic = {
            "company_name": "",
            "job_title": "",
            "apply_url": "",
            "release_date": "",
            "skill": "",
            "location": "",
            "image": "",
            "scraper": "Sky Worker",
            "company_url": "",
        }
        try:
            apply_urls = applly_url + j["href"]
            if True:
                title = j.find("div", attrs={"class": "jss113"}).span.string.strip()
                company = j.find("div", attrs={"class": "jss116"}).span.string.strip()
                driver2.get(apply_urls)
                html_context2 = driver2.page_source
                soup2 = BeautifulSoup(html_context2, "html5lib")
                skill = (
                    soup2.find_all("div", attrs={"class": "jss94"})[-1].find_all("div")[1].string
                )
                location = soup2.find_all("div", attrs={"class": "MuiAccordionDetails-root"})[
                    0
                ].text
                try:
                    image = j.find("img", attrs={"class": "jss119"})["src"]
                    dic["image"] = image
                except:
                    pass

                dic["company_name"] = company
                dic["job_title"] = title
                dic["apply_url"] = apply_urls
                dic["location"] = location
                dic["skill"] = skill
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


skywoker()
