"""Read-only pages for the operator's earlier contests."""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils import timezone

from core.models import Contest, Participant, ParticipantReport, QsoEntry, StationComponent
from portal import report_service

User = get_user_model()

SUBPAGES = [
    "log/", "station/", "report/", "report/picture/1/", "scoring/",
    "log.adi", "ranking.pdf", "ranking-map.pdf",
]


def _participate(user, contest, **kwargs):
    return Participant.objects.create(**{
        "contest": contest, "user": user, "callsign": user.username,
        "first_name": "Peter", "email": "p@example.org",
        "coord_system_input": "wgs84", "coord_input_e": "8.2", "coord_input_n": "46.8",
        "wgs84_lat": 46.8, "wgs84_lon": 8.2, "ch1903p_e": 2_660_000, "ch1903p_n": 1_190_000,
        "altitude_m": 1500, "canton": "BE", "operating_modes": 3,
        "location_text": "Niederhorn", **kwargs,
    })


@pytest.fixture
def past(client, seeded_contest, settings, tmp_path):
    """HB9TVK took part in 2026 with a full entry; registration for 2027 is open."""
    settings.NMD_DATA_ROOT = tmp_path
    user = User.objects.create_user(username="HB9TVK", password="x", email="p@example.org")
    p = _participate(user, seeded_contest, watt="5", total_weight_g=4321, submitted_at=timezone.now())
    StationComponent.objects.create(participant=p, idx=1, description="KX2-TRANSCEIVER", weight_g=400)
    QsoEntry.objects.create(
        participant=p, utc_raw="0610", utc_time=seeded_contest.start_utc, mode="CW",
        remote_call="HB9PEER/P", rsts="599", rstr="599", txts="SENT-TEXT", txtr="RCVD-TEXT",
    )
    ParticipantReport.objects.create(participant=p, text="REPORT-BODY")
    report_service.add_picture(p, SimpleUploadedFile("a.png", b"PNG-BYTES", content_type="image/png"))
    seeded_contest.state = Contest.State.ARCHIVED
    seeded_contest.results_published_at = timezone.now()
    seeded_contest.save()
    call_command("seed_contest", "--year", "2027")
    client.force_login(user)
    return p


@pytest.mark.django_db
def test_unregistered_operator_sees_register_link_and_past_year(client, past):
    body = client.get("/submission/").content.decode()
    assert "Register for NMD 2027?" in body
    assert 'href="/anmeldung/"' in body
    assert 'href="/submission/year/2026/"' in body


@pytest.mark.django_db
def test_overview_links_everything(client, past):
    body = client.get("/submission/year/2026/").content.decode()
    assert "Niederhorn" in body
    for sub in SUBPAGES:
        if "picture" not in sub:
            assert f'href="/submission/year/2026/{sub}"' in body


@pytest.mark.django_db
def test_subpages_show_the_data_without_edit_controls(client, past):
    for sub, expected in [
        ("log/", "SENT-TEXT"), ("station/", "KX2-TRANSCEIVER"),
        ("report/", "REPORT-BODY"), ("scoring/", "HB9PEER/P"),
    ]:
        response = client.get(f"/submission/year/2026/{sub}")
        assert response.status_code == 200, sub
        main = response.content.decode().split("<main", 1)[1].split("</main>", 1)[0]
        assert expected in main
        for control in ("<form", "<textarea", "<input", "hx-post"):
            assert control not in main, (sub, control)


@pytest.mark.django_db
def test_downloads(client, past):
    assert b"HB9PEER/P" in client.get("/submission/year/2026/log.adi").content
    assert client.get("/submission/year/2026/report/picture/1/").content == b"PNG-BYTES"
    for name in ("ranking.pdf", "ranking-map.pdf"):
        assert client.get(f"/submission/year/2026/{name}").content.startswith(b"%PDF-")


@pytest.mark.django_db
@pytest.mark.parametrize("sub", ["", *SUBPAGES])
def test_other_operators_and_anonymous_have_no_access(client, past, sub):
    url = f"/submission/year/2026/{sub}"
    client.force_login(User.objects.create_user(username="HB9XYZ", password="x"))
    assert client.get(url).status_code == 404
    client.logout()
    response = client.get(url)
    assert response.status_code == 302
    assert "/submission/login/" in response["Location"]


@pytest.mark.django_db
def test_other_participant_sees_own_data_only(client, past):
    other = User.objects.create_user(username="HB9XYZ", password="x")
    _participate(other, past.contest, location_text="OTHER-PLACE")
    client.force_login(other)
    body = client.get("/submission/year/2026/").content.decode()
    assert "OTHER-PLACE" in body
    assert "Niederhorn" not in body
    assert "SENT-TEXT" not in client.get("/submission/year/2026/log/").content.decode()
    assert client.get("/submission/year/2026/report/picture/1/").status_code == 404


@pytest.mark.django_db
def test_results_hidden_while_unpublished(client, past):
    Contest.objects.filter(year=2026).update(results_published_at=None)
    body = client.get("/submission/year/2026/").content.decode()
    for sub in ("scoring/", "ranking.pdf", "ranking-map.pdf"):
        assert f"year/2026/{sub}" not in body
        assert client.get(f"/submission/year/2026/{sub}").status_code == 404


@pytest.mark.django_db
def test_cancelled_and_current_contests_are_not_history(client, past):
    _participate(past.user, Contest.objects.get(year=2027))
    assert "/submission/year/2027/" not in client.get("/submission/").content.decode()
    assert client.get("/submission/year/2027/").status_code == 404
    past.cancelled_at = timezone.now()
    past.save()
    assert "/submission/year/2026/" not in client.get("/submission/").content.decode()
    assert client.get("/submission/year/2026/").status_code == 404


@pytest.mark.django_db
def test_viewing_the_report_creates_nothing(client, past):
    ParticipantReport.objects.all().delete()
    assert client.get("/submission/year/2026/report/").status_code == 200
    assert not ParticipantReport.objects.exists()
