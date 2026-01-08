from datetime import datetime, timedelta


class UrlConstants:
    ALL_JOBS_BASE_URL = ""
    ALL_JOBS_FILTER = ""
    ARC_BASE_URL = ""
    ARC_FILTER = ""
    CAREERJET_BASE_URL = "https://www.careerjet.com"
    CAREERJET_FILTER = "/jobs?s=python+developer&l=USA&nw=7&cp=f"
    DICEJOB_BASE_URL = "https://www.dice.com"
    DICEJOB_FILTER = '/jobs?filters.postedDate=THREE&filters.workplaceTypes=Remote&adminDistrictCode=OR&countryCode=US&"latitude=43.0059455&location=Remote%2C+OR+97458%2C+USA&locationPrecision=City&longitude=-123.8925908&"q=python'
    FLEXJOB_BASE_URL = "https://www.flexjobs.com"
    FLEXJOB_FILTER = "/search?remoteoptions=100%25%20Remote%20Work&searchkeyword=Python%20Developer&boostbenefits=Paid%20Illness%20Leave&jobschedules=Full-Time&categories=165&joblocations=remote&anywhereinworld=1&anywhereinus=1&loc.latlng=0%2C0&loc.radius=30&useclocation=true&sortbyposteddate=true&careerlevel=Experienced&jobtypes=Employee&jobtypes=Freelance"
    GLASSDOOR_BASE_URL = "https://www.glassdoor.co.in"
    GLASSDOOR_FILTER = "/Job/remote-python-remote-job-jobs-SRCH_IL.0,6_IS12563_KO7,24.htm?suggestCount=0&suggestChosen=false&clickSource=searchBtn&typedKeyword=python%2520remote%2520job&typedLocation=Remote&context=Jobs&dropdown=0"
    INDEED_BASE_URL = "https://www.indeed.com"
    INDEED_FILTER = "/jobs?q=python+developer&l=&fromage=3&sc=0kf%3Aattr%28DSQF7%29%3B&from=searchOnDesktopSerp&vjk=1e68658c3e9a1166"
    JOBBYWORKABLE_BASE_URL = "https://jobs.workable.com"
    JOBBYWORKABLE_FILTER = (
        "/search?query=python&remote=true&workplace=remote&day_range=1&experience=mid_senior_level"
    )
    JOBGETHER_BASE_URL = "https://jobgether.com"
    JOBGETHER_FILTER = "/remote-jobs/python?experience=mid-level-2-5-years&experience=senior-5-10-years&languages=en&page="
    PYTHONORG_BASE_URL = "https://www.python.org"
    PYTHONORG_FILTER = "/jobs/type/back-end/"
    REMOTEOK_BASE_URL = "https://remoteok.com"
    REMOTEOK_FILTER = "/remote-python-jobs?location=Worldwide&order_by=date"
    REMOTEPYTHON_BASE_URL = "https://www.remotepython.com"
    REMOTEPYTHON_FILTER = "/jobs/?q=django"
    SIMPLYHIRED_BASE_URL = "https://www.simplyhired.co.in"
    SIMPLYHIRED_FILTER = "/search?q=python+full+stack+developer&l=Remote&sr=0&t=7&mip=1545000"
    SKIPTHEDRIVER_BASE_URL = "https://www.skipthedrive.com"
    SKIPTHEDRIVER_FILTER = "/?s=python+"
    ZIPRECRUITER_BASE_URL = "https://www.ziprecruiter.com"
    ZIPRECRUITER_FILTER = (
        "/jobs-search?search=python&location=Remote+%28USA%29&radius=25&days=5&page=1"
    )


