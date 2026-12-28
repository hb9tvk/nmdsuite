"""Read-only access to the operator's earlier contests.

Everything hangs off ``/submission/year/<year>/``. "Earlier" means any
contest other than the current one, which stays on the dashboard with its
own editing rules. No view here writes anything, not even the empty report
row the editing page creates on first visit.
"""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.db.models import QuerySet
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from core.models import Contest, Participant, ParticipantReport

from . import qso_service
from .station_service import COMPONENT_LABELS
from .views import (
    _active_contest,
    _results_published,
    adif_response,
    picture_response,
    ranking_map_response,
    ranking_pdf_response,
    scoring_context,
)


def past_participations(user) -> QuerySet[Participant]:
    """The user's non-cancelled participations outside the current contest."""
    qs = Participant.objects.filter(user=user, cancelled_at__isnull=True)
    current = _active_contest()
    if current is not None:
        qs = qs.exclude(contest=current)
    return qs


def past_years(user) -> list[int]:
    return list(
        past_participations(user).order_by("contest_id").values_list("contest_id", flat=True)
    )


def _past_participation_or_404(request, year: int) -> Participant:
    return get_object_or_404(
        past_participations(request.user).select_related("contest"), contest_id=year,
    )


def _published_contest_or_404(request, year: int) -> Contest:
    contest = _past_participation_or_404(request, year).contest
    if not _results_published(contest):
        raise Http404
    return contest


def _report_text(participant: Participant) -> str:
    report = ParticipantReport.objects.filter(participant=participant).first()
    return report.text if report else ""


@login_required
def overview(request, year: int):
    participant = _past_participation_or_404(request, year)
    return render(
        request,
        "portal/history/overview.html",
        {
            "participant": participant,
            "contest": participant.contest,
            # Imported years can lack any of these; don't offer empty pages.
            # The log is offered regardless of ``submitted_at``: the season
            # is over, and imported logs may never have been "submitted".
            "has_log": participant.qsos.exists(),
            "has_station": bool(participant.watt) or participant.components.exists(),
            "has_report": bool(_report_text(participant)) or participant.pictures.exists(),
            "published": _results_published(participant.contest),
        },
    )


@login_required
def log(request, year: int):
    participant = _past_participation_or_404(request, year)
    return render(
        request,
        "portal/history/log.html",
        {
            "participant": participant,
            "contest": participant.contest,
            "qsos": qso_service.list_qsos(participant),
        },
    )


@login_required
def station(request, year: int):
    participant = _past_participation_or_404(request, year)
    components = [
        {
            "label": COMPONENT_LABELS[c.idx - 1] if 1 <= c.idx <= len(COMPONENT_LABELS) else "",
            "description": c.description,
            "weight_g": c.weight_g,
        }
        for c in participant.components.all()
    ]
    return render(
        request,
        "portal/history/station.html",
        {"participant": participant, "contest": participant.contest, "components": components},
    )


@login_required
def report(request, year: int):
    participant = _past_participation_or_404(request, year)
    return render(
        request,
        "portal/history/report.html",
        {
            "participant": participant,
            "contest": participant.contest,
            "report_text": _report_text(participant),
            "pictures": participant.pictures.all(),
        },
    )


@login_required
def report_picture(request, year: int, idx: int):
    return picture_response(_past_participation_or_404(request, year), idx)


@login_required
def scoring(request, year: int):
    participant = _past_participation_or_404(request, year)
    contest = _published_contest_or_404(request, year)
    return render(
        request,
        "portal/scoring.html",
        {**scoring_context(participant, contest), "is_history": True},
    )


@login_required
def adif(request, year: int):
    participant = _past_participation_or_404(request, year)
    if not participant.qsos.exists():
        raise Http404
    return adif_response(participant)


@login_required
def ranking_pdf(request, year: int):
    return ranking_pdf_response(_published_contest_or_404(request, year))


@login_required
def ranking_map(request, year: int):
    return ranking_map_response(_published_contest_or_404(request, year))
