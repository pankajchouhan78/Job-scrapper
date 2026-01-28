import os

import aspose.words as aw
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.html import mark_safe
from django.utils.translation import gettext_lazy as _


class BaseModel(models.Model):
    """Abstract base model with created/updated timestamps"""

    created_date = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_date = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        abstract = True


class SkillsModel(models.Model):
    """Skills for job applications"""

    skills = models.CharField(max_length=255)

    def save(self, *args, **kwargs):
        self.skills = self.skills.capitalize()
        super(SkillsModel, self).save(*args, **kwargs)

    def __str__(self) -> str:
        return self.skills


class JobPosting(BaseModel):
    """Job postings created by the company (renamed from core.Job to avoid conflict)"""

    class Requirement(models.TextChoices):
        PYTHON = "python", _("Python Developer")
        REACT = "react", _("React Developer")

    job_name = models.CharField(max_length=105, null=True, blank=True)
    job_description = models.TextField(null=True, blank=True)
    number_of_openings = models.IntegerField(null=True, blank=True)
    experience_requride = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True
    )
    responsibilities = models.TextField(null=True, blank=True)
    requirement = models.CharField(max_length=12, choices=Requirement.choices, default="python")
    perks_and_benefits = models.TextField(null=True, blank=True)
    skills_required = models.CharField(max_length=100, null=True, blank=True)
    job_status = models.BooleanField(default=True)

    def __str__(self):
        return self.job_name or "Untitled Job"

    class Meta:
        verbose_name = "Job Posting"
        verbose_name_plural = "Job Postings"


class Jobapplication(BaseModel):
    """Job applications from candidates"""

    EXPERIENCE_TYPE = [("fresher", "Fresher"), ("experience", "Experience")]
    INTERVIEW_ROUND = [
        ("apply", "Apply"),
        ("first round", "First Round"),
        ("second round", "Second Round"),
        ("third round", "Third Round"),
        ("rejected", "Rejected"),
        ("selected", "Selected"),
    ]
    EDUCATION_TYPE = [
        ("null", "Null"),
        ("12th", "12th"),
        ("diploma", "Diploma"),
        ("graduation", "Graduation"),
        ("post-graduation", "Post-graduation"),
    ]

    full_name = models.CharField(max_length=120, blank=True, null=True)
    email = models.EmailField(null=True, blank=True)
    phone_number = models.IntegerField(null=True, blank=True)
    resume = models.FileField(upload_to="media")
    job = models.ForeignKey(JobPosting, on_delete=models.SET_NULL, null=True, blank=True)
    experience_type = models.CharField(choices=EXPERIENCE_TYPE, default="fresher", max_length=20)
    year_of_passout = models.CharField(max_length=100, null=True, blank=True)
    expected_salary = models.CharField(max_length=100, null=True, blank=True)
    candidate_status = models.CharField(choices=INTERVIEW_ROUND, default="apply", max_length=20)
    skills_required = models.ManyToManyField(SkillsModel, blank=True)
    education_type = models.CharField(choices=EDUCATION_TYPE, default="null", max_length=20)
    total_experience = models.CharField(max_length=100, null=True, blank=True)

    def __repr__(self):
        return "<Application %s>" % self.email

    class Meta:
        unique_together = ("email", "job")
        verbose_name = "Job Application"
        verbose_name_plural = "Job Applications"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.resume.name.endswith(".doc"):
            doc_path = self.resume.path
            pdf_path = doc_path.replace(".doc", ".pdf")
            doc = aw.Document(doc_path)
            doc.save(pdf_path)
            self.resume.name = "media/" + os.path.basename(pdf_path)
            self.save(update_fields=["resume"])

        if self.resume.name.endswith("docx"):
            docx_path = self.resume.path
            pdf_path = docx_path.replace(".docx", ".pdf")
            docx = aw.Document(docx_path)
            docx.save(pdf_path)
            self.resume.name = "media/" + os.path.basename(pdf_path)
            self.save(update_fields=["resume"])


class Scrapper(models.Model):
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class Job(models.Model):
    scrapper = models.ForeignKey(Scrapper, on_delete=models.SET_NULL, null=True, blank=True)
    company_name = models.CharField(max_length=255, null=True, blank=True)
    job_title = models.CharField(max_length=255, null=True, blank=True)
    email = models.EmailField(max_length=255, null=True, blank=True)
    apply_url = models.URLField(max_length=1000, null=True, blank=True)
    skill = models.TextField(null=True, blank=True)
    release_date = models.CharField(max_length=100, null=True, blank=True)
    company_logo = models.URLField(null=True, blank=True)
    company_url = models.URLField(null=True, blank=True)
    linkedIn_url = models.URLField(null=True, blank=True)
    status = models.BooleanField(default=False)
    scrapped_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    applied_from = models.CharField(max_length=255, null=True, blank=True)
    location = models.CharField(max_length=500, null=True, blank=True)
    expired = models.CharField(max_length=100, null=True, blank=True)
    deactivated = models.BooleanField(default=False)

    def apply_urls(self):
        return mark_safe(
            '<button><a href="{}"  target=_blank>apply</a></button>'.format(self.apply_url)
        )

    apply_urls.short_description = "Apply Url"

    def __str__(self):
        return self.job_title or "Untitled Job"


class Cron(models.Model):
    name = models.CharField(max_length=1000, null=True, blank=True)
    data = models.CharField(max_length=1000, null=True, blank=True)
    apply_url = models.CharField(max_length=1000, null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)
