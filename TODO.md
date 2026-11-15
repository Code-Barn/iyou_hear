# iyou_hear Milestone & Roadmap Tracker

**Repository:** `iyou_hear` (`hear.iyou.me`)  
**Specification Reference:** `OMNI-CREATOR-SPEC-V1` Priority 4 (§2.4, §3, §4, §5.4, §6)  

---

## Completed Milestones

- [x] **Phase 1: Repository Chassis, Zero-Custody Models, PKCE OIDC & Invariants**
  - [x] Initialize repository with flat layout (no `src/`) and `pyproject.toml` dependencies (`django>=5.2`, `django-environ`, `requests`, `whitenoise[brotli]`, `pillow`, `mozilla-django-oidc`, `ruff`).
  - [x] Configure isolated satellite cookies (`SESSION_COOKIE_NAME = "hear_sessionid"`, `CSRF_COOKIE_NAME = "hear_csrftoken"`), dev port `8031`, domain `hear.iyou.me`, and `amber` (`#F59E0B`) accent palette.
  - [x] Implement Secretless PKCE (`S256`) OIDC authentication (`apps/core/auth_pkce.py`) targeting `IDP_BASE_PUBLIC_URL` (`https://iyou.me`) with client ID `iyou-hear-satellite-client`.
  - [x] Create zero-custody data models (`AudioCreator`, `AudioTrack`) storing only cryptographic hashes, direct enclosure URLs, and Podcasting 2.0 split trees per `OMNI-CREATOR-SPEC-V1` §4.2.
  - [x] Configure environment-aware `CLAR_BASE_URL` defaulting to `http://127.0.0.1:8004` when `DEBUG=True` and `https://clar.iyou.me` when `DEBUG=False`.

- [x] **Phase 2: Canonical iyou_clar Manifest Sync, Podcasting 2.0 Parser & Demo Seeder**
  - [x] Implement `apps/core/clar_sync.py` with `fetch_clar_manifest()` and `sync_creator_from_manifest()`.
  - [x] Build safe XML parser `parse_podcast_rss_feed()` using `xml.etree.ElementTree` defused against entity expansion attacks (Billion Laughs / Quadratic Blowup).
  - [x] Extract audio `<enclosure>` URLs, durations, cover images, and Podcasting 2.0 `<podcast:value>` / `<podcast:valueRecipient>` Lightning split trees.
  - [x] Build interactive `/sync/` page and Layer 2 `_sync_modal.html` (`[ ⚡ + Sync from clar ]`).
  - [x] Author `seed_demo_audio` management command provisioning demo creators (`@elena_dance`, `@cosmicensemble`, `@sovereignbeats`, `@underground_echoes`) with Blossom streams, RSS enclosures, external providers, and V4V split trees.

- [x] **Phase 3: Persistent Mini-Player Dock, Blossom Failover Cascade & V4V Drawer**
  - [x] Implement `resolve_audio_source()` with 3-tier cascade: Blossom BUD-01 direct stream -> RSS `<enclosure>` direct stream -> external embed/outbound link.
  - [x] Build bottom persistent HTML5 audio player dock with track scrubber, playback speed cycling (`1x`, `1.25x`, `1.5x`, `2x`), and `[ ⚡ Sovereign Blossom Stream ]` indicator badge.
  - [x] Build `[ ⚡ Boost / V4V Splits ]` drawer displaying artist Lightning address (LUD-16), split percentages, and instant boost triggers.
  - [x] Strictly zero algorithmic autoplay rabbit holes or audio ad injections.

- [x] **Phase 4: Youth Ring-Fencing & Canonical 4-Layer UI Chassis**
  - [x] Enforce inherited `dep.bracket` youth ring-fencing (`U14`, `U14_U18`, `ADULT`) and `.dep-interstitial-guard` modal.
  - [x] Construct Canonical 4-Layer UI:
    - Layer 0: Sovereign Ecosystem Bar (`_ecosystem_bar.html`)
    - Layer 1: Standard Brand & Persona Header (`_standard_header.html` with `HEAR` badge and amber accents)
    - Layer 2: Sub-Nav Ribbon (`_nav.html`: `[ 🎧 Stream ]`, `[ 🎙️ Creators ]`, `[ ⚡ + Sync from clar ]`)
    - Layer 3: Canonical Mascot Footer (`_footer.html` - The Polly Pattern)
  - [x] Generate amber satellite brand assets via Pillow (`logo_square_light.png`, `logo_square_dark.png`, `icon-192.png`, `icon-512.png`, `favicon.ico`).
  - [x] Statically compile Tailwind CSS (`npm run build:css`) conforming to Rule 7.
  - [x] Author comprehensive 24-test conformance suite passing 100% green.
  - [x] Author `AGENT.md`, `docs/HEAR_DEVELOPER_GUIDE.md`, and `README.md`.

---

## Upcoming Roadmap

- [ ] **Phase 5: WebLN In-Browser Streaming Sats**
  - [ ] Implement WebLN (`window.webln`) continuous per-minute satoshi streaming during audio playback.
  - [ ] Support LNDhub, Alby, and Cashu wallet connection for automated stream-as-you-listen sat routing.
  - [ ] Add boostagram text messages attached to streaming sats.

- [ ] **Phase 6: Nostr Kind 1063 Audio Blob & Kind 30023 Long-Form Ingestion**
  - [ ] Connect to sovereign relays (`ws://127.0.0.1:9003`) to ingest Kind 1063 audio blobs and Kind 30023 long-form audio posts.
  - [ ] Support NIP-57 Zaps directly from player controls to creator Nostr pubkeys.

- [ ] **Phase 7: Offline Audio Caching & k3s_vm Cluster Deployment**
  - [ ] PWA offline blob caching via CacheStorage API for previously listened tracks.
  - [ ] Author Kubernetes Helm chart (`charts/iyou-hear`) for deployment onto `k3s_vm`.
