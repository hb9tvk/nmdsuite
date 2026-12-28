from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import history_views, views
from .forms import CallsignAuthenticationForm

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("profile/cancel/", views.cancel, name="cancel"),
    path("log/", views.log_entry, name="log_entry"),
    path("log/save/", views.qso_save, name="qso_save"),
    path("log/upload/", views.qso_upload, name="qso_upload"),
    path("log/<int:pk>/edit/", views.qso_edit, name="qso_edit"),
    path("log/<int:pk>/delete/", views.qso_delete, name="qso_delete"),
    path("station/", views.station, name="station"),
    path("submit/", views.submit, name="submit"),
    path("scoring/", views.scoring, name="scoring"),
    path("report/", views.report, name="report"),
    path("report/picture/upload/", views.report_picture_upload, name="report_picture_upload"),
    path("report/picture/<int:idx>/delete/", views.report_picture_delete, name="report_picture_delete"),
    path("report/picture/<int:idx>/image", views.report_picture_image, name="report_picture_image"),
    path("participant-list.pdf", views.participant_list, name="participant_list"),
    path("participant-list.csv", views.participant_list_csv, name="participant_list_csv"),
    path("participant-map.pdf", views.participant_map, name="participant_map"),
    path("ranking-map.pdf", views.ranking_map, name="ranking_map"),
    path("ranking.pdf", views.ranking_pdf, name="ranking_pdf"),
    path("log.adi", views.adif_download, name="adif_download"),
    # Earlier contests, read-only.
    path("year/<int:year>/", history_views.overview, name="history"),
    path("year/<int:year>/log/", history_views.log, name="history_log"),
    path("year/<int:year>/station/", history_views.station, name="history_station"),
    path("year/<int:year>/report/", history_views.report, name="history_report"),
    path("year/<int:year>/report/picture/<int:idx>/", history_views.report_picture, name="history_report_picture"),
    path("year/<int:year>/scoring/", history_views.scoring, name="history_scoring"),
    path("year/<int:year>/log.adi", history_views.adif, name="history_adif"),
    path("year/<int:year>/ranking.pdf", history_views.ranking_pdf, name="history_ranking_pdf"),
    path("year/<int:year>/ranking-map.pdf", history_views.ranking_map, name="history_ranking_map"),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="portal/login.html",
            authentication_form=CallsignAuthenticationForm,
        ),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(next_page=reverse_lazy("portal:login")),
        name="logout",
    ),
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="portal/password_reset.html",
            email_template_name="portal/email/password_reset.txt",
            subject_template_name="portal/email/password_reset_subject.txt",
            success_url=reverse_lazy("portal:password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(template_name="portal/password_reset_done.html"),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="portal/password_reset_confirm.html",
            success_url=reverse_lazy("portal:password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="portal/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
]
