from django.shortcuts import HttpResponse
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from .models import Job, Scrapper


class AllJObs(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        data = request.data
        scraper, create = Scrapper.objects.get_or_create(name=data[0]["scraper"])
        for i in data:
            old_job = Job.objects.filter(apply_url=i["apply_url"])
            if not old_job:
                job = Job.objects.create(
                    company_name=i["company_name"],
                    job_title=i["job_title"],
                    apply_url=i["apply_url"],
                    scrapper=scraper,
                )
                if i["release_date"]:
                    job.release_date = i["release_date"]
                if i["image"]:
                    job.company_logo = i["image"]
                if i["location"]:
                    job.location = i["location"]
                if i["skill"]:
                    job.skill = i["skill"]
                if i["company_url"]:
                    job.company_url = i["company_url"]
                job.save()
        return HttpResponse("Done")
