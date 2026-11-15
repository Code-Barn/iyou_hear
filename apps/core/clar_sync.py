"""
iyou_clar Manifest Synchronizer & Podcasting 2.0 RSS / V4V Split Parser.

Conforms strictly to:
- OMNI-CREATOR-SPEC-V1 (§2.4, §3.1, §3.2, §4.2, §5.4)
- Podcasting 2.0 XML specification for <podcast:value> and <podcast:valueRecipient>
"""

from __future__ import annotations

import email.utils
import logging
import re
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any

import requests
from django.conf import settings
from django.utils import timezone

from apps.core.models import AudioCreator, AudioProvider, AudioTrack, SafetyTier, TrackKind

logger = logging.getLogger(__name__)


def defuse_xml_string(xml_text: str) -> str:
    """
    Defuses XML string against Billion Laughs, Quadratic Blowup,
    and external entity expansion attacks before parsing.
    """
    if re.search(r"<!ENTITY", xml_text, re.IGNORECASE):
        raise ValueError("Security violation: XML entity declarations (<!ENTITY) are prohibited.")
    if re.search(r"<!DOCTYPE[^>]*\[", xml_text, re.IGNORECASE):
        raise ValueError("Security violation: Internal DTD subsets are prohibited.")
    return xml_text


def parse_duration_string(val: str | None) -> int | None:
    """Parse duration from seconds or 'hh:mm:ss' / 'mm:ss' formats."""
    if not val:
        return None
    val_str = str(val).strip()
    if not val_str:
        return None
    try:
        if ":" in val_str:
            parts = [int(p) for p in val_str.split(":")]
            if len(parts) == 3:
                return parts[0] * 3600 + parts[1] * 60 + parts[2]
            elif len(parts) == 2:
                return parts[0] * 60 + parts[1]
        return int(float(val_str))
    except (ValueError, TypeError):
        return None


def parse_rfc2822_date(date_str: str | None) -> datetime:
    """Parse RFC 2822 or ISO date string to aware datetime, fallback timezone.now()."""
    if not date_str:
        return timezone.now()
    try:
        parsed_tuple = email.utils.parsedate_to_datetime(date_str)
        if parsed_tuple:
            if timezone.is_naive(parsed_tuple):
                return timezone.make_aware(parsed_tuple)
            return parsed_tuple
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        if timezone.is_naive(dt):
            return timezone.make_aware(dt)
        return dt
    except Exception:
        return timezone.now()


