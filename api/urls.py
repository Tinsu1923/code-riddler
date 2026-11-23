from django.urls import path
from . import views

urlpatterns = [
    path("profile/", views.ProfileView.as_view()),
    path("challenges/", views.ChallengesView.as_view()),
    path("challenges/preview/", views.PreviewView.as_view()),
    path("challenges/<int:pk>/", views.ChallengeView.as_view()),
    path("challenges/<int:pk>/start/", views.StartView.as_view()),
    path("challenges/<int:pk>/report/", views.ReportView.as_view()),
    path("attempts/<int:pk>/", views.AttemptView.as_view()),
    path("attempts/<int:pk>/action/", views.ActionView.as_view()),
    path("flags/", views.FlagsView.as_view()),
    path("flags/<int:pk>/review/", views.ReviewView.as_view()),
    path("weekly/", views.WeeklyView.as_view()),
    path("weekly/<int:pk>/start/", views.WeeklyStartView.as_view()),
    path("leaderboard/", views.LeaderboardView.as_view()),
    path("weekly/<int:pk>/leaderboard/", views.LeaderboardView.as_view()),
]
