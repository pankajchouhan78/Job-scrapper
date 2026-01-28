import os
import sys

from django.core.management.base import BaseCommand

current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
cron_dir = os.path.join(backend_dir, "cron")
if cron_dir not in sys.path:
    sys.path.insert(0, cron_dir)

from glassdoor import scrape_glassdoor_jobs


class Command(BaseCommand):
    help = "Scrape Glassdoor jobs"

    def add_arguments(self, parser):
        parser.add_argument("--headless", action="store_true", default=True)
        parser.add_argument("--no-headless", action="store_false", dest="headless")
        parser.add_argument("--query", type=str, default="python")
        parser.add_argument("--location", type=str, default="remote")

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(self.style.SUCCESS("Glassdoor Job Scraper"))
        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(
            f"Query: {options['query']}, Location: {options['location']}, Headless: {options['headless']}"
        )
        self.stdout.write("Starting scraper...")

        result = scrape_glassdoor_jobs(
            query=options["query"], location=options["location"], headless=options["headless"]
        )

        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(self.style.SUCCESS("Results"))
        self.stdout.write(self.style.SUCCESS("=" * 70))

        if result["success"]:
            self.stdout.write(self.style.SUCCESS(f"✅ {result['message']}"))
            self.stdout.write(f"Jobs found: {result['jobs_found']}")
            self.stdout.write(f"Jobs saved: {result['jobs_saved']}")
        else:
            self.stdout.write(self.style.ERROR(f"❌ {result['message']}"))
            if result.get("error") in ["BLOCKED", "CLOUDFLARE"]:
                self.stdout.write(
                    self.style.WARNING("\n💡 Glassdoor uses Cloudflare protection which is very difficult to bypass.")
                )
                self.stdout.write(
                    self.style.WARNING("   Try these alternatives:")
                )
                self.stdout.write(
                    self.style.WARNING("   - python manage.py scrape_arc")
                )
                self.stdout.write(
                    self.style.WARNING("   - python manage.py scrape_indeed")
                )
                self.stdout.write(
                    self.style.WARNING("   - python -m cron.alljobs")
                )
                self.stdout.write(
                    self.style.WARNING("   - python -m cron.remotive")
                )

        self.stdout.write(self.style.SUCCESS("=" * 70))
