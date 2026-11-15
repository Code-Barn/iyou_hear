"""
Unit & Integration Conformance Tests for iyou_hear (hear.iyou.me).

Covers:
1. Canonical iyou_clar Manifest Sync (OMNI-CREATOR-SPEC-V1 §3.2)
2. Safe Podcasting 2.0 XML/RSS & V4V Split Parsing (Defused ElementTree)
3. Sovereign Blossom Failover Cascade (Blossom -> RSS Enclosure -> External Embed)
4. Inherited dep.bracket Youth Ring-Fencing (U14 / U14_U18 / ADULT)
5. Zero-Custody Storage Invariant
6. Views, APIs, and PWA Endpoints
7. seed_demo_audio Management Command
"""

from __future__ import annotations

import uuid
from io import StringIO
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import RequestFactory, TestCase
from django.urls import reverse

from apps.core.clar_sync import (
    fetch_clar_manifest,
    parse_duration_string,
    parse_podcast_rss_feed,
    sync_creator_from_manifest,
)
from apps.core.guard import (
    filter_tracks_for_bracket,
    get_user_dep_bracket,
)
from apps.core.models import (
    AudioCreator,
    AudioProvider,
    AudioTrack,
    SafetyTier,
)
from apps.core.playback import resolve_audio_source

User = get_user_model()


