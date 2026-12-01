from django.urls import path

from . import views

app_name = "portfolio"
urlpatterns = [
    path("", views.home, name="home"),
    path("appointments/", views.book, name="book"),
    path("appointments/received/", views.received, name="received"),
    path("privacy/", views.privacy, name="privacy"),
]
