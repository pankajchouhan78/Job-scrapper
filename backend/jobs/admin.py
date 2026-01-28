import os
from datetime import datetime

from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import *  # noqa: F403, F405


class FindJobFilter(admin.SimpleListFilter):
    title = _("Job Filter By Languages ")
    parameter_name = "Languages"

    def lookups(self, request, model_admin):
        return [
            ("python", _("python")),
            ("django", _("django")),
            ("full stack developer", _("full stack developer")),
            ("backend developer", _("backend developer")),
            ("frontend developer", _("frontend  developer")),
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(job_title__icontains=self.value())


class AdminJob(admin.ModelAdmin):
    list_display = [
        "company_name",
        "job_title",
        "skill",
        "apply_urls",
        "post_date",
        "release_date",
        "expire_date",
        "scrapped_date",
        "status",
        "location",
        "scrapper",
        "users",
        "deactivated",
    ]
    change_list_template = "admin/model/change_list.html"
    ordering = ["-scrapped_date"]
    list_filter = ["scrapper", FindJobFilter, "scrapped_date"]
    list_editable = ["status", "deactivated"]
    list_per_page = 20
    search_fields = ["job_title"]

    def get_queryset(self, request):
        queryset = super().get_queryset(request)

        # Modify the queryset based on the value of the boolean field
        queryset = queryset.filter(deactivated=False)

        return queryset

    def users(self, obj):
        # Note: Job model doesn't have applied_from field
        # This method returns empty string for now
        # TODO: Add proper relationship if needed
        return ""
        # return ",".join([i.name for i in obj.applied_from.all()])
        # return mark_safe('<select>{}</select>'.format(''.join(f'<option value={users.name}>{users.name}</option>' for users in obj.applied_from.all())))

    def post_date(self, obj):
        li = ["a day ago", "1 day ago", "2 days ago", "3 days ago", "4 days ago"]
        try:

            days = "".join(list(filter(lambda x: x.isdigit(), obj.release_date.split())))
            day = int(days) if days else 0
            if "hour" in obj.release_date:
                date = (datetime.now().date() - obj.scrapped_date.date()).days
                if date >= 1:
                    if date > 30:
                        return f"{date//30} months ago+"
                    else:
                        return f"{date} days ago"
                else:
                    return f"{(datetime.now().hour - obj.scrapped_date.hour)+day} hours ago"
            elif (
                "days" in obj.release_date
                or "day" in obj.release_date
                or "Just" in obj.release_date
                or "New" in obj.release_date
                or "Actively" in obj.release_date
            ):
                date = (datetime.now().date() - obj.scrapped_date.date()).days
                # days = (obj.scrapped_date.date() - datetime.now().date()).days()
                if (date + day) > 30:
                    return f"{(date + day) // 30} months ago+"
                elif "a day" in obj.release_date:
                    return f"{day + date + 1} days ago"
                else:
                    return f"{day + date} days ago"
            elif "a month" in obj.release_date:
                day = day if day else 1
                date = (datetime.now().date() - obj.scrapped_date.date()).days
                return f"{(day + date)//30+1} months ago+"
            elif "month" in obj.release_date:
                day = day if day else 1
                date = (datetime.now().date() - obj.scrapped_date.date()).days
                return f"{(day + date)//30} months ago+"
            else:
                try:
                    date_formate = (
                        datetime.now().date()
                        - datetime.strptime(obj.release_date, "%d %b %Y").date()
                    )
                    if date_formate.days > 30:
                        return f"{date_formate.days//30} months ago"
                    else:
                        return f"{date_formate.days} days ago"
                except Exception:
                    try:
                        date_formate = (
                            datetime.now().date()
                            - datetime.strptime(obj.release_date, "%b. %d, %Y").date()
                        )
                        if date_formate.days > 30:
                            return f"{date_formate.days//30} months ago"
                        else:
                            return f"{date_formate.days} days ago"
                    except Exception:
                        try:
                            date_formate = (
                                datetime.now().date()
                                - datetime.strptime(obj.release_date, "%B %d, %Y").date()
                            )
                            if date_formate.days > 30:
                                return f"{date_formate.days//30} months ago"
                            else:
                                return f"{date_formate.days} days ago"
                        except Exception:
                            try:

                                if datetime.strptime(obj.release_date, "%b %d").date():
                                    date_formate = (
                                        datetime.now().date()
                                        - datetime.strptime(
                                            obj.release_date
                                            + " "
                                            + str(obj.scrapped_date.date().year),
                                            "%b %d %Y",
                                        ).date()
                                    )
                                    if date_formate.days > 30:
                                        return f"{date_formate.days//30} months ago"
                                    else:
                                        return f"{date_formate.days} days ago"
                            except Exception:
                                try:
                                    date_formate = (
                                        datetime.now().date()
                                        - datetime.strptime(obj.release_date, "%d %B %Y").date()
                                    )
                                    if date_formate.days > 30:
                                        return f"{date_formate.days//30} months ago"
                                    else:
                                        return f"{date_formate.days} days ago"
                                except Exception:
                                    try:
                                        date_formate = (
                                            datetime.now().date()
                                            - datetime.strptime(obj.release_date, "%m/%d/%Y").date()
                                        )
                                        if date_formate.days > 30:
                                            return f"{date_formate.days//30} months ago"
                                        else:
                                            return f"{date_formate.days} days ago"
                                    except Exception:
                                        li = obj.release_date
                                        li = []
                                        dates = (
                                            datetime.now().date() - obj.scrapped_date.date()
                                        ).days
                                        for i in range(1, len(obj.release_date)):
                                            if (
                                                li != len(li) - 1
                                                and li[i - 1].isdigit()
                                                and li[i] == "d"
                                            ):
                                                li.append(li[i - 1])

                                        li = "".join(li)
                                        total_day = int(days) if li else 0
                                        if (dates + total_day) > 30:
                                            return f"{(dates + total_day) // 30} months ago+"
                                        else:
                                            return f"{total_day + dates} days ago"

        except Exception:
            return obj.release_date

    def expire_date(self, obj):
        if obj.expired:
            if "day" in obj.expired:
                days = "".join(list(filter(lambda x: x.isdigit(), obj.expired.split())))
                day = int(days) if days else 0
                date = (datetime.now().date() - obj.scrapped_date.date()).days
                if day - date == 0:
                    return "Expires Today"
                elif day - date < 0:
                    obj.deactivated = True
                else:
                    return f"Expires in {day - date} days"
        return obj.expired


admin.site.register(Job, AdminJob)
admin.site.register(Scrapper)


class CronAdmin(admin.ModelAdmin):
    list_display = ["name", "is_completed", "data", "created_at"]
    list_filter = ["name"]


admin.site.register(Cron, CronAdmin)


# ============================================================================
# ADMIN FOR JOB POSTINGS & APPLICATIONS (from core app)
# ============================================================================

admin.site.register(SkillsModel)


class Jobapplicationadmin(admin.ModelAdmin):
    model = Jobapplication
    list_display = [
        "full_name",
        "email",
        "phone_number",
        "job",
        "experience_type",
        "created_date",
        "embed_pdf",
    ]
    search_fields = ["full_name", "email", "job"]
    change_list_template = "admin/model/core/change_list.html"

    def embed_pdf(self, obj):
        try:
            ts = obj.resume.url
            file_extension = os.path.splitext(obj.resume.url)[1].lower()
            valid_extensions = [".pdf"]
            if file_extension in valid_extensions:
                html = f"""
                <div style="position: relative; float: left;">
                <iframe src="{obj.resume.url}" width="200px" height="200px" frameborder="2" type="application/pdf" id="popup_image"></iframe>
                <div style="top: 0; width: 100%; height: 100%; position: absolute; cursor: pointer" onclick="openfunction('{ts}')"></div>
                </div>
                """
                formatted_html = format_html(html)
                return formatted_html
            else:
                return "Only Pdf/Doc/Docx file Support"

        except Exception:
            pass

    embed_pdf.short_description = "File/Image"


admin.site.register(Jobapplication, Jobapplicationadmin)
admin.site.register(JobPosting)
