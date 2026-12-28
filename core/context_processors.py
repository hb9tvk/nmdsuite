"""Template context processors that surface the active contest in every page."""
from __future__ import annotations

from typing import Any

from django.http import HttpRequest

from .models import Contest
from .roles import is_editor


def active_contest(request: HttpRequest) -> dict[str, Any]:
    contest = (
        Contest.objects.exclude(state=Contest.State.ARCHIVED)
        .order_by("-year")
        .first()
    )
    return {"active_contest": contest}


def user_roles(request: HttpRequest) -> dict[str, Any]:
    """Expose the Redaktion-editor flag to templates (nav link gating).
    ``is_staff`` is already provided by the auth context processor."""
    return {"is_editor": is_editor(request.user)}


def past_contests(request: HttpRequest) -> dict[str, Any]:
    """Years for the top bar's links to the operator's earlier contests.

    Passed as a callable so the query only runs on pages that show the bar.
    """
    def past_contest_years() -> list[int]:
        if not request.user.is_authenticated:
            return []
        from portal.history_views import past_years
        return past_years(request.user)

    return {"past_contest_years": past_contest_years}
