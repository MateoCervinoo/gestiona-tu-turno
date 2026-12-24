from functools import cached_property

from django.db.models import Q

from .models import Grant


class AccessContext:
    def __init__(self, user, preference):
        self.user = user
        self.preference = preference
        self.grants = Grant.objects.filter(user=user, revoked_at=None)

    @cached_property
    def choices(self):
        rows = list(self.grants.values_list("kind", "organization_id", "organization__name"))
        kinds = {kind for kind, _, _ in rows}
        choices = []
        for role in ("admin", "organizer", "fiscal", "player"):
            if role == "player":
                if not hasattr(self.user, "player"):
                    continue
            elif role not in kinds:
                continue
            organizations = sorted((pk, name) for kind, pk, name in rows if kind == "membership")
            for pk, name in (organizations if role == "organizer" and organizations else [(None, "")]):
                choices.append({"role": role, "organization": pk, "name": name})
        return choices

    @cached_property
    def selected(self):
        if not self.preference:
            return next(iter(self.choices), None)
        return next((c for c in self.choices if matches(c, self.preference)), None)

    def scoped_grants(self):
        selected = self.selected
        if not selected:
            return self.grants.none()
        role = selected["role"]
        scope = Q(kind=role)
        if role == "organizer":
            scope |= Q(kind="membership", organization_id=selected["organization"])
        if role == "fiscal":
            scope |= Q(kind="assignment")
        return self.grants.filter(scope)


def matches(choice, data):
    return (choice["role"], choice["organization"]) == (data.get("role"), data.get("organization"))


def context(user):
    return AccessContext(user, getattr(user, "session_context", user.last_context))
