from django.conf import settings
from django.urls import path

from apps.accounts import players, views
from apps.common.views import health, missing
from apps.organizations import catalog
from apps.organizations import views as org
from apps.registrations import payment_views
from apps.registrations import views as registrations
from apps.registrations.availability import ParticipantAvailability
from apps.registrations.sporting import Records
from apps.tournaments import rules, venues
from apps.tournaments import views as tournaments
from apps.tournaments.elimination import (
    Elimination,
    Finish,
    ReserveGroupSlots,
    ResolveGroup,
)
from apps.tournaments.match_results import CorrectionQueue, MatchCommand, UpholdResult
from apps.tournaments.official_schedule import OfficialSchedule, PersonalSchedule
from apps.tournaments.preparation import GroupPreview, GroupStructure
from apps.tournaments.replacements import (
    ProposeReplacement,
    ReplacementConsent,
    ReplacementInbox,
)
from apps.tournaments.result_views import (
    MyCompetitions,
    PlayerHistory,
    TournamentResults,
)
from apps.tournaments.schedule_extensions import ScheduleExtensions
from apps.tournaments.schedule_views import Schedule

handler404 = missing


urlpatterns = [
    path("api/v1/org/tournaments/<int:pk>/schedule/extensions", ScheduleExtensions.as_view()),
    path("api/v1/players/me/schedule", PersonalSchedule.as_view()),
    path("api/v1/org/tournaments/<int:pk>/schedule", Schedule.as_view()),
    path("api/v1/tournaments/<int:pk>/schedule", OfficialSchedule.as_view()),
    path("api/v1/org/competitions/<int:pk>/group-slots", ReserveGroupSlots.as_view(http_method_names=["post"])),
    path("api/v1/admin/result-corrections/<int:pk>/uphold", UpholdResult.as_view()),
    path("api/v1/players/me/competitions", MyCompetitions.as_view()),
    path("api/v1/replacements", ReplacementInbox.as_view()),
    path("api/v1/admin/result-corrections", CorrectionQueue.as_view()),
    path("api/v1/org/competitions/<int:pk>/replacements", ProposeReplacement.as_view()),
    path("api/v1/replacements/<int:pk>/accept", ReplacementConsent.as_view()),
    path("api/v1/org/competitions/<int:pk>/finish", Finish.as_view(http_method_names=["post"])),
    path("api/v1/org/competitions/<int:pk>/groups/<int:number>/decision", ResolveGroup.as_view(http_method_names=["post"])),
    path("api/v1/tournaments/<int:pk>/results", TournamentResults.as_view()),
    path("api/v1/players/<int:pk>/history", PlayerHistory.as_view()),
    path("api/v1/org/competitions/<int:pk>/bracket", Elimination.as_view(http_method_names=["post"])),
    path("api/v1/org/competitions/<int:pk>/matches/<int:number>", MatchCommand.as_view()),
    path("api/v1/org/competitions/<int:pk>/group-preview", GroupPreview.as_view()),
    path("api/v1/org/competitions/<int:pk>/groups", GroupStructure.as_view()),
    path("api/v1/payments", payment_views.Payments.as_view()),
    path("api/v1/payments/bank", payment_views.Bank.as_view()),
    path("api/v1/payments/<int:pk>/confirm", payment_views.Confirmation.as_view()),
    path("api/v1/payments/<int:pk>/transfers", payment_views.Upload.as_view()),
    path("api/v1/payments/<int:pk>/transfers/<int:transfer>/proof", payment_views.Proof.as_view()),
    path("api/v1/payments/<int:pk>/transfers/<int:transfer>/review", payment_views.Verification.as_view()),
    path("api/v1/registrations", registrations.Entries.as_view()),
    path("api/v1/registrations/partners", registrations.Partners.as_view()),
    path("api/v1/registrations/consent", registrations.Consent.as_view()),
    path("api/v1/registrations/<int:pk>/participants/<int:member>/consent", registrations.InboxConsent.as_view()),
    path("api/v1/registrations/<int:pk>/proposals", registrations.Proposals.as_view()),
    path("api/v1/registrations/<int:pk>/participants/<int:member>/acceptance", registrations.RecordedAcceptance.as_view()),
    path("api/v1/registrations/<int:pk>/participants/<int:member>/records", Records.as_view()),
    path("api/v1/registrations/<int:pk>/participants/<int:member>/availability", ParticipantAvailability.as_view()),
    path("api/v1/registrations/<int:pk>/revisions/<int:publication>/consent", registrations.Reconfirm.as_view()),
    path("api/v1/registrations/<int:pk>/review", registrations.ReviewEntry.as_view()),
    path("api/v1/tournaments", tournaments.Explorer.as_view()),
    path("api/v1/tournaments/<int:pk>", tournaments.Explorer.as_view()),
    path("api/v1/org/tournaments/options", tournaments.Options.as_view()),
    path("api/v1/org/tournaments", tournaments.Manage.as_view()),
    path("api/v1/org/tournaments/<int:pk>", tournaments.Manage.as_view(http_method_names=["get"])),
    *[path("api/v1/org/tournaments/<int:pk>/" + command, tournaments.Manage.as_view(http_method_names=["post"]), {"command": command}) for command in ("configure", "publish", "open", "close")],
    path("api/v1/admin/sport-rules", rules.Rules.as_view()),
    path("api/v1/admin/sport-rules/<int:pk>", rules.Rules.as_view(http_method_names=["post"])),
    path("api/v1/admin/clubs", venues.Clubs.as_view()),
    path("api/v1/admin/clubs/<int:pk>", venues.Clubs.as_view(http_method_names=["post"])),
    path("api/v1/admin/clubs/<int:club_id>/courts", venues.Courts.as_view()),
    path("api/v1/admin/clubs/<int:club_id>/courts/<int:pk>", venues.Courts.as_view()),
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


if settings.SETTINGS_MODULE == "config.settings.local" and settings.ENABLE_DEV_TOOLS:
    from apps.accounts.dev_accounts import DevAccounts

    urlpatterns.append(path("api/v1/accounts/dev-accounts", DevAccounts.as_view()))
