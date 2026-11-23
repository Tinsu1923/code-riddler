from django.conf import settings
from django.contrib import admin
from django.contrib.auth.views import LogoutView, LoginView
from django.urls import include, path
from accounts import views

urlpatterns = [
    path("api/", include("api.urls")),
    path("admin/", admin.site.urls),
    path("login/", views.sign_in, name="login"),
    path("auth/firebase/", views.firebase_login, name="firebase_login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),
    path("", include("game.urls")),
]
# Local username/password login is only available during development.
if settings.DEBUG:
    urlpatterns += [path("dev-login/", LoginView.as_view(template_name="accounts/dev_login.html"), name="dev_login")]
