from django.shortcuts import HttpResponse
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Job, Scrapper


class AllJObs(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        try:
            data = request.data

            # Validate data is a list and not empty
            if not isinstance(data, list) or len(data) == 0:
                return Response(
                    {"error": "Invalid data format. Expected a non-empty list."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get or create scraper from first item
            scraper_name = data[0].get("scraper")
            if not scraper_name:
                return Response(
                    {"error": "Scraper name is required in the first item."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            scraper, created = Scrapper.objects.get_or_create(name=scraper_name)

            jobs_created = 0
            jobs_skipped = 0

            for i in data:
                # Check if job already exists
                apply_url = i.get("apply_url")
                if not apply_url:
                    jobs_skipped += 1
                    continue

                old_job = Job.objects.filter(apply_url=apply_url).exists()
                if not old_job:
                    job = Job.objects.create(
                        company_name=i.get("company_name", ""),
                        job_title=i.get("job_title", ""),
                        apply_url=apply_url,
                        scrapper=scraper,
                    )
                    # Update optional fields
                    if i.get("release_date"):
                        job.release_date = i["release_date"]
                    if i.get("image"):
                        job.company_logo = i["image"]
                    if i.get("location"):
                        job.location = i["location"]
                    if i.get("skill"):
                        job.skill = i["skill"]
                    if i.get("company_url"):
                        job.company_url = i["company_url"]
                    job.save()
                    jobs_created += 1
                else:
                    jobs_skipped += 1

            return Response({
                "status": "success",
                "jobs_created": jobs_created,
                "jobs_skipped": jobs_skipped
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {"error": f"An error occurred: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