class ConformanceManifestSyncTestCase(TestCase):
    """Tests manifest sync with iyou_clar per OMNI-CREATOR-SPEC-V1 §3.2."""

    def setUp(self):
        self.canonical_manifest = {
            "$schema": "https://specs.iyou.me/schemas/creator-platform-link-v1.json",
            "version": "1.0.0",
            "creator": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "handle": "elena_dance",
                "canonical_name": "Elena Rostova",
                "did": "did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK",
                "nostr_pubkey": "3bf0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3c",
                "safety_tier": "all_ages",
                "avatar": {
                    "blossom_sha256": (
                        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
                    ),
                    "fallback_url": "https://cdn.iyou.me/avatars/elena.jpg",
                },
                "lightning_address": "elena@getalby.com",
            },
            "platforms": [
                {
                    "platform_slug": "blossom_mirror",
                    "stream_type": "audio",
                    "is_primary": True,
                    "url": "https://blossom.iyou.me/download/b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
                    "metadata": {
                        "title": "Resonance - Movement I",
                        "album": "Resonance",
                        "sha256": (
                            "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
                        ),
                        "duration_seconds": 412,
                        "v4v_splits": [
                            {
                                "name": "Elena",
                                "type": "lnurl",
                                "address": "elena@getalby.com",
                                "split": 85,
                            },
                            {
                                "name": "Sound",
                                "type": "lnurl",
                                "address": "sound@getalby.com",
                                "split": 15,
                            },
                        ],
                    },
                },
                {
                    "platform_slug": "bandcamp",
                    "url": "https://elenadance.bandcamp.com/album/resonance",
                    "metadata": {
                        "title": "Resonance EP on Bandcamp",
                    },
                },
                {
                    "platform_slug": "spotify",
                    "url": "https://open.spotify.com/album/4aawyAB9vmqN3uQFRjY8GT",
                    "metadata": {
                        "title": "Resonance on Spotify",
                    },
                },
            ],
        }

    def test_sync_from_manifest_creates_creator_and_tracks(self):
        creator, count = sync_creator_from_manifest(self.canonical_manifest, fetch_rss=False)
        self.assertEqual(creator.handle, "elena_dance")
        self.assertEqual(creator.display_name, "Elena Rostova")
        self.assertEqual(creator.safety_tier, SafetyTier.ALL_AGES)
        self.assertEqual(creator.lightning_address, "elena@getalby.com")
        self.assertGreaterEqual(count, 3)

        blossom_track = AudioTrack.objects.get(
            creator=creator, external_provider=AudioProvider.BLOSSOM
        )
        self.assertEqual(
            blossom_track.blossom_sha256,
            "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
        )
        self.assertEqual(blossom_track.duration_seconds, 412)
        self.assertEqual(len(blossom_track.v4v_splits), 2)
        self.assertEqual(blossom_track.total_split_percentage, 100)

        bandcamp_track = AudioTrack.objects.get(
            creator=creator, external_provider=AudioProvider.BANDCAMP
        )
        self.assertIn("bandcamp.com", bandcamp_track.external_url)

    def test_sync_is_idempotent(self):
        c1, cnt1 = sync_creator_from_manifest(self.canonical_manifest, fetch_rss=False)
        c2, cnt2 = sync_creator_from_manifest(self.canonical_manifest, fetch_rss=False)
        self.assertEqual(c1.id, c2.id)
        self.assertEqual(AudioCreator.objects.filter(handle="elena_dance").count(), 1)

    def test_invalid_manifest_raises_error(self):
        with self.assertRaises(ValueError):
            sync_creator_from_manifest({"creator": {}}, fetch_rss=False)

    @patch("apps.core.clar_sync.requests.get")
    def test_fetch_clar_manifest_network(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = self.canonical_manifest
        mock_get.return_value = mock_resp

        manifest = fetch_clar_manifest("elena_dance", "http://127.0.0.1:8004")
        self.assertEqual(manifest["creator"]["handle"], "elena_dance")


class Podcasting20ParserTestCase(TestCase):
    """Tests XML parsing and V4V split extraction for Podcasting 2.0 RSS feeds."""

    def setUp(self):
        self.sample_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"
     xmlns:podcast="https://podcastindex.org/namespace/1.0"
     xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
  <channel>
    <title>Sovereign Waves</title>
    <description>Decentralized Audio &amp; Podcasting 2.0 Journal</description>
    <itunes:image href="https://cdn.iyou.me/img/sovereign_waves.jpg"/>
    <podcast:value type="lightning" method="keysend">
      <podcast:valueRecipient name="Host" type="lnurl" address="host@getalby.com" split="80" />
      <podcast:valueRecipient name="Engineer" type="lnurl" address="sound@getalby.com" split="20" />
    </podcast:value>
    <item>
      <title>Episode 1: The Zero-Custody Revolution</title>
      <enclosure url="https://cdn.iyou.me/audio/ep1.mp3" length="35000000" type="audio/mpeg" />
      <itunes:duration>00:45:30</itunes:duration>
      <itunes:image href="https://cdn.iyou.me/img/ep1_art.jpg" />
      <pubDate>Fri, 14 Nov 2026 12:00:00 GMT</pubDate>
      <itunes:explicit>clean</itunes:explicit>
    </item>
    <item>
      <title>Episode 2: Value Splits in Action</title>
      <enclosure url="https://cdn.iyou.me/audio/ep2.mp3" length="25000000" type="audio/mpeg" />
      <itunes:duration>1800</itunes:duration>
      <podcast:value type="lightning" method="keysend">
        <podcast:valueRecipient name="Host" type="lnurl" address="host@getalby.com" split="70" />
        <podcast:valueRecipient name="Guest" type="lnurl" address="guest@fountain.fm" split="30" />
      </podcast:value>
      <itunes:explicit>true</itunes:explicit>
    </item>
  </channel>
</rss>
"""

    def test_parse_podcast_rss_feed_elements(self):
        feed = parse_podcast_rss_feed(self.sample_rss)
        self.assertEqual(feed["channel_title"], "Sovereign Waves")
        self.assertEqual(feed["channel_lightning_address"], "host@getalby.com")
        self.assertEqual(len(feed["channel_v4v_splits"]), 2)
        self.assertEqual(len(feed["items"]), 2)

        ep1 = feed["items"][0]
        self.assertEqual(ep1["title"], "Episode 1: The Zero-Custody Revolution")
        self.assertEqual(ep1["enclosure_url"], "https://cdn.iyou.me/audio/ep1.mp3")
        self.assertEqual(ep1["duration_seconds"], 2730)  # 45m 30s
        self.assertEqual(ep1["cover_art_url"], "https://cdn.iyou.me/img/ep1_art.jpg")
        self.assertEqual(ep1["safety_tier"], SafetyTier.ALL_AGES)
        # Inherits channel splits
        self.assertEqual(len(ep1["v4v_splits"]), 2)
        self.assertEqual(ep1["v4v_splits"][0]["split"], 80)

        ep2 = feed["items"][1]
        self.assertEqual(ep2["duration_seconds"], 1800)
        self.assertEqual(ep2["safety_tier"], SafetyTier.GENERAL)
        # Item-specific override splits
        self.assertEqual(len(ep2["v4v_splits"]), 2)
        self.assertEqual(ep2["v4v_splits"][1]["name"], "Guest")
        self.assertEqual(ep2["v4v_splits"][1]["split"], 30)

    def test_parse_duration_string_variations(self):
        self.assertEqual(parse_duration_string("1800"), 1800)
        self.assertEqual(parse_duration_string("01:30:00"), 5400)
        self.assertEqual(parse_duration_string("15:30"), 930)
        self.assertIsNone(parse_duration_string(""))
        self.assertIsNone(parse_duration_string("invalid"))

    def test_xml_entity_expansion_forbidden(self):
        malicious_xml = """<?xml version="1.0"?>
<!DOCTYPE lolz [
 <!ENTITY lol "lol">
 <!ELEMENT lolz (#PCDATA)>
 <!ENTITY lol1 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">
]>
<rss><channel><title>&lol1;</title></channel></rss>
"""
        with self.assertRaises(ValueError) as ctx:
            parse_podcast_rss_feed(malicious_xml)
        self.assertIn("prohibited", str(ctx.exception).lower())


class PlaybackFailoverCascadeTestCase(TestCase):
    """
    Tests resolve_audio_source multi-source failover cascade:
    Blossom BUD-01 -> RSS enclosure -> external embed/outbound link.
    """

    def setUp(self):
        self.creator = AudioCreator.objects.create(
            clar_creator_id=uuid.uuid4(),
            handle="test_artist",
            display_name="Test Artist",
            lightning_address="artist@getalby.com",
            safety_tier=SafetyTier.ALL_AGES,
        )

    def test_blossom_stream_preferred_when_reachable(self):
        track = AudioTrack.objects.create(
            creator=self.creator,
            title="Blossom Sovereign Anthem",
            blossom_sha256="b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
            blossom_url="https://blossom.iyou.me/download/b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
            enclosure_url="https://cdn.iyou.me/audio/anthem.mp3",
            external_url="https://bandcamp.com/test",
            external_provider=AudioProvider.BANDCAMP,
        )
        resolved = resolve_audio_source(track, blossom_reachable=True)
        self.assertEqual(resolved["provider"], AudioProvider.BLOSSOM)
        self.assertTrue(resolved["is_direct_audio"])
        self.assertTrue(resolved["is_blossom"])
        self.assertIn("b94d27", resolved["src"])
        self.assertEqual(resolved["badge"], "⚡ Sovereign Blossom Stream")

    def test_rss_enclosure_fallback_when_blossom_unreachable(self):
        track = AudioTrack.objects.create(
            creator=self.creator,
            title="Podcast Episode with Blossom Outage",
            blossom_sha256="b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
            blossom_url="https://blossom.iyou.me/download/b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
            enclosure_url="https://cdn.iyou.me/audio/fallback_enclosure.mp3",
            external_url="https://spotify.com/test",
            external_provider=AudioProvider.SPOTIFY,
        )
        resolved = resolve_audio_source(track, blossom_reachable=False)
        self.assertEqual(resolved["provider"], AudioProvider.RSS)
        self.assertTrue(resolved["is_direct_audio"])
        self.assertFalse(resolved["is_blossom"])
        self.assertEqual(resolved["src"], "https://cdn.iyou.me/audio/fallback_enclosure.mp3")
        self.assertEqual(resolved["badge"], "🎙️ Podcasting 2.0 Enclosure")

    def test_external_embed_fallback_when_no_direct_streams(self):
        track = AudioTrack.objects.create(
            creator=self.creator,
            title="External Bandcamp Release Only",
            external_url="https://testartist.bandcamp.com/album/ambient",
            external_provider=AudioProvider.BANDCAMP,
        )
        resolved = resolve_audio_source(track, blossom_reachable=True)
        self.assertEqual(resolved["provider"], AudioProvider.BANDCAMP)
        self.assertFalse(resolved["is_direct_audio"])
        self.assertFalse(resolved["is_blossom"])
        self.assertEqual(resolved["src"], "https://testartist.bandcamp.com/album/ambient")
        self.assertIn("Bandcamp", resolved["badge"])


class YouthRingFencingTestCase(TestCase):
    """Tests dep.bracket ring-fencing invariants (OMNI-CREATOR-SPEC-V1 §4.1)."""

    def setUp(self):
        self.creator = AudioCreator.objects.create(
            clar_creator_id=uuid.uuid4(),
            handle="diverse_audio",
            display_name="Diverse Audio",
            safety_tier=SafetyTier.ALL_AGES,
        )
        self.track_all_ages = AudioTrack.objects.create(
            creator=self.creator,
            title="Lullaby & Nature Sounds",
            safety_tier=SafetyTier.ALL_AGES,
        )
        self.track_teen_safe = AudioTrack.objects.create(
            creator=self.creator,
            title="Teen Safe Cyberpunk Ambient",
            safety_tier=SafetyTier.TEEN_SAFE,
        )
        self.track_general = AudioTrack.objects.create(
            creator=self.creator,
            title="Explicit Late Night Show",
            safety_tier=SafetyTier.GENERAL,
        )

    def test_u14_filtering_strictly_all_ages(self):
        qs = filter_tracks_for_bracket(AudioTrack.objects.all(), "U14")
        self.assertIn(self.track_all_ages, qs)
        self.assertNotIn(self.track_teen_safe, qs)
        self.assertNotIn(self.track_general, qs)
        self.assertEqual(qs.count(), 1)

    def test_u14_u18_filtering_excludes_general(self):
        qs = filter_tracks_for_bracket(AudioTrack.objects.all(), "U14_U18")
        self.assertIn(self.track_all_ages, qs)
        self.assertIn(self.track_teen_safe, qs)
        self.assertNotIn(self.track_general, qs)
        self.assertEqual(qs.count(), 2)

    def test_adult_filtering_unrestricted(self):
        qs = filter_tracks_for_bracket(AudioTrack.objects.all(), "ADULT")
        self.assertEqual(qs.count(), 3)

    def test_get_user_dep_bracket_session(self):
        rf = RequestFactory()
        req = rf.get("/")
        req.session = {"oidc_claims": {"dep.bracket": "U14"}}
        self.assertEqual(get_user_dep_bracket(req), "U14")

        req2 = rf.get("/")
        req2.session = {"oidc_claims": {"dep.bracket": "U14_U18"}}
        self.assertEqual(get_user_dep_bracket(req2), "U14_U18")

        req3 = rf.get("/")
        req3.session = {}
        self.assertEqual(get_user_dep_bracket(req3), "ADULT")


class ZeroCustodyStorageInvariantsTestCase(TestCase):
    """Verifies that no binary audio files or file uploads are stored in the database."""

    def test_models_have_zero_file_upload_fields(self):
        from django.db.models import FileField, ImageField

        for model in [AudioCreator, AudioTrack]:
            for field in model._meta.get_fields():
                self.assertNotIsInstance(
                    field,
                    (FileField, ImageField),
                    f"{model.__name__}.{field.name} violates Zero-Custody "
                    "Invariant (OMNI-CREATOR-SPEC-V1 §4.2)",
                )


class ViewsAndApiTestCase(TestCase):
    """Tests web UI views, APIs, and PWA endpoints."""

    def setUp(self):
        self.creator = AudioCreator.objects.create(
            clar_creator_id=uuid.uuid4(),
            handle="test_podcaster",
            display_name="Test Podcaster",
            lightning_address="pod@getalby.com",
            safety_tier=SafetyTier.ALL_AGES,
        )
        self.track = AudioTrack.objects.create(
            creator=self.creator,
            title="Episode 1: Sovereign Audio",
            enclosure_url="https://cdn.iyou.me/audio/test_ep1.mp3",
            blossom_sha256="b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
            duration_seconds=1200,
            v4v_splits_json=[
                {"name": "Podcaster", "type": "lnurl", "address": "pod@getalby.com", "split": 100}
            ],
            safety_tier=SafetyTier.ALL_AGES,
        )

    def test_stream_view(self):
        resp = self.client.get(reverse("stream"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Episode 1: Sovereign Audio")
        self.assertContains(resp, "@test_podcaster")

    def test_creator_list_view(self):
        resp = self.client.get(reverse("creator_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Test Podcaster")

    def test_creator_detail_view(self):
        resp = self.client.get(reverse("creator_detail", kwargs={"handle": "test_podcaster"}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Test Podcaster")
        self.assertContains(resp, "Episode 1: Sovereign Audio")

    def test_track_detail_view(self):
        resp = self.client.get(reverse("track_detail", kwargs={"track_id": self.track.id}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Episode 1: Sovereign Audio")
        self.assertContains(resp, "Podcasting 2.0 Value-for-Value Split Table")

    def test_api_resolve_track(self):
        resp = self.client.get(reverse("api_resolve_track", kwargs={"track_id": self.track.id}))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["is_direct_audio"])
        self.assertEqual(data["creator_handle"], "test_podcaster")

    def test_api_track_v4v(self):
        resp = self.client.get(reverse("api_track_v4v", kwargs={"track_id": self.track.id}))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["lightning_address"], "pod@getalby.com")
        self.assertEqual(len(data["v4v_splits"]), 1)
        self.assertEqual(data["total_split_percentage"], 100)

    def test_pwa_manifest_endpoint(self):
        resp = self.client.get(reverse("pwa_manifest"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "application/manifest+json")
        self.assertIn("iYou Hear", resp.content.decode("utf-8"))

        root_resp = self.client.get("/manifest.json")
        self.assertEqual(root_resp.status_code, 200)
        self.assertEqual(root_resp["Content-Type"], "application/manifest+json")

    def test_pwa_service_worker_endpoint(self):
        resp = self.client.get(reverse("pwa_sw"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "application/javascript")
        self.assertEqual(resp["Service-Worker-Allowed"], "/")

        root_resp = self.client.get("/sw.js")
        self.assertEqual(root_resp.status_code, 200)
        self.assertEqual(root_resp["Content-Type"], "application/javascript")
        self.assertEqual(root_resp["Service-Worker-Allowed"], "/")

    def test_favicon_endpoints(self):
        resp = self.client.get("/favicon.ico")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "image/x-icon")

        resp_alias = self.client.get(reverse("favicon"))
        self.assertEqual(resp_alias.status_code, 200)
        self.assertEqual(resp_alias["Content-Type"], "image/x-icon")

    def test_healthz_endpoint(self):
        resp = self.client.get("/healthz/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["app"], "hear")
        self.assertEqual(data["database"], "connected")

        resp_alias = self.client.get("/health/")
        self.assertEqual(resp_alias.status_code, 200)
        self.assertEqual(resp_alias.json()["status"], "ok")


class SeedDemoAudioCommandTestCase(TestCase):
    """Tests seed_demo_audio management command execution."""

    def test_seed_demo_audio_execution(self):
        out = StringIO()
        call_command("seed_demo_audio", stdout=out)
        output = out.getvalue()
        self.assertIn("Successfully seeded", output)
        self.assertGreaterEqual(AudioCreator.objects.count(), 4)
        self.assertGreaterEqual(AudioTrack.objects.count(), 7)
        self.assertTrue(AudioCreator.objects.filter(handle="elena_dance").exists())