def parse_podcast_rss_feed(xml_text: str) -> dict[str, Any]:
    """
    Safe Podcasting 2.0 XML / RSS feed parser using xml.etree.ElementTree
    defused against entity expansion attacks.

    Extracts:
    - Channel title, description, cover image, default V4V splits
    - Item list with audio enclosure URLs, durations, cover art, pubDate,
      and <podcast:value> / <podcast:valueRecipient> Lightning splits.
    """
    clean_xml = defuse_xml_string(xml_text)
    parser = ET.XMLParser()
    root = ET.fromstring(clean_xml, parser=parser)

    channel = root.find("{*}channel")
    if channel is None:
        channel = root

    channel_title = ""
    title_elem = channel.find("{*}title")
    if title_elem is not None and title_elem.text:
        channel_title = title_elem.text.strip()

    channel_description = ""
    desc_elem = channel.find("{*}description")
    if desc_elem is not None and desc_elem.text:
        channel_description = desc_elem.text.strip()

    # Cover image resolution: <itunes:image href="..."> or <image><url>...</url></image>
    channel_image = ""
    itunes_img = channel.find("{*}image")
    if itunes_img is not None:
        if itunes_img.attrib.get("href"):
            channel_image = itunes_img.attrib["href"]
        else:
            url_elem = itunes_img.find("{*}url")
            if url_elem is not None and url_elem.text:
                channel_image = url_elem.text.strip()

    def parse_value_element(val_node: ET.Element | None) -> list[dict[str, Any]]:
        """Parses Podcasting 2.0 <podcast:valueRecipient> elements."""
        if val_node is None:
            return []
        recipients: list[dict[str, Any]] = []
        for rec in val_node.findall(".//{*}valueRecipient"):
            attrib = rec.attrib
            name = attrib.get("name", "Creator")
            addr = attrib.get("address", "")
            rec_type = attrib.get("type", "node")
            split_raw = attrib.get("split", "0")
            is_fee = attrib.get("fee", "false").lower() in ("true", "1")
            try:
                split_val = int(split_raw)
            except ValueError:
                split_val = 0

            if addr or name:
                recipients.append(
                    {
                        "name": name,
                        "type": rec_type,
                        "address": addr,
                        "split": split_val,
                        "fee": is_fee,
                    }
                )
        return recipients

    channel_v4v = parse_value_element(channel.find("{*}value"))
    primary_lightning_address = ""
    for r in channel_v4v:
        if r.get("type") in ("lnurl", "lightning", "address") and "@" in r.get("address", ""):
            primary_lightning_address = r["address"]
            break

    # Parse items
    items: list[dict[str, Any]] = []
    for item in channel.findall(".//{*}item"):
        item_title_elem = item.find("{*}title")
        item_title = (
            item_title_elem.text.strip()
            if (item_title_elem is not None and item_title_elem.text)
            else "Untitled Track"
        )

        enclosure = item.find("{*}enclosure")
        enclosure_url = ""
        enclosure_type = "audio/mpeg"
        enclosure_length = 0
        if enclosure is not None:
            enclosure_url = enclosure.attrib.get("url", "")
            enclosure_type = enclosure.attrib.get("type", "audio/mpeg")
            try:
                enclosure_length = int(enclosure.attrib.get("length", 0))
            except ValueError:
                enclosure_length = 0

        # Duration: <itunes:duration> or <duration>
        duration_sec = None
        dur_elem = item.find("{*}duration")
        if dur_elem is not None and dur_elem.text:
            duration_sec = parse_duration_string(dur_elem.text)

        # Item cover image
        item_image = ""
        item_img_elem = item.find("{*}image")
        if item_img_elem is not None and item_img_elem.attrib.get("href"):
            item_image = item_img_elem.attrib["href"]

        # Pub date
        pub_date_elem = item.find("{*}pubDate")
        published_at = parse_rfc2822_date(
            pub_date_elem.text if (pub_date_elem is not None and pub_date_elem.text) else None
        )

        # Item-specific V4V splits or inherited from channel
        item_value_elem = item.find("{*}value")
        if item_value_elem is not None:
            item_v4v = parse_value_element(item_value_elem)
        else:
            item_v4v = channel_v4v

        # Explicit / safety tier hint
        safety_tier = SafetyTier.GENERAL
        explicit_elem = item.find("{*}explicit")
        if explicit_elem is not None and explicit_elem.text:
            explicit_val = explicit_elem.text.strip().lower()
            if explicit_val in ("false", "no", "clean"):
                safety_tier = SafetyTier.ALL_AGES
            elif explicit_val in ("true", "yes", "explicit"):
                safety_tier = SafetyTier.GENERAL

        items.append(
            {
                "title": item_title,
                "enclosure_url": enclosure_url,
                "enclosure_type": enclosure_type,
                "enclosure_length": enclosure_length,
                "duration_seconds": duration_sec,
                "cover_art_url": item_image or channel_image,
                "published_at": published_at,
                "v4v_splits": item_v4v,
                "safety_tier": safety_tier,
            }
        )

    return {
        "channel_title": channel_title,
        "channel_description": channel_description,
        "channel_image": channel_image,
        "channel_lightning_address": primary_lightning_address,
        "channel_v4v_splits": channel_v4v,
        "items": items,
    }


