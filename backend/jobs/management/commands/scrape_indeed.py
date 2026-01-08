import os
import sys

from django.core.management.base import BaseCommand

current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
cron_dir = os.path.join(backend_dir, "cron")
if cron_dir not in sys.path:
    sys.path.insert(0, cron_dir)

from indeed import scrape_indeed_jobs


class Command(BaseCommand):
    help = "Scrape Indeed jobs"

    def add_arguments(self, parser):
        parser.add_argument("--headless", action="store_true", default=True)
        parser.add_argument("--no-headless", action="store_false", dest="headless")
        parser.add_argument(
            "--days", type=int, default=15, help="Number of days to look back (default: 15)"
        )
        parser.add_argument("--query", type=str, default="python developer", help="Search query")
        parser.add_argument(
            "--location", type=str, default="Indore, Madhya Pradesh", help="Location for job search"
        )
        parser.add_argument(
            "--country",
            type=str,
            default="in",
            help='Country code (e.g., "in" for India, "us" for USA)',
        )
        parser.add_argument(
            "--radius", type=int, default=50, help="Search radius in km (default: 50)"
        )
        parser.add_argument(
            "--job-type",
            type=str,
            default=None,
            help="Job types: fulltime, parttime, contract, temporary, internship (comma-separated)",
        )
        parser.add_argument(
            "--remote-type", type=str, default=None, help="Remote type: remote, hybrid, onsite"
        )
        parser.add_argument(
            "--max-pages",
            type=int,
            default=5,
            help="Maximum number of pages to scrape (default: 5)",
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(self.style.SUCCESS("Indeed Job Scraper with Pagination"))
        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(f"Query: {options['query']}")
        self.stdout.write(f"Days: {options['days']}")
        self.stdout.write(f"Location: {options['location']}")
        self.stdout.write(f"Country: {options['country']}")
        self.stdout.write(f"Radius: {options['radius']} km")
        self.stdout.write(f"Job Type: {options['job_type'] or 'All'}")
        self.stdout.write(f"Remote Type: {options['remote_type'] or 'All'}")
        self.stdout.write(f"Max Pages: {options['max_pages']}")
        self.stdout.write(f"Headless: {options['headless']}")
        self.stdout.write("Starting scraper...")

        result = scrape_indeed_jobs(
            query=options["query"],
            days=options["days"],
            location=options["location"],
            headless=options["headless"],
            country=options["country"],
            radius=options["radius"],
            job_type=options["job_type"],
            remote_type=options["remote_type"],
            max_pages=options["max_pages"],
        )

        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(self.style.SUCCESS("Results"))
        self.stdout.write(self.style.SUCCESS("=" * 70))

        if result["success"]:
            self.stdout.write(self.style.SUCCESS(f"✅ {result['message']}"))
            self.stdout.write(f"Jobs found: {result['jobs_found']}")
            self.stdout.write(f"Jobs saved: {result['jobs_saved']}")
            self.stdout.write(f"Pages processed: {result.get('pages_processed', 1)}")
        else:
            self.stdout.write(self.style.ERROR(f"❌ {result['message']}"))
            if result.get("error") == "BLOCKED":
                self.stdout.write(
                    self.style.WARNING("\n� Indeed is blocking. Use Indeed API or other scrapers.")
                )

        self.stdout.write(self.style.SUCCESS("=" * 70))
