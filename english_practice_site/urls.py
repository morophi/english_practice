from django.urls import path

from practice import views


urlpatterns = [
    path("", views.index),
    path("help", views.help_page),
    path("api/config", views.config_api),
    path("api/state", views.state_api),
    path("api/generate", views.generate_api),
    path("api/check", views.check_api),
    path("styles.css", views.static_file),
    path("app.js", views.static_file),
]