def fetch_clar_manifest(handle: str, clar_base_url: str | None = None) -> dict[str, Any]:
    """
    Fetches the canonical CreatorPlatformLink manifest from iyou_clar.
    GET <CLAR_BASE_URL>/api/v1/creators/by-handle/@<handle>/manifest.json
    """
    clean_handle = handle.lstrip("@").strip()
    base_url = (clar_base_url or getattr(settings, "CLAR_BASE_URL", "")).rstrip("/")
    if not base_url:
        base_url = "http://127.0.0.1:8004" if settings.DEBUG else "https://clar.iyou.me"

    manifest_url = f"{base_url}/api/v1/creators/by-handle/@{clean_handle}/manifest.json"
    headers = {"Accept": "application/json", "User-Agent": "iyou-hear/0.1.0"}

    try:
        resp = requests.get(manifest_url, headers=headers, timeout=5.0)
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 404:
            alt_url = f"{base_url}/api/v1/creators/by-handle/{clean_handle}/manifest.json"
            resp2 = requests.get(alt_url, headers=headers, timeout=5.0)
            if resp2.status_code == 200:
                return resp2.json()
            raise ValueError(f"Creator @{clean_handle} not found in iyou_clar directory (HTTP 404)")
        else:
            raise ValueError(f"Failed to fetch manifest: HTTP {resp.status_code}")
    except requests.RequestException as exc:
        raise ConnectionError(f"Network error querying iyou_clar at {manifest_url}: {exc}") from exc


