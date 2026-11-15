"""
Zero-Custody Audio & V4V Data Models for iyou_hear (hear.iyou.me).

Conforms strictly to OMNI-CREATOR-SPEC-V1 (§2.4, §3, §4, §5.4):
- Zero-Custody Storage: Zero binary MP3/FLAC/OGG uploads stored locally or in SQL.
- Stores metadata, content-addressed Blossom hashes, direct enclosure URLs,
  external streaming URLs, and Podcasting 2.0 Value-for-Value (V4V) split trees.
"""

from __future__ import annotations

import uuid
from typing import Any

from django.db import models
from django.utils import timezone


class SafetyTier(models.TextChoices):
    ALL_AGES = "all_ages", "All Ages"
    TEEN_SAFE = "teen_safe", "Teen Safe"
    GENERAL = "general", "General Audience"


class TrackKind(models.TextChoices):
    TRACK = "track", "Track"
    ALBUM = "album", "Album"
    PODCAST_EPISODE = "podcast_episode", "Podcast Episode"
    LIVE_STREAM = "live_stream", "Live Stream"


class AudioProvider(models.TextChoices):
    BANDCAMP = "bandcamp", "Bandcamp"
    SPOTIFY = "spotify", "Spotify"
    SOUNDCLOUD = "soundcloud", "SoundCloud"
    APPLE_MUSIC = "apple_music", "Apple Music"
    TIDAL = "tidal", "Tidal"
    DEEZER = "deezer", "Deezer"
    QOBUZ = "qobuz", "Qobuz"
    RSS = "rss", "RSS"
    BLOSSOM = "blossom", "Blossom"
    CUSTOM = "custom", "Custom"


class AudioCreator(models.Model):
    """
    Sovereign audio artist or podcast creator, synced canonically from iyou_clar.
    Enforces the Zero-Custody Invariant (OMNI-CREATOR-SPEC-V1 §4.2).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clar_creator_id = models.UUIDField(
        unique=True,
        db_index=True,
        help_text="Canonical UUID from iyou_clar",
    )
    handle = models.SlugField(max_length=64, unique=True, db_index=True)
    display_name = models.CharField(max_length=128)
    did = models.CharField(max_length=255, blank=True, default="")
    nostr_pubkey = models.CharField(max_length=64, blank=True, default="")
    avatar_url = models.URLField(max_length=1024, blank=True, default="")
    rss_feed_url = models.URLField(
        max_length=1024,
        blank=True,
        default="",
        help_text="Canonical RSS / Podcasting 2.0 feed URL",
    )
    lightning_address = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Direct Lightning Address / LUD-16 (e.g. artist@getalby.com)",
    )
    safety_tier = models.CharField(
        max_length=32,
        choices=SafetyTier.choices,
        default=SafetyTier.GENERAL,
        db_index=True,
    )
    last_synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["handle"]
        verbose_name = "Audio Creator"
        verbose_name_plural = "Audio Creators"

    def __str__(self) -> str:
        return f"@{self.handle} ({self.display_name})"

    @property
    def handle_display(self) -> str:
        return f"@{self.handle}"

    @property
    def track_count(self) -> int:
        return self.tracks.count()


class AudioTrack(models.Model):
    """
    Zero-custody audio release or podcast episode.
    Never stores binary media payloads; references only sovereign Blossom BUD-01 hashes,
    Podcasting 2.0 enclosures, or external streaming embeds (Bandcamp, Spotify, SoundCloud).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    creator = models.ForeignKey(
        AudioCreator,
        on_delete=models.CASCADE,
        related_name="tracks",
    )
    title = models.CharField(max_length=255)
    album_or_show = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Album title, podcast show name, or release collection",
    )
    kind = models.CharField(
        max_length=32,
        choices=TrackKind.choices,
        default=TrackKind.TRACK,
        db_index=True,
    )
    blossom_sha256 = models.CharField(
        max_length=64,
        blank=True,
        default="",
        db_index=True,
        help_text="Cryptographic BUD-01 SHA-256 audio blob hash",
    )
    blossom_url = models.URLField(
        max_length=1024,
        blank=True,
        default="",
        help_text="Direct content-addressed Blossom download/stream URL",
    )
    enclosure_url = models.URLField(
        max_length=1024,
        blank=True,
        default="",
        help_text="Direct podcast enclosure audio stream URL (MP3/M4A/OGG)",
    )
    external_provider = models.CharField(
        max_length=32,
        choices=AudioProvider.choices,
        default=AudioProvider.CUSTOM,
        db_index=True,
    )
    external_url = models.URLField(
        max_length=1024,
        blank=True,
        default="",
        help_text="External platform URL (Bandcamp, Spotify, SoundCloud, etc.)",
    )
    cover_art_url = models.URLField(max_length=1024, blank=True, default="")
    duration_seconds = models.PositiveIntegerField(null=True, blank=True)
    v4v_splits_json = models.JSONField(
        default=list,
        blank=True,
        help_text="Podcasting 2.0 podcast:valueRecipient split tree array",
    )
    safety_tier = models.CharField(
        max_length=32,
        choices=SafetyTier.choices,
        default=SafetyTier.GENERAL,
        db_index=True,
    )
    published_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-published_at"]
        verbose_name = "Audio Track"
        verbose_name_plural = "Audio Tracks"

    def __str__(self) -> str:
        return f"{self.title} — @{self.creator.handle}"

    @property
    def has_blossom(self) -> bool:
        return bool(self.blossom_url or self.blossom_sha256)

    @property
    def has_enclosure(self) -> bool:
        return bool(self.enclosure_url)

    @property
    def formatted_duration(self) -> str:
        if not self.duration_seconds:
            return ""
        mins, secs = divmod(self.duration_seconds, 60)
        hours, mins = divmod(mins, 60)
        if hours:
            return f"{hours}:{mins:02d}:{secs:02d}"
        return f"{mins}:{secs:02d}"

    @property
    def resolved_cover_art(self) -> str:
        return self.cover_art_url or self.creator.avatar_url or ""

    @property
    def v4v_splits(self) -> list[dict[str, Any]]:
        if isinstance(self.v4v_splits_json, list):
            return self.v4v_splits_json
        return []

    @property
    def total_split_percentage(self) -> int:
        splits = self.v4v_splits
        if not splits:
            return 100 if self.creator.lightning_address else 0
        total = sum(int(s.get("split", 0)) for s in splits if isinstance(s, dict))
        return total
