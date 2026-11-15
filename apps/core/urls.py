from django.urls import path

from apps.core import views
from apps.core.auth_pkce import (
    PKCEOIDCAuthenticationCallbackView,
    PKCEOIDCAuthenticationRequestView,
    PKCEOIDCLogoutView,
)

urlpatterns = [
    # OIDC PKCE Auth (OMNI_SOCIAL_AUTH_STANDARDIZATION)
    path(
        "oidc/authenticate/",
        PKCEOIDCAuthenticationRequestView.as_view(),
        name="oidc_authentication_init",
    ),
    path(
        "oidc/callback/",
        PKCEOIDCAuthenticationCallbackView.as_view(),
        name="oidc_authentication_callback",
    ),
    path(
        "oidc/logout/",
        PKCEOIDCLogoutView.as_view(),
        name="oidc_logout",
    ),
    # PWA Endpoints
    path("favicon.ico", views.favicon_view, name="favicon"),
    path("manifest.json", views.pwa_manifest_view, name="pwa_manifest"),
    path("sw.js", views.pwa_service_worker_view, name="pwa_sw"),
    # Health Probes
    path("healthz/", views.healthz_view, name="core_healthz"),
    path("health/", views.healthz_view, name="core_health"),
    # Audio Catalog & Stream
    path("", views.StreamView.as_view(), name="stream"),
    path("creators/", views.CreatorListView.as_view(), name="creator_list"),
    path("sync/", views.SyncView.as_view(), name="sync_creator"),
    path("@<slug:handle>/", views.CreatorDetailView.as_view(), name="creator_detail"),
    path("creator/@<slug:handle>/", views.CreatorDetailView.as_view()),
    path("creator/<slug:handle>/", views.CreatorDetailView.as_view()),
    path("track/<uuid:track_id>/", views.TrackDetailView.as_view(), name="track_detail"),
    path("t/<uuid:track_id>/", views.TrackDetailView.as_view()),
    # APIs
    path("api/v1/sync/", views.SyncApiView.as_view(), name="api_sync"),
    path(
        "api/v1/tracks/<uuid:track_id>/resolve/",
        views.PlaybackResolveApiView.as_view(),
        name="api_resolve_track",
    ),
    path(
        "api/v1/tracks/<uuid:track_id>/v4v/",
        views.TrackV4VApiView.as_view(),
        name="api_track_v4v",
    ),
]
