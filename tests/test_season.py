"""Next-edition announcement on the portal dashboard."""
from __future__ import annotations

from datetime import date, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from core.models import Contest, Participant
from core.season import next_contest_date, third_sunday_of_july

ANNOUNCEMENT = "The next NMD takes place on"


def _shift_contest(contest, *, ended: bool):
    contest.end_utc = timezone.now() + timedelta(days=-1 if ended else 1)
    contest.state = Contest.State.REGISTRATION_CLOSED
    contest.save()


def _login(client, contest=None):
    user = get_user_model().objects.create_user(username="HB9A", password="x", email="a@x.org")
    if contest:
        Participant.objects.create(
            contest=contest, user=user, callsign="HB9A", first_name="A", email="a@x.org",
            coord_system_input="wgs84", altitude_m=1500, canton="BE",
        )
    client.force_login(user)


@pytest.mark.parametrize("year,expected", [(2026, date(2026, 7, 19)), (2027, date(2027, 7, 18))])
def test_third_sunday_of_july(year, expected):
    assert third_sunday_of_july(year) == expected


@pytest.mark.django_db
def test_next_contest_date_only_after_the_contest(seeded_contest):
    _shift_contest(seeded_contest, ended=False)
    assert next_contest_date(seeded_contest) is None
    _shift_contest(seeded_contest, ended=True)
    assert next_contest_date(seeded_contest) == date(2027, 7, 18)
    assert next_contest_date(None) is None


@pytest.mark.django_db
@pytest.mark.parametrize("registered", [True, False])
def test_dashboard_announces_next_contest(client, seeded_contest, registered):
    _shift_contest(seeded_contest, ended=True)
    _login(client, seeded_contest if registered else None)
    body = client.get("/submission/").content.decode()
    assert ANNOUNCEMENT in body
    assert "possible from January 2027." in body


@pytest.mark.django_db
def test_dashboard_silent_before_the_contest(client, seeded_contest):
    _shift_contest(seeded_contest, ended=False)
    _login(client, seeded_contest)
    assert ANNOUNCEMENT not in client.get("/submission/").content.decode()
