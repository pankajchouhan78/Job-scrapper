import time

import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By


def linkedin():
    driver_location = "/usr/bin/chromedriver"
    # driver_location = r"C:\\Users\\developer\\OneDrive\\Documents\\Programs"
    binary_location = "/usr/bin/google-chrome"
    options = webdriver.ChromeOptions()
    # options.add_argument("--headless")
    # options.add_argument("--start-maximized")
    # options.add_argument("--window-size=1920,1080")
    # options.add_argument('--no-sandbox')
    # options.add_argument("--disable-dev-shm-usage")
    options.binary_location = binary_location

    driver = webdriver.Chrome(executable_path=driver_location)  # ,chrome_options=options)
    driver.maximize_window()
    driver.implicitly_wait(10)
    driver.get("https://linkedin.com")
    time.sleep(4)
    # driver.find_element(By.XPATH,"//input[@name='session_key']")
    username = driver.find_element(By.XPATH, "//input[@name='session_key']")
    password = driver.find_element(By.XPATH, "//input[@name='session_password']")
    username.send_keys("deependrasinghv4@gmail.com")
    password.send_keys("Developer@12")
    time.sleep(4)
    submit = driver.find_element(By.XPATH, "//button[@type='submit']").click()
    time.sleep(4)
    driver.get("https://www.linkedin.com/company/lever-/posts/?feedView=all")
    time.sleep(4)

    start = time.time()
    scroll_pause_time = 1
    screen_height = driver.execute_script("return window.screen.height;")
    i = 1

    while True:
        # scroll one screen height each time
        driver.execute_script(
            "window.scrollTo(0, {screen_height}*{i});".format(screen_height=screen_height, i=i)
        )
        i += 1
        time.sleep(3)
        # update scroll height each time after scrolled, as the scroll height can change after we scrolled the page
        scroll_height = driver.execute_script("return document.body.scrollHeight;")
        # Break the loop when the height we need to scroll to is larger than the total scroll height
        if (screen_height) * i > scroll_height:
            break

    html_content = driver.page_source
    soup = BeautifulSoup(html_content, "html5lib")
    # data = soup.find_all('div',attrs={'class':'update-components-text relative feed-shared-update-v2__commentary'}
    data = soup.find_all("a", attrs={"data-entity-type": "MINI_COMPANY"})
    dic = {"links": [], "company_name": []}
    try:
        file_data = pd.read_csv("comopanys.csv")
        name_list = file_data["company_name"].tolist()
    except:
        name_list = []

    for i in data:
        li = i["href"].split("/")
        li2 = [j for j in li if j]
        if li2[-1] not in dic["company_name"] and li2[-1] not in name_list:
            dic["links"].append(i["href"])
            # li.remove("")
            dic["company_name"].append(li2[-1])

    # data of Player and their performance

    # Make data frame of above data
    df = pd.DataFrame(dic)

    # append data frame to CSV file
    df.to_csv("comopanys.csv", mode="a", index=False, header=False)
    driver.close()


linkedin()
