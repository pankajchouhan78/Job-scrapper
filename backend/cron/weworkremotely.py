import requests
from bs4 import BeautifulSoup
from selenium import webdriver


def weworkermotely():
    driver_location = "/usr/bin/chromedriver"
    binary_location = "/usr/bin/google-chrome"
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.binary_location = binary_location
    driver = webdriver.Chrome(executable_path=driver_location, chrome_options=options)
    driver.get("https://weworkremotely.com/remote-jobs/search?utf8=%E2%9C%93&term=Python")
    html_context = driver.page_source
    soup = BeautifulSoup(html_context, "html5lib")
    apply_url = "https://weworkremotely.com"
    all_url = soup.find_all("li", attrs={"class": "view-all"})
    data = soup.find_all("li", attrs={"class": "feature"})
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
            "scraper": "Wework Remotely",
            "company_url": "",
        }
        try:
            anchor = j.findChildren("a", recursive=False)
            apply_urls = apply_url + anchor[0]["href"]
            if True:
                company_type = anchor[0].find_all("span", attrs={"class", "company"})
                company = company_type[0].string
                title = anchor[0].find("span", attrs={"class", "title"}).string
                location = (
                    company_type[1].string
                    + "/"
                    + anchor[0].find("span", attrs={"class", "region company"}).string
                )
                if anchor[0].find("span", attrs={"class", "featured"}):
                    driver2 = webdriver.Chrome(
                        executable_path=driver_location, chrome_options=options
                    )
                    driver2.get(apply_urls)
                    html_context2 = driver2.page_source
                    soup2 = BeautifulSoup(html_context2, "html5lib")
                    date = soup2.find(
                        "div", attrs={"class": "listing-header-container"}
                    ).h3.time.string
                    driver2.quit()
                else:
                    date = anchor[0].find("span", attrs={"class": "date"}).time.string
                try:
                    image = j.find("div", attrs={"class": "tooltip"}).a.div["style"][21:-1]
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


weworkermotely()
