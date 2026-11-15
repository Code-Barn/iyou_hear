"""
Playback & Audio Source Resolution Engine for iyou_hear (hear.iyou.me).

Conforms strictly to OMNI-CREATOR-SPEC-V1 (§2.4, §6.2) & Conformance Test Vectors:
Cascade hierarchy:
1. Sovereign Blossom BUD-01 Direct Stream (content-addressed, cryptographic SHA-256)
2. Podcasting 2.0 RSS Enclosure Direct Stream (safe audio enclosure URL)
3. External Platform Embed / Outbound Link (Bandcamp, Spotify, SoundCloud, Apple Music)
"""

from __future__ import annotations

import logging
from typing import Any

import requests

from apps.core.models import AudioProvider, AudioTrack

logger = logging.getLogger(__name__)


def probe_blossom_url(url: str, timeout: float = 1.5) -> bool:
    """
    Performs a lightweight HEAD request against a Blossom BUD-01 endpoint
    to verify server responsiveness before cascading.
    """
    if not url:
        return False
    try:
        resp = requests.head(url, timeout=timeout, allow_redirects=True)
        return resp.status_code in (200, 206)
    except Exception as exc:
        logger.debug("Blossom probe failed for %s: %s", url, exc)
        return False


def resolve_audio_source(track: AudioTrack, blossom_reachable: bool = True) -> dict[str, Any]:
    """
    Resolves the optimal audio playback source according to the Sovereign Failover Cascade:
    1. Blossom BUD-01 Direct Audio Stream (if hash/URL present AND blossom_reachable)
    2. RSS Feed <enclosure> Direct Audio Stream
    3. External platform embed/outbound link (Spotify, Bandcamp, SoundCloud, etc.)
    """
    # 1. Primary: Sovereign Blossom BUD-01 Direct Stream
    has_blossom = bool(track.blossom_url or track.blossom_sha256)
    if blossom_reachable and has_blossom:
        stream_url = track.blossom_url
        if not stream_url and track.blossom_sha256:
            stream_url = f"https://blossom.iyou.me/download/{track.blossom_sha256}"
        return {
            "type": "audio/mpeg",
            "src": stream_url,
            "provider": AudioProvider.BLOSSOM,
            "is_direct_audio": True,
            "is_blossom": True,
            "badge": "⚡ Sovereign Blossom Stream",
            "track_id": str(track.id),
            "title": track.title,
            "creator": track.creator.display_name,
            "creator_handle": track.creator.handle,
            "cover_art": track.resolved_cover_art,
            "lightning_address": track.creator.lightning_address,
            "v4v_splits": track.v4v_splits,
        }

    # 2. Secondary: Direct RSS Enclosure Stream (<audio> tag compatible)
    if track.enclosure_url:
        return {
            "type": "audio/mpeg",
            "src": track.enclosure_url,
            "provider": AudioProvider.RSS,
            "is_direct_audio": True,
            "is_blossom": False,
            "badge": "🎙️ Podcasting 2.0 Enclosure",
            "track_id": str(track.id),
            "title": track.title,
            "creator": track.creator.display_name,
            "creator_handle": track.creator.handle,
            "cover_art": track.resolved_cover_art,
            "lightning_address": track.creator.lightning_address,
            "v4v_splits": track.v4v_splits,
        }

    # 3. Tertiary: External Platform Link / Embed Fallback
    provider_val = track.external_provider or AudioProvider.CUSTOM
    return {
        "type": "embed" if track.external_url else "none",
        "src": track.external_url or "",
        "provider": provider_val,
        "is_direct_audio": False,
        "is_blossom": False,
        "badge": f"External ({track.get_external_provider_display()})",
        "track_id": str(track.id),
        "title": track.title,
        "creator": track.creator.display_name,
        "creator_handle": track.creator.handle,
        "cover_art": track.resolved_cover_art,
        "lightning_address": track.creator.lightning_address,
        "v4v_splits": track.v4v_splits,
    }