def sync_creator_from_manifest(
    manifest: dict[str, Any],
    fetch_rss: bool = True,
) -> tuple[AudioCreator, int]:
    """
    Ingests canonical iyou_clar manifest, upserts AudioCreator,
    and registers audio tracks, RSS feeds, Blossom mirrors, and V4V split metadata.
    """
    creator_info = manifest.get("creator") or {}
    creator_id_raw = creator_info.get("id")
    if not creator_id_raw:
        raise ValueError("Invalid manifest: missing creator.id")

    creator_id = uuid.UUID(str(creator_id_raw))
    raw_handle = str(creator_info.get("handle") or "").lstrip("@").strip()
    if not raw_handle:
        raw_handle = f"creator_{creator_id.hex[:8]}"

    display_name = creator_info.get("canonical_name") or creator_info.get("name") or raw_handle
    did = str(creator_info.get("did") or "")
    nostr_pubkey = str(creator_info.get("nostr_pubkey") or "")

    avatar_info = creator_info.get("avatar") or {}
    avatar_url = avatar_info.get("fallback_url") or ""
    if not avatar_url and avatar_info.get("blossom_sha256"):
        avatar_url = f"https://blossom.iyou.me/download/{avatar_info['blossom_sha256']}"

    # Extract platforms
    platforms = manifest.get("platforms") or []
    rss_feed_url = ""
    lightning_addr = ""

    # Platform links inspection
    for p in platforms:
        slug = (p.get("platform_slug") or "").lower()
        url = (p.get("url") or "").strip()
        if slug in ("rss_feed", "rss", "podcast", "podcasting_20") and url:
            rss_feed_url = url
        elif slug in ("lightning", "lnurl", "v4v", "lightning_address") and url:
            lightning_addr = url.replace("lightning:", "").replace("lnurlp://", "")

    # Safety tier fallback
    safety_tier = SafetyTier.GENERAL
    raw_safety = str(creator_info.get("safety_tier") or "").lower()
    if raw_safety in (SafetyTier.ALL_AGES, "all_ages", "child_safe", "u14"):
        safety_tier = SafetyTier.ALL_AGES
    elif raw_safety in (SafetyTier.TEEN_SAFE, "teen_safe", "u14_u18"):
        safety_tier = SafetyTier.TEEN_SAFE

    # Upsert AudioCreator
    creator, _ = AudioCreator.objects.update_or_create(
        clar_creator_id=creator_id,
        defaults={
            "handle": raw_handle,
            "display_name": display_name,
            "did": did,
            "nostr_pubkey": nostr_pubkey,
            "avatar_url": avatar_url,
            "rss_feed_url": rss_feed_url or creator_info.get("rss_feed_url", ""),
            "lightning_address": lightning_addr or creator_info.get("lightning_address", ""),
            "safety_tier": safety_tier,
            "last_synced_at": timezone.now(),
        },
    )

    synced_track_count = 0

    # Ingest platforms as tracks or releases
    for p in platforms:
        slug = (p.get("platform_slug") or "").lower()
        url = (p.get("url") or "").strip()
        if not url:
            continue

        meta = p.get("metadata") or {}

        # Blossom audio mirrors
        if slug in ("blossom_mirror", "blossom") or "blossom" in url:
            sha256 = meta.get("sha256") or ""
            if not sha256:
                match = re.search(r"([0-9a-fA-F]{64})", url)
                if match:
                    sha256 = match.group(1).lower()

            AudioTrack.objects.update_or_create(
                creator=creator,
                blossom_sha256=sha256,
                defaults={
                    "title": meta.get("title") or f"{creator.display_name} — Blossom Stream",
                    "album_or_show": meta.get("album") or "Sovereign Blossom Releases",
                    "kind": TrackKind.TRACK,
                    "blossom_url": url,
                    "external_provider": AudioProvider.BLOSSOM,
                    "external_url": url,
                    "duration_seconds": meta.get("duration_seconds"),
                    "v4v_splits_json": meta.get("v4v_splits", []),
                    "safety_tier": safety_tier,
                    "published_at": timezone.now(),
                },
            )
            synced_track_count += 1

        # Streaming platform links (Bandcamp, Spotify, SoundCloud, Apple Music)
        elif slug in (
            "bandcamp",
            "spotify",
            "soundcloud",
            "apple_music",
            "tidal",
            "deezer",
            "qobuz",
        ):
            provider_map = {
                "bandcamp": AudioProvider.BANDCAMP,
                "spotify": AudioProvider.SPOTIFY,
                "soundcloud": AudioProvider.SOUNDCLOUD,
                "apple_music": AudioProvider.APPLE_MUSIC,
                "tidal": AudioProvider.TIDAL,
                "deezer": AudioProvider.DEEZER,
                "qobuz": AudioProvider.QOBUZ,
            }
            provider = provider_map.get(slug, AudioProvider.CUSTOM)
            AudioTrack.objects.update_or_create(
                creator=creator,
                external_url=url,
                defaults={
                    "title": meta.get("title") or f"{creator.display_name} on {provider.title()}",
                    "album_or_show": meta.get("album") or f"{provider.title()} Releases",
                    "kind": TrackKind.ALBUM if "album" in url else TrackKind.TRACK,
                    "external_provider": provider,
                    "cover_art_url": meta.get("cover_art_url", ""),
                    "safety_tier": safety_tier,
                    "published_at": timezone.now(),
                },
            )
            synced_track_count += 1

    # Ingest RSS Feed if present and requested
    if fetch_rss and creator.rss_feed_url:
        try:
            feed_resp = requests.get(creator.rss_feed_url, timeout=5.0)
            if feed_resp.status_code == 200:
                parsed_feed = parse_podcast_rss_feed(feed_resp.text)
                if not creator.lightning_address and parsed_feed.get("channel_lightning_address"):
                    creator.lightning_address = parsed_feed["channel_lightning_address"]
                    creator.save(update_fields=["lightning_address"])

                for item in parsed_feed.get("items", []):
                    if item.get("enclosure_url"):
                        AudioTrack.objects.update_or_create(
                            creator=creator,
                            enclosure_url=item["enclosure_url"],
                            defaults={
                                "title": item.get("title", "Untitled Episode"),
                                "album_or_show": parsed_feed.get("channel_title") or "Podcast",
                                "kind": TrackKind.PODCAST_EPISODE,
                                "external_provider": AudioProvider.RSS,
                                "external_url": item["enclosure_url"],
                                "cover_art_url": item.get("cover_art_url") or "",
                                "duration_seconds": item.get("duration_seconds"),
                                "v4v_splits_json": item.get("v4v_splits", []),
                                "safety_tier": item.get("safety_tier", safety_tier),
                                "published_at": item.get("published_at", timezone.now()),
                            },
                        )
                        synced_track_count += 1
        except Exception as exc:
            logger.warning("Failed to fetch/parse RSS feed %s: %s", creator.rss_feed_url, exc)

    return creator, synced_track_count
