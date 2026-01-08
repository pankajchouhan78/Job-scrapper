"""
Django management command to scrape Arc.dev jobs
"""

import os
import sys

from django.core.management.base import BaseCommand

# Add cron directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
cron_dir = os.path.join(backend_dir, "cron")
if cron_dir not in sys.path:
    sys.path.insert(0, cron_dir)

from arc import scrape_arc_jobs


class Command(BaseCommand):
    help = "Scrape Arc.dev jobs"

    def add_arguments(self, parser):
        parser.add_argument(
            "--headless",
            action="store_true",
            default=True,
            help="Run browser in headless mode (default: True)",
        )
        parser.add_argument(
            "--no-headless",
            action="store_false",
            dest="headless",
            help="Run browser in visible mode",
        )
        parser.add_argument(
            "--days", type=int, default=7, help="Only get jobs from last N days (default: 7)"
        )
        parser.add_argument(
            "--query",
            type=str,
            default="python",
            help="Search query: python, django, etc. (default: python)",
        )
        parser.add_argument(
            "--max-pages",
            type=int,
            default=3,
            help="Maximum number of pages to scrape (default: 3)",
        )

    def handle(self, *args, **options):
        headless = options["headless"]
        days = options["days"]
        query = options["query"]
        max_pages = options["max_pages"]

        self.stdout.write("Starting Arc scraper...")
        self.stdout.write(f"Query: {query}")
        self.stdout.write(f"Days: {days}")
        self.stdout.write(f"Max pages: {max_pages}")
        self.stdout.write(f"Headless: {headless}")
        self.stdout.write("=" * 70)

        # Run scraper
        result = scrape_arc_jobs(query=query, days=days, headless=headless, max_pages=max_pages)

        # Display results
        self.stdout.write("=" * 70)
        self.stdout.write("Results")
        self.stdout.write("=" * 70)

        if result["status"] == "success":
            self.stdout.write(self.style.SUCCESS("✅ Success!"))
            self.stdout.write(f"Jobs found: {result['jobs_found']}")
            self.stdout.write(f"Jobs saved: {result['jobs_saved']}")
            self.stdout.write(f"Pages processed: {result.get('pages_processed', 1)}")
        else:
            self.stdout.write(self.style.ERROR("❌ Error!"))
            self.stdout.write(f"Message: {result.get('message', 'Unknown error')}")

        self.stdout.write("=" * 70)
