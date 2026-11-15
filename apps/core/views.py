"""
Views and API controllers for iyou_hear (hear.iyou.me).
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.db import connection
from django.db.models import Q
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from apps.core.clar_sync import (
    fetch_clar_manifest,
    sync_creator_from_manifest,
)
from apps.core.guard import (
    filter_creators_for_bracket,
    filter_tracks_for_bracket,
    get_user_dep_bracket,
)
from apps.core.models import AudioCreator, AudioTrack, SafetyTier, TrackKind
from apps.core.playback import probe_blossom_url, resolve_audio_source

logger = logging.getLogger(__name__)


class StreamView(View):
    """
    Main audio feed & stream view.
    Zero algorithmic autoplay rabbit holes or ad injections.
    Enforces inherited youth ring-fencing (OMNI-CREATOR-SPEC-V1 §4.1).
    """

    def get(self, request: HttpRequest) -> HttpResponse:
        dep_bracket = get_user_dep_bracket(request)

        tracks_qs = AudioTrack.objects.select_related("creator").order_by("-published_at")
        tracks_qs = filter_tracks_for_bracket(tracks_qs, request)

        # Filters
        kind = request.GET.get("kind", "").strip()
        if kind and kind in TrackKind.values:
            tracks_qs = tracks_qs.filter(kind=kind)

        search_query = request.GET.get("q", "").strip()
        if search_query:
            tracks_qs = tracks_qs.filter(
                Q(title__icontains=search_query)
                | Q(album_or_show__icontains=search_query)
                | Q(creator__display_name__icontains=search_query)
                | Q(creator__handle__icontains=search_query)
            )

        creators_qs = AudioCreator.objects.all()
        creators_qs = filter_creators_for_bracket(creators_qs, request)

        featured_track = tracks_qs.first()

        context = {
            "tracks": tracks_qs[:40],
            "featured_track": featured_track,
            "creators": creators_qs[:12],
            "total_tracks": tracks_qs.count(),
            "total_creators": creators_qs.count(),
            "active_kind": kind,
            "search_query": search_query,
            "dep_bracket": dep_bracket,
        }
        return render(request, "core/stream.html", context)


class CreatorListView(View):
    """List of sovereign audio creators and podcast shows."""

    def get(self, request: HttpRequest) -> HttpResponse:
        dep_bracket = get_user_dep_bracket(request)
        creators_qs = AudioCreator.objects.all().prefetch_related("tracks").order_by("display_name")
        creators_qs = filter_creators_for_bracket(creators_qs, request)

        search_query = request.GET.get("q", "").strip()
        if search_query:
            creators_qs = creators_qs.filter(
                Q(display_name__icontains=search_query)
                | Q(handle__icontains=search_query)
                | Q(tracks__title__icontains=search_query)
            ).distinct()

        context = {
            "creators": creators_qs[:50],
            "total_creators": creators_qs.count(),
            "search_query": search_query,
            "dep_bracket": dep_bracket,
        }
        return render(request, "core/creator_list.html", context)


class CreatorDetailView(View):
    """Creator channel and audio release catalogue."""

    def get(self, request: HttpRequest, handle: str) -> HttpResponse:
        clean_handle = handle.lstrip("@").strip()
        creator = AudioCreator.objects.filter(handle__iexact=clean_handle).first()

        dep_bracket = get_user_dep_bracket(request)
        if creator and dep_bracket == "U14" and creator.safety_tier != SafetyTier.ALL_AGES:
            raise Http404("Creator catalog not accessible under active U14 ring-fence.")

        # Auto-sync on first visit if not found locally
        if not creator:
            try:
                manifest = fetch_clar_manifest(clean_handle)
                creator, _ = sync_creator_from_manifest(manifest)
                if dep_bracket == "U14" and creator.safety_tier != SafetyTier.ALL_AGES:
                    raise Http404("Creator not accessible under U14 ring-fence.")
            except Exception as exc:
                logger.info("Could not auto-sync creator @%s: %s", clean_handle, exc)
                raise Http404(f"Creator @{clean_handle} not found in mesh.") from exc

        tracks_qs = creator.tracks.all().order_by("-published_at")
        tracks_qs = filter_tracks_for_bracket(tracks_qs, request)

        context = {
            "creator": creator,
            "tracks": tracks_qs,
            "dep_bracket": dep_bracket,
        }
        return render(request, "core/creator_detail.html", context)


class TrackDetailView(View):
    """Direct permalink view for an audio track or podcast episode."""

    def get(self, request: HttpRequest, track_id: uuid.UUID) -> HttpResponse:
        track = get_object_or_404(
            AudioTrack.objects.select_related("creator"),
            id=track_id,
        )

        dep_bracket = get_user_dep_bracket(request)
        if dep_bracket == "U14" and track.safety_tier != SafetyTier.ALL_AGES:
            raise Http404("Track not accessible under active U14 ring-fence.")
        if dep_bracket == "U14_U18" and track.safety_tier not in (
            SafetyTier.ALL_AGES,
            SafetyTier.TEEN_SAFE,
        ):
            raise Http404("Explicit track not accessible under active Teen ring-fence.")

        # Resolve playback source
        blossom_reachable = True
        if track.blossom_url:
            blossom_reachable = probe_blossom_url(track.blossom_url)

        source_info = resolve_audio_source(track, blossom_reachable=blossom_reachable)

        # Sibling tracks from the same creator
        sibling_tracks = filter_tracks_for_bracket(
            track.creator.tracks.exclude(id=track.id).order_by("-published_at")[:6],
            request,
        )

        context = {
            "track": track,
            "creator": track.creator,
            "source_info": source_info,
            "sibling_tracks": sibling_tracks,
            "dep_bracket": dep_bracket,
        }
        return render(request, "core/track_detail.html", context)


class SyncView(View):
    """Interactive /sync/ page to pull creator manifests and RSS feeds from iyou_clar."""

    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "core/sync.html")

    def post(self, request: HttpRequest) -> HttpResponse:
        handle = request.POST.get("handle", "").lstrip("@").strip()
        if not handle:
            messages.error(request, "Please enter a valid sovereign @handle.")
            return redirect("sync_creator")

        clar_url = request.POST.get("clar_base_url", "").strip() or None

        try:
            manifest = fetch_clar_manifest(handle, clar_base_url=clar_url)
            creator, tracks_synced = sync_creator_from_manifest(manifest)
            messages.success(
                request,
                f"Successfully synced @{creator.handle} "
                f"({tracks_synced} tracks / episodes updated)!",
            )
            return redirect("creator_detail", handle=creator.handle)
        except Exception as exc:
            logger.warning("Manifest sync failed for @%s: %s", handle, exc)
            messages.error(request, f"Sync error: {exc}")
            return render(request, "core/sync.html", {"handle": handle})


@method_decorator(csrf_exempt, name="dispatch")
class SyncApiView(View):
    """
    JSON API endpoint for programmatic cross-satellite manifest sync.
    Accepts handle or raw manifest payload.
    """

    def post(self, request: HttpRequest) -> JsonResponse:
        try:
            body: dict[str, Any] = {}
            if request.body:
                body = json.loads(request.body.decode("utf-8"))
        except Exception:
            body = {}

        handle = body.get("handle") or request.POST.get("handle", "")
        manifest = body.get("manifest")

        try:
            if manifest and isinstance(manifest, dict):
                creator, count = sync_creator_from_manifest(manifest)
            elif handle:
                m = fetch_clar_manifest(handle)
                creator, count = sync_creator_from_manifest(m)
            else:
                return JsonResponse(
                    {"error": "Missing handle or manifest in request payload"}, status=400
                )

            return JsonResponse(
                {
                    "status": "ok",
                    "creator": {
                        "id": str(creator.id),
                        "handle": creator.handle,
                        "display_name": creator.display_name,
                        "tracks_count": creator.tracks.count(),
                        "safety_tier": creator.safety_tier,
                    },
                    "tracks_synced": count,
                }
            )
        except Exception as exc:
            logger.error("Sync API failed: %s", exc)
            return JsonResponse({"status": "error", "error": str(exc)}, status=502)


class PlaybackResolveApiView(View):
    """
    JSON API resolving the optimal audio stream source:
    Blossom BUD-01 -> RSS enclosure -> external link.
    """

    def get(self, request: HttpRequest, track_id: uuid.UUID) -> JsonResponse:
        track = get_object_or_404(
            AudioTrack.objects.select_related("creator"),
            id=track_id,
        )

        probe_req = request.GET.get("probe", "false").lower() in ("true", "1")
        blossom_reachable = True
        if probe_req and track.blossom_url:
            blossom_reachable = probe_blossom_url(track.blossom_url)

        res = resolve_audio_source(track, blossom_reachable=blossom_reachable)
        return JsonResponse(res)


class TrackV4VApiView(View):
    """
    JSON API returning Podcasting 2.0 V4V split tree & Lightning address for boosts.
    """

    def get(self, request: HttpRequest, track_id: uuid.UUID) -> JsonResponse:
        track = get_object_or_404(
            AudioTrack.objects.select_related("creator"),
            id=track_id,
        )

        return JsonResponse(
            {
                "track_id": str(track.id),
                "title": track.title,
                "creator": track.creator.display_name,
                "handle": track.creator.handle,
                "lightning_address": track.creator.lightning_address,
                "v4v_splits": track.v4v_splits,
                "total_split_percentage": track.total_split_percentage,
            }
        )


def favicon_view(request: HttpRequest) -> HttpResponse:
    """Serve favicon.ico with image/x-icon content type."""
    ico_path = settings.BASE_DIR / "static" / "img" / "favicon.ico"
    if ico_path.exists():
        content = ico_path.read_bytes()
        return HttpResponse(content, content_type="image/x-icon")
    raise Http404("Favicon not found")


def pwa_manifest_view(request: HttpRequest) -> HttpResponse:
    """Serve PWA manifest with application/manifest+json content type."""
    manifest_path = settings.BASE_DIR / "static" / "manifest.json"
    if manifest_path.exists():
        content = manifest_path.read_text(encoding="utf-8")
        return HttpResponse(content, content_type="application/manifest+json")
    raise Http404("PWA Manifest not found")


def pwa_service_worker_view(request: HttpRequest) -> HttpResponse:
    """Serve PWA service worker with root scope permissions."""
    sw_path = settings.BASE_DIR / "static" / "js" / "sw.js"
    if sw_path.exists():
        content = sw_path.read_text(encoding="utf-8")
        response = HttpResponse(content, content_type="application/javascript")
        response["Service-Worker-Allowed"] = "/"
        response["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response
    raise Http404("Service Worker script not found")


def healthz_view(request: HttpRequest) -> JsonResponse:
    """
    Cluster liveness and readiness probe for Kubernetes / K3s.
    Returns HTTP 200 JSON {"status": "ok", "app": "<slug>", "database": "connected"}.
    Degrades to HTTP 503 if database connection fails.
    """
    repo_name = settings.BASE_DIR.name.lower()
    app_slug = (
        repo_name.replace("iyou_", "")
        if repo_name.startswith("iyou_")
        else getattr(settings, "SATELLITE_SLUG", "hear")
    )

    try:
        connection.ensure_connection()
        return JsonResponse(
            {
                "status": "ok",
                "app": app_slug,
                "database": "connected",
            },
            status=200,
        )
    except Exception as exc:
        logger.error("Health probe database failure: %s", exc)
        return JsonResponse(
            {
                "status": "error",
                "app": app_slug,
                "database": "disconnected",
                "error": str(exc),
            },
            status=503,
        )

