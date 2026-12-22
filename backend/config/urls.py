from django.urls import path

from apps.accounts import players, views
from apps.common.views import health, missing
from apps.organizations import catalog
from apps.organizations import views as org

handler404 = missing

urlpatterns = [
    path("health/", health),
    path("api/v1/health/", health),
    path("api/v1/accounts/session", views.SessionView.as_view()),
    path("api/v1/accounts/recovery", views.RecoveryView.as_view()),
    path("api/v1/accounts/activate", views.ConsumeView.as_view(), {"purpose": "activate"}),
    path("api/v1/accounts/reset", views.ConsumeView.as_view(), {"purpose": "recover"}),
    path("api/v1/institutions/<int:pk>", org.PublicOrganization.as_view()),
    path("api/v1/organizations", org.Organizations.as_view()),
    path("api/v1/organizations/<int:pk>", org.OrganizationDetail.as_view()),
    path("api/v1/admin/users", org.Directory.as_view()),
    path("api/v1/admin/grants", org.Grants.as_view()),
    path("api/v1/admin/grants/<int:pk>/revoke", org.Revoke.as_view()),
    path("api/v1/accounts/register", players.Register.as_view()),
    path("api/v1/accounts/options", players.Options.as_view()),
    path("api/v1/accounts/profile", players.Profile.as_view()),
    path("api/v1/players/<int:pk>", players.Profile.as_view(http_method_names=["get", "head", "options"])),
    path("api/v1/admin/players/<int:pk>/correct", catalog.Correction.as_view()),
    path("api/v1/admin/identity-values", catalog.Catalog.as_view()),
    path("api/v1/admin/identity-values/<int:pk>", catalog.Value.as_view()),
]
