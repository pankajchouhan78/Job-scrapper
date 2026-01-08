import os
import sys

from django.core.management.base import BaseCommand

current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
cron_dir = os.path.join(backend_dir, "cron")
if cron_dir not in sys.path:
    sys.path.insert(0, cron_dir)

from dice import scrape_dice_jobs


class Command(BaseCommand):
    help = "Scrape Dice jobs"

    def add_arguments(self, parser):
        parser.add_argument("--headless", action="store_true", default=True)
        parser.add_argument("--no-headless", action="store_false", dest="headless")
        parser.add_argument("--days", type=int, default=7)
        parser.add_argument("--query", type=str, default="python")
        parser.add_argument("--location", type=str, default="remote")

    def handle(self, *args, **options):
        headless = options["headless"]
        days = options["days"]
        query = options["query"]
        location = options["location"]

        self.stdout.write(self.style.SUCCESS(f"Starting Dice scraper..."))
        self.stdout.write(f"Query: {query}")
        self.stdout.write(f"Location: {location}")
        self.stdout.write(f"Days: {days}")
        self.stdout.write(f"Headless: {headless}")
        self.stdout.write("=" * 70)

        result = scrape_dice_jobs(query=query, location=location, days=days, headless=headless)

        self.stdout.write("=" * 70)
        self.stdout.write("Results")
        self.stdout.write("=" * 70)

        if result["success"]:
            self.stdout.write(self.style.SUCCESS(f"✅ Success!"))
            self.stdout.write(f"Jobs found: {result['jobs_found']}")
            self.stdout.write(f"Jobs saved: {result['jobs_saved']}")
        else:
            self.stdout.write(self.style.ERROR(f"❌ {result['message']}"))

        self.stdout.write("=" * 70)