class Constants:
    OUR_SKILLS = [
        # --- Core Languages ---
        "python",
        "java",
        "javascript",
        "typescript",
        "c++",
        " ai ",
        "artificial intelligence",
        "ai/ml",
        " ml ",
        "machine learning",
        "langchain",
        "analytics",
        # --- Python Frameworks ---
        "django",
        "flask",
        "fastapi",
        "tornado",
        "pandas",
        # --- JavaScript / Node.js Frameworks ---
        "nodejs",
        "expressjs",
        "nestjs",
        # --- Frontend Frameworks ---
        "react",
        "nextjs",
        "vuejs",
        "angular",
        # --- Databases ---
        "sql",
        "mysql",
        "postgresql",
        "sqlite",
        "mongodb",
        "redis",
        # --- Cloud & DevOps ---
        "aws",
        "amazon web services",
        "azure",
        "microsoft azure",
        "gcp",
        "docker",
        "kubernetes",
        "jenkins",
        "git",
        "github",
        "gitlab",
        "devops",
        # --- Tools & Other Skills ---
        "linux",
        "bash",
        "restapi",
        "graphql",
        "html",
        "css",
        "json",
        "api development",
        "microservices",
    ]

    POSIBLE_POSTED_DATES = [
        # Hour formats
        "just now",
        "posted just now",
        "now",
        "1h",
        "2h",
        "3h",
        "4h",
        "5h",
        "6h",
        "7h",
        "8h",
        "9h",
        "10h",
        "11h",
        "12h",
        "13h",
        "14h",
        "15h",
        "16h",
        "17h",
        "18h",
        "19h",
        "20h",
        "21h",
        "22h",
        "23h",
        "24h",
        "1 hour ago",
        "2 hours ago",
        "3 hours ago",
        "4 hours ago",
        "5 hours ago",
        "6 hours ago",
        "7 hours ago",
        "8 hours ago",
        "9 hours ago",
        "10 hours ago",
        "11 hours ago",
        "12 hours ago",
        "13 hours ago",
        "14 hours ago",
        "15 hours ago",
        "16 hours ago",
        "17 hours ago",
        "18 hours ago",
        "19 hours ago",
        "20 hours ago",
        "21 hours ago",
        "22 hours ago",
        "23 hours ago",
        "24 hours ago",
        # Day formats
        "today",
        "posted today",
        "a day ago",
        "1 day ago",
        "2 days ago",
        "3 days ago",
        "4 days ago",
        "5 days ago",
        "6 days ago",
        "7 days ago",
        "8 days ago",
        "9 days ago",
        "10 days ago",
        # Week formats
        "1 week ago",
        "2 weeks ago",
        "3 weeks ago",
        # International shorthand
        "1d",
        "2d",
        "3d",
        "4d",
        "5d",
        "6d",
        "7d",
        "8d",
        "1wk",
        "2wk",
        "3wk",
        "posted 1d ago",
        "posted 2d ago",
        "posted 3d ago",
        "posted 4d ago",
        # Other common real-world formats
        "recently posted",
        "posted recently",
        "just posted",
        "active today",
        "active 1 day ago",
        "posted this week",
    ]

    POSIBLE_POSTED_DATE_TODAY = [
        "today",
        "posted today",
        "just now",
        "posted just now",
        "now",
        "recently posted",
        "posted recently",
        "just posted",
        "right now",
        "moment ago",
        "moments ago",
        "seconds ago",
    ]

    MONTH_CORRECTION_MAP = {
        # January
        "Jan": "Jan",
        "Jan.": "Jan",
        "Janu": "Jan",
        "Janu.": "Jan",
        "Janua": "Jan",
        "Jana": "Jan",
        # February
        "Feb": "Feb",
        "Feb.": "Feb",
        "Febr": "Feb",
        "Febru": "Feb",
        # March
        "Mar": "Mar",
        "Mar.": "Mar",
        "Marc": "Mar",
        "March": "Mar",
        "March march": "Mar",
        # April
        "Apr": "Apr",
        "Apr.": "Apr",
        "Apl": "Apr",
        "April": "Apr",
        # May
        "May": "May",
        "May.": "May",
        # June
        "Jun": "Jun",
        "Jun.": "Jun",
        "June": "Jun",
        # July
        "Jul": "Jul",
        "Jul.": "Jul",
        "July": "Jul",
        # August
        "Aug": "Aug",
        "Aug.": "Aug",
        "August": "Aug",
        # September
        "Sep": "Sep",
        "Sep.": "Sep",
        "Sept": "Sep",
        "Sept.": "Sep",
        "September": "Sep",
        # October
        "Oct": "Oct",
        "Oct.": "Oct",
        "October": "Oct",
        # November
        "Nov": "Nov",
        "Nov.": "Nov",
        "November": "Nov",
        # December
        "Dec": "Dec",
        "Dec.": "Dec",
        "December": "Dec",
    }

    RECORD = {
        "company_name": "",
        "job_title": "",
        "apply_url": "",
        "release_date": "",
        "skill": "",
        "location": "",
        "scraper": "",
        "image": "",
        "company_url": "",
        "salary": "",
        "employment_type": "",
    }

    YESTERDAY = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    PAGE_LOAD_WAIT = 8
    JOB_WAIT_TIMEOUT = 12
    MAX_CHALLENGE_RETRIES = 5
    CHALLENGE_BACKOFF = 5
    HEADERS = {"Content-Type": "application/json"}
    DRIVER_LOCATION = r"C:\Tools\chromedriver\chromedriver-win64\chromedriver.exe"
    BINARY_LOCATION = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    JOB_POST_API_LOCAL = "http://127.0.0.1:8000/scraping/alljobs/"
    JOB_POST_API_PROD = "https://api.localhost:8000.co/scraping/alljobs/"
