from django.urls import path

from . import views

urlpatterns = [
    path("alljobs/", views.AllJObs.as_view(), name="alljobs"),
]
