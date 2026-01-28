"""
Verify that jobs are stored in database
"""
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'jobscraper.settings')
django.setup()

from jobs.models import Job, Scrapper

def verify_jobs():
    """Verify jobs in database"""
    
    print("=" * 70)
    print("DATABASE VERIFICATION - Jobs Stored")
    print("=" * 70)
    
    # Get all scrapers
    scrapers = Scrapper.objects.all()
    print(f"\n📊 Total Scrapers: {scrapers.count()}")
    for scraper in scrapers:
        print(f"   - {scraper.name} (Active: {scraper.is_active})")
    
    # Get all jobs
    all_jobs = Job.objects.all().order_by('-scrapped_date')
    print(f"\n📋 Total Jobs in Database: {all_jobs.count()}")
    
    if all_jobs.count() > 0:
        print("\n" + "=" * 70)
        print("LATEST JOBS:")
        print("=" * 70)
        
        for idx, job in enumerate(all_jobs[:10], 1):  # Show latest 10 jobs
            print(f"\n{idx}. {job.job_title or 'No Title'}")
            print(f"   Company: {job.company_name or 'N/A'}")
            print(f"   Location: {job.location or 'N/A'}")
            print(f"   Skills: {job.skill or 'N/A'}")
            print(f"   Apply URL: {job.apply_url}")
            print(f"   Scraper: {job.scrapper.name if job.scrapper else 'N/A'}")
            print(f"   Posted: {job.release_date or 'N/A'}")
            print(f"   Scraped: {job.scrapped_date.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   Status: {'Active' if job.status else 'Inactive'}")
            print(f"   Deactivated: {'Yes' if job.deactivated else 'No'}")
    
    # Get test scraper jobs
    test_scraper = Scrapper.objects.filter(name='test_scraper').first()
    if test_scraper:
        test_jobs = Job.objects.filter(scrapper=test_scraper)
        print(f"\n" + "=" * 70)
        print(f"TEST SCRAPER JOBS: {test_jobs.count()}")
        print("=" * 70)
        
        for idx, job in enumerate(test_jobs, 1):
            print(f"\n{idx}. {job.job_title}")
            print(f"   Company: {job.company_name}")
            print(f"   Location: {job.location}")
            print(f"   URL: {job.apply_url}")
    
    print("\n" + "=" * 70)
    print("✅ VERIFICATION COMPLETE")
    print("=" * 70)
    
    # Summary
    print("\n📊 SUMMARY:")
    print(f"   Total Scrapers: {scrapers.count()}")
    print(f"   Total Jobs: {all_jobs.count()}")
    print(f"   Active Jobs: {all_jobs.filter(status=True).count()}")
    print(f"   Inactive Jobs: {all_jobs.filter(status=False).count()}")
    print(f"   Deactivated Jobs: {all_jobs.filter(deactivated=True).count()}")
    
    return all_jobs.count()

if __name__ == "__main__":
    verify_jobs()

