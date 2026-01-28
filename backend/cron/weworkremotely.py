import requests
from bs4 import BeautifulSoup
from bs4.exceptions import FeatureNotFound

from cron.cron_utils import get_driver


def weworkermotely():
    driver = get_driver(headless=True, return_options=False)
    driver.get("https://weworkremotely.com/remote-jobs/search?utf8=%E2%9C%93&term=Python")
    html_context = driver.page_source
    try:
        soup = BeautifulSoup(html_context, "html5lib")
    except FeatureNotFound:
        soup = BeautifulSoup(html_context, "html.parser")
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
                    driver2 = get_driver(headless=True, return_options=False)
                    driver2.get(apply_urls)
                    html_context2 = driver2.page_source
                    try:
                        soup2 = BeautifulSoup(html_context2, "html5lib")
                    except FeatureNotFound:
                        soup2 = BeautifulSoup(html_context2, "html.parser")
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


weworkermotely()
