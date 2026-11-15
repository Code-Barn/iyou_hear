"""
Seed demo audio creators, releases, podcast episodes, and V4V split trees.
"""

from __future__ import annotations

import uuid

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.core.models import AudioCreator, AudioProvider, AudioTrack, SafetyTier, TrackKind


class Command(BaseCommand):
    help = (
        "Seed sovereign audio creators, podcast episodes, Blossom streams, "
        "and Podcasting 2.0 V4V split trees for instant UI verification."
    )

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Seeding sovereign audio creators and audio tracks..."))

        b94_hash = "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
        b94_url = f"https://blossom.iyou.me/download/{b94_hash}"
        e3b_hash = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        e3b_url = f"https://blossom.iyou.me/download/{e3b_hash}"

        demo_creators = [
            {
                "clar_creator_id": uuid.UUID("550e8400-e29b-41d4-a716-446655440000"),
                "handle": "elena_dance",
                "display_name": "Elena Rostova",
                "avatar_url": "https://images.unsplash.com/photo-1508700115892-45ecd05ae2ad?auto=format&fit=crop&w=400&q=80",
                "did": "did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK",
                "nostr_pubkey": "3bf0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3c",
                "rss_feed_url": "https://feeds.podcastindex.org/elena_resonance.xml",
                "lightning_address": "elena@getalby.com",
                "safety_tier": SafetyTier.ALL_AGES,
                "tracks": [
                    {
                        "title": "Resonance — Movement I (Sovereign Blossom Mix)",
                        "album_or_show": "Resonance EP",
                        "kind": TrackKind.TRACK,
                        "blossom_url": b94_url,
                        "blossom_sha256": b94_hash,
                        "enclosure_url": "https://cdn.iyou.me/audio/elena_resonance_01.mp3",
                        "external_provider": AudioProvider.BLOSSOM,
                        "external_url": b94_url,
                        "cover_art_url": "https://images.unsplash.com/photo-1518609878373-06d740f60d8b?auto=format&fit=crop&w=500&q=80",
                        "duration_seconds": 412,
                        "safety_tier": SafetyTier.ALL_AGES,
                        "v4v_splits_json": [
                            {
                                "name": "Elena Rostova",
                                "type": "lnurl",
                                "address": "elena@getalby.com",
                                "split": 85,
                            },
                            {
                                "name": "Mastering Engineer",
                                "type": "lnurl",
                                "address": "sound@getalby.com",
                                "split": 15,
                            },
                        ],
                    },
                    {
                        "title": "Resonance — Movement II (Choreographic Stem)",
                        "album_or_show": "Resonance EP",
                        "kind": TrackKind.TRACK,
                        "enclosure_url": "https://cdn.iyou.me/audio/elena_resonance_02.mp3",
                        "external_provider": AudioProvider.BANDCAMP,
                        "external_url": "https://elenadance.bandcamp.com/album/resonance",
                        "cover_art_url": "https://images.unsplash.com/photo-1518609878373-06d740f60d8b?auto=format&fit=crop&w=500&q=80",
                        "duration_seconds": 328,
                        "safety_tier": SafetyTier.ALL_AGES,
                        "v4v_splits_json": [
                            {
                                "name": "Elena Rostova",
                                "type": "lnurl",
                                "address": "elena@getalby.com",
                                "split": 100,
                            },
                        ],
                    },
                ],
            },
            {
                "clar_creator_id": uuid.UUID("660e8400-e29b-41d4-a716-446655440002"),
                "handle": "cosmicensemble",
                "display_name": "Cosmic Ensemble",
                "avatar_url": "https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?auto=format&fit=crop&w=400&q=80",
                "did": "did:key:z6MkkL8P9Yvj4B4M4a9vXw1z8r1d5k4p3q2m1n0",
                "nostr_pubkey": "4cf0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3e",
                "rss_feed_url": "https://feeds.podcastindex.org/cosmic_odyssey.xml",
                "lightning_address": "cosmic@fountain.fm",
                "safety_tier": SafetyTier.ALL_AGES,
                "tracks": [
                    {
                        "title": "Modular Odyssey — Ep 01: Ambient Horizons",
                        "album_or_show": "Modular Odyssey Podcast",
                        "kind": TrackKind.PODCAST_EPISODE,
                        "enclosure_url": "https://cdn.iyou.me/audio/cosmic_pilot.mp3",
                        "external_provider": AudioProvider.RSS,
                        "external_url": "https://cdn.iyou.me/audio/cosmic_pilot.mp3",
                        "cover_art_url": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=500&q=80",
                        "duration_seconds": 1845,
                        "safety_tier": SafetyTier.ALL_AGES,
                        "v4v_splits_json": [
                            {
                                "name": "Cosmic Synth Lead",
                                "type": "lnurl",
                                "address": "cosmic@fountain.fm",
                                "split": 70,
                            },
                            {
                                "name": "Visualizer Designer",
                                "type": "lnurl",
                                "address": "synthviz@getalby.com",
                                "split": 20,
                            },
                            {
                                "name": "Podcast Index",
                                "type": "node",
                                "address": (
                                    "036557ea56b3b86f08be31bcd2557cae8021b0e3a94132327734ea797164dd39a4"
                                ),
                                "split": 10,
                                "fee": True,
                            },
                        ],
                    },
                    {
                        "title": "Deep Space Oscillations (Sub-Bass Meditation)",
                        "album_or_show": "Cosmic Drone Vol. 1",
                        "kind": TrackKind.TRACK,
                        "blossom_url": e3b_url,
                        "blossom_sha256": e3b_hash,
                        "enclosure_url": "https://cdn.iyou.me/audio/deep_space_oscillations.mp3",
                        "external_provider": AudioProvider.BLOSSOM,
                        "external_url": e3b_url,
                        "cover_art_url": "https://images.unsplash.com/photo-1506703719100-a0f3a48c0f86?auto=format&fit=crop&w=500&q=80",
                        "duration_seconds": 540,
                        "safety_tier": SafetyTier.TEEN_SAFE,
                        "v4v_splits_json": [
                            {
                                "name": "Cosmic Synth Lead",
                                "type": "lnurl",
                                "address": "cosmic@fountain.fm",
                                "split": 90,
                            },
                            {
                                "name": "Relay Boost",
                                "type": "lnurl",
                                "address": "relayboost@getalby.com",
                                "split": 10,
                            },
                        ],
                    },
                ],
            },
            {
                "clar_creator_id": uuid.UUID("770e8400-e29b-41d4-a716-446655440003"),
                "handle": "sovereignbeats",
                "display_name": "Sovereign Beats",
                "avatar_url": "https://images.unsplash.com/photo-1514525253161-7a46d19cd819?auto=format&fit=crop&w=400&q=80",
                "did": "did:key:z6MkmN2P9Yvj4B4M4a9vXw1z8r1d5k4p3q2m1n0",
                "nostr_pubkey": "5df0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3f",
                "rss_feed_url": "https://feeds.podcastindex.org/sovereign_beats.xml",
                "lightning_address": "beats@getalby.com",
                "safety_tier": SafetyTier.TEEN_SAFE,
                "tracks": [
                    {
                        "title": "Episode 42: Proof-of-Work Acoustics & Value Splits",
                        "album_or_show": "Sovereign Beats Show",
                        "kind": TrackKind.PODCAST_EPISODE,
                        "enclosure_url": "https://cdn.iyou.me/audio/sovereign_ep42.mp3",
                        "external_provider": AudioProvider.RSS,
                        "external_url": "https://cdn.iyou.me/audio/sovereign_ep42.mp3",
                        "cover_art_url": "https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?auto=format&fit=crop&w=500&q=80",
                        "duration_seconds": 2100,
                        "safety_tier": SafetyTier.TEEN_SAFE,
                        "v4v_splits_json": [
                            {
                                "name": "Host Beats",
                                "type": "lnurl",
                                "address": "beats@getalby.com",
                                "split": 80,
                            },
                            {
                                "name": "Audio Editor",
                                "type": "lnurl",
                                "address": "editor@getalby.com",
                                "split": 20,
                            },
                        ],
                    },
                    {
                        "title": "Late Night Lo-Fi Cyberpunk Session",
                        "album_or_show": "Cypherpunk Beats",
                        "kind": TrackKind.TRACK,
                        "enclosure_url": "",
                        "external_provider": AudioProvider.SOUNDCLOUD,
                        "external_url": "https://soundcloud.com/sovereignbeats/cyberpunk-session",
                        "cover_art_url": "https://images.unsplash.com/photo-1508700115892-45ecd05ae2ad?auto=format&fit=crop&w=500&q=80",
                        "duration_seconds": 780,
                        "safety_tier": SafetyTier.TEEN_SAFE,
                        "v4v_splits_json": [
                            {
                                "name": "Host Beats",
                                "type": "lnurl",
                                "address": "beats@getalby.com",
                                "split": 100,
                            },
                        ],
                    },
                ],
            },
            {
                "clar_creator_id": uuid.UUID("880e8400-e29b-41d4-a716-446655440004"),
                "handle": "underground_echoes",
                "display_name": "Underground Echoes",
                "avatar_url": "https://images.unsplash.com/photo-1470225620780-dba8ba36b745?auto=format&fit=crop&w=400&q=80",
                "did": "did:key:z6MkqR7P9Yvj4B4M4a9vXw1z8r1d5k4p3q2m1n0",
                "nostr_pubkey": "6ef0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f40",
                "rss_feed_url": "",
                "lightning_address": "underground@walletofsatoshi.com",
                "safety_tier": SafetyTier.GENERAL,
                "tracks": [
                    {
                        "title": "Midnight Warehouse Rave (Live Vinyl Recording)",
                        "album_or_show": "Underground Volume 4",
                        "kind": TrackKind.ALBUM,
                        "enclosure_url": "",
                        "external_provider": AudioProvider.SPOTIFY,
                        "external_url": "https://open.spotify.com/album/37i9dQZF1DX4t95Pao1y8w",
                        "cover_art_url": "https://images.unsplash.com/photo-1492684223066-81342ee5ff30?auto=format&fit=crop&w=500&q=80",
                        "duration_seconds": 3600,
                        "safety_tier": SafetyTier.GENERAL,
                        "v4v_splits_json": [
                            {
                                "name": "DJ Collective",
                                "type": "lnurl",
                                "address": "underground@walletofsatoshi.com",
                                "split": 100,
                            },
                        ],
                    },
                ],
            },
        ]

        total_creators = 0
        total_tracks = 0

        for c_data in demo_creators:
            tracks_data = c_data.pop("tracks")
            creator, _ = AudioCreator.objects.update_or_create(
                clar_creator_id=c_data["clar_creator_id"],
                defaults={
                    **c_data,
                    "last_synced_at": timezone.now(),
                },
            )
            total_creators += 1

            for t_data in tracks_data:
                AudioTrack.objects.update_or_create(
                    creator=creator,
                    title=t_data["title"],
                    defaults={
                        **t_data,
                        "published_at": timezone.now(),
                    },
                )
                total_tracks += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded {total_creators} demo audio creators "
                f"and {total_tracks} tracks!"
            )
        )
