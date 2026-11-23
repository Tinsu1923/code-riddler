from django.urls import path
from . import views
from .leaderboard import leaderboard, weekly_leaderboard
urlpatterns = [
    path("weekly/<int:pk>/leaderboard/", weekly_leaderboard, name="weekly_leaderboard"),
    path("flags/<int:pk>/review/", views.review_flag, name="review_flag"),
    path("challenges/<int:pk>/edit/", views.create_challenge, name="edit_challenge"),
    path("challenges/<int:pk>/report/", views.report_challenge, name="report_challenge"),
    path("leaderboard/", leaderboard, name="leaderboard"),
    path("", views.home, name="home"),
    path("challenges/", views.browse, name="browse"),
    path("challenges/new/", views.create_challenge, name="create_challenge"),
    path("challenges/<int:pk>/", views.challenge_detail, name="challenge_detail"),
    path("challenges/<int:pk>/start/", views.start, name="start"),
    path("challenges/<int:pk>/delete/", views.delete_challenge, name="delete_challenge"),
    path("attempts/<int:pk>/", views.solve, name="solve"),
    path("attempts/<int:pk>/action/", views.action, name="action"),
    path("weekly/", views.weekly, name="weekly"),
    path("weekly/<int:pk>/start/", views.start_weekly, name="start_weekly"),
]
