"""Contest-season dates: when an edition takes place, and the one after it."""
from __future__ import annotations

import calendar
from datetime import date

from django.utils import timezone

from .models import Contest


def third_sunday_of_july(year: int) -> date:
    """Return the date of the 3rd Sunday in July for ``year``."""
    cal = calendar.Calendar(firstweekday=calendar.MONDAY)
    sundays = [d for d in cal.itermonthdates(year, 7) if d.month == 7 and d.weekday() == 6]
    return sundays[2]


def next_contest_date(contest: Contest | None) -> date | None:
    """Date of the edition after ``contest``, once ``contest`` is over.

    ``None`` while the contest is still ahead or running, so callers can
    use it directly as the condition for announcing the next edition.
    """
    if contest is None or timezone.now() <= contest.end_utc:
        return None
    return third_sunday_of_july(contest.year + 1)
