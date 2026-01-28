"""
Test script for AllJobs API endpoint
Tests if jobs are being scraped and stored correctly
"""
import json
import requests

# Test data - simulating scraped jobs
test_jobs_data = [
    {
        "scraper": "test_scraper",
        "company_name": "Google",
        "job_title": "Senior Python Developer",
        "apply_url": "https://careers.google.com/jobs/test-123",
        "release_date": "2 days ago",
        "image": "https://www.google.com/images/branding/googlelogo/1x/googlelogo_color_272x92dp.png",
        "location": "Remote, USA",
        "skill": "Python, Django, REST API, PostgreSQL",
        "company_url": "https://www.google.com",
        "salary": "$120k - $180k",
        "employment_type": "Full-time"
    },
    {
        "scraper": "test_scraper",
        "company_name": "Microsoft",
        "job_title": "Backend Developer - Python",
        "apply_url": "https://careers.microsoft.com/jobs/test-456",
        "release_date": "1 day ago",
        "image": "https://img-prod-cms-rt-microsoft-com.akamaized.net/cms/api/am/imageFileData/RE1Mu3b",
        "location": "Seattle, WA",
        "skill": "Python, FastAPI, Azure, Docker",
        "company_url": "https://www.microsoft.com",
        "salary": "$130k - $190k",
        "employment_type": "Full-time"
    },
    {
        "scraper": "test_scraper",
        "company_name": "Amazon",
        "job_title": "Full Stack Python Developer",
        "apply_url": "https://amazon.jobs/en/jobs/test-789",
        "release_date": "3 hours ago",
        "image": "https://m.media-amazon.com/images/G/01/amazoncareers/amazon_logo.png",
        "location": "Austin, TX",
        "skill": "Python, Django, React, AWS",
        "company_url": "https://www.amazon.com",
        "salary": "$140k - $200k",
        "employment_type": "Full-time"
    }
]

def test_alljobs_api():
    """Test the AllJobs API endpoint"""
    
    api_url = "http://127.0.0.1:8000/scraping/alljobs/"
    
    print("=" * 60)
    print("Testing AllJobs API Endpoint")
    print("=" * 60)
    print(f"\nAPI URL: {api_url}")
    print(f"Sending {len(test_jobs_data)} test jobs...\n")
    
    headers = {"Content-Type": "application/json"}
    
    try:
        # Send POST request
        response = requests.post(
            api_url,
            data=json.dumps(test_jobs_data),
            headers=headers,
            timeout=30
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}\n")
        
        if response.status_code in [200, 201]:
            print("✅ SUCCESS! Jobs posted successfully!")
            
            # Try to parse JSON response
            try:
                response_data = response.json()
                print(f"\nResponse Details:")
                print(f"  - Jobs Created: {response_data.get('jobs_created', 'N/A')}")
                print(f"  - Jobs Skipped: {response_data.get('jobs_skipped', 'N/A')}")
            except:
                pass
                
        else:
            print("❌ FAILED! Error posting jobs")
            
    except requests.exceptions.ConnectionError:
        print("❌ ERROR: Could not connect to server!")
        print("Make sure Django server is running on http://127.0.0.1:8000")
        print("\nTo start server, run:")
        print("  python manage.py runserver")
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
    
    print("\n" + "=" * 60)
    print("Test Complete")
    print("=" * 60)
    print("\nTo verify jobs were stored:")
    print("1. Go to: http://127.0.0.1:8000/admin/jobs/job/")
    print("2. Login with admin credentials")
    print("3. Check if test jobs are listed")

if __name__ == "__main__":
    test_alljobs_api()

