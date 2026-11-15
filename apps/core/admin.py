from django.contrib import admin

from apps.core.models import AudioCreator, AudioTrack


@admin.register(AudioCreator)
class AudioCreatorAdmin(admin.ModelAdmin):
    list_display = (
        "handle",
        "display_name",
        "lightning_address",
        "safety_tier",
        "clar_creator_id",
        "last_synced_at",
    )
    search_fields = ("handle", "display_name", "did", "nostr_pubkey", "lightning_address")
    list_filter = ("safety_tier", "last_synced_at")
    readonly_fields = ("id", "created_at")


@admin.register(AudioTrack)
class AudioTrackAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "creator",
        "kind",
        "external_provider",
        "safety_tier",
        "duration_seconds",
        "published_at",
    )
    search_fields = (
        "title",
        "album_or_show",
        "creator__handle",
        "blossom_sha256",
        "enclosure_url",
        "external_url",
    )
    list_filter = ("kind", "external_provider", "safety_tier", "published_at")
    readonly_fields = ("id", "published_at")
