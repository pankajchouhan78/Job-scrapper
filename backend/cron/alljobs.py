import requests
from bs4 import BeautifulSoup
from selenium import webdriver


def alljobs():
    driver_location = "/usr/bin/chromedriver"
    binary_location = "/usr/bin/google-chrome"
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.binary_location = binary_location

    driver = webdriver.Chrome(executable_path=driver_location, chrome_options=options)
    url = "https://allremote.jobs/remote-jobs?q=%22python%22&roles=[%22Full%20Stack%20Programming%22,%22Frontend%20Programming%22,%22Backend%20Programming%22]"
    driver.get(url)
    html_content = driver.page_source
    applly_url = "https://allremote.jobs"
    soup = BeautifulSoup(html_content, "html5lib")
    errro_url = ""
    error = []
    data = soup.find_all("div", attrs={"class", "w-full mb-4 hover:cursor-pointer"})
    li = ["a day ago", "1 day ago", "2 days ago", "3 days ago", "4 days ago"]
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
            "scraper": "All Remote",
            "company_url": "",
        }

        try:
            apply_urls = applly_url + i.find("a")["href"]
            date = i.find("div", attrs={"id": "time-overlap"}).string
            if (
                date in li
                or not any(chr.isdigit() for chr in date)
                and "year" not in date
                and "month" not in date
            ):
                company = i.find(
                    "h4",
                    attrs={"class": "text-base mr-2 text-gray-700 font-medium sm:font-semibold"},
                ).string
                title = i.find(
                    "h3",
                    attrs={
                        "class": "mb-2 text-xl break-all font-medium sm:font-semibold text-slate-800"
                    },
                ).string
                skill = ""
                for j in i.find("div", attrs={"id": "tag-list"}).find_all("a"):
                    skill += j.div.string + "," + " "
                dic["company_name"] = company
                dic["job_title"] = title
                dic["apply_url"] = apply_urls
                dic["skill"] = skill
                dic["release_date"] = date
                try:
                    image = i.find("img")["src"]
                    dic["image"] = image
                except:
                    pass
                try:
                    location = i.find(
                        "div",
                        attrs={
                            "class": "flex flex-row justify-start items-center text-xs sm:text-sm text-primary-500 mt-2"
                        },
                    ).text
                    dic["location"] = location
                except:
                    pass
                data_list.append(dic)
        except Exception as e:
            pass
    driver.close()
    import json

    if data_list:
        json_data = json.dumps(data_list)
        headers = {"Content-Type": "application/json"}
        response = requests.post(
            "https://localhost:8000/scraping/alljobs/", data=json_data, headers=headers
        )


# alljobs()
