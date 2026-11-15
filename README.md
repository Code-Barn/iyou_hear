# iyou_hear (hear.iyou.me)

**Zero-Custody Audio, Podcast & Value-for-Value (V4V) Stream Satellite**  
**Specification Identifier:** `OMNI-CREATOR-SPEC-V1` (§2.4, §3, §4, §5.4, §6)  
**Standard UI Specification:** `STANDARD_UI_SPECIFICATION.md` (v2.2.0)  
**Domain:** `hear.iyou.me` | **Dev Port:** `8031` | **Accent Palette:** `amber` (`#F59E0B`)  
**Cookie Isolation:** `SESSION_COOKIE_NAME = "hear_sessionid"`, `CSRF_COOKIE_NAME = "hear_csrftoken"`  
**Developer Manual:** [`docs/HEAR_DEVELOPER_GUIDE.md`](docs/HEAR_DEVELOPER_GUIDE.md) | **Agent Contract:** [`AGENT.md`](AGENT.md)  

---

## 1. System Vision & Architecture

`iyou_hear` is a distraction-free, zero-custody sovereign audio player, Podcasting 2.0 RSS aggregator, and non-custodial Value-for-Value (V4V) stream router in the Omni-Social sovereign mesh. Operating in strict adherence to `OMNI-CREATOR-SPEC-V1` and the **Zero-Custody Storage Rule**, `iyou_hear` connects listeners directly to artists and podcasters without platform escrow or audio ad injections:

- **Zero-Custody Storage:** Strictly zero binary audio files (`.mp3`, `.flac`, `.ogg`, `.wav`) stored in relational databases or local disks. Stores only content-addressed Blossom `BUD-01` SHA-256 hashes, RSS enclosure stream URLs, and Podcasting 2.0 split recipient trees.
- **Canonical `iyou_clar` Manifest Sync:** Ingests creator audio profiles directly from `iyou_clar` (`GET <CLAR_BASE_URL>/api/v1/creators/by-handle/@<handle>/manifest.json`) via `/sync/`, the interactive `[ ⚡ + Sync from clar ]` modal, or the REST API.
- **Safe Podcasting 2.0 XML / RSS Parser:** Defused XML parser protecting against entity expansion attacks (Billion Laughs / Quadratic Blowup), extracting `<enclosure>`, `<itunes:duration>`, and `<podcast:value>` / `<podcast:valueRecipient>` Lightning split percentages.
- **Persistent Bottom Player Dock:** HTML5 audio dock with track scrubber, playback speed cycling (`1x`, `1.25x`, `1.5x`, `2x`), and the `[ ⚡ Sovereign Blossom Stream ]` indicator badge.
- **Value-for-Value (V4V) Drawer:** Direct slide-over drawer visualizing multi-party Lightning split percentages, the artist's Lightning address (LUD-16), and instant boost triggers (`500`, `1,000`, `5,000` sats).
- **Blossom Failover Cascade:** Probes sovereign Blossom `BUD-01` mirrors first via `HEAD` request. Streams direct content-addressed audio if responsive; automatically fails over to direct RSS enclosures, and finally external embeds (Bandcamp, Spotify, SoundCloud).
- **Youth Ring-Fencing (`dep.bracket`):**
  - `U14`: Walled garden strictly filtering `safety_tier = "all_ages"`.
  - `U14_U18`: Safe discovery excluding explicit tracks + prompting the `.dep-interstitial-guard` modal before opening external third-party links.
  - `ADULT`: Full unrestricted catalog access.
- **Canonical 4-Layer UI Chassis:** Layer 0 (`_ecosystem_bar.html`), Layer 1 (`_standard_header.html` with `HEAR` badge and amber accents), Layer 2 (`_nav.html`), and Layer 3 Polly Pattern (`_footer.html`).

---

## 2. Quickstart & Local Development

```bash
# 1. Install dependencies
uv sync
npm install

# 2. Build static Tailwind CSS (Rule 7: Statically compiled CSS)
npm run build:css

# 3. Apply database migrations
uv run python manage.py migrate

# 4. Seed demo creators & audio tracks (idempotent)
uv run python manage.py seed_demo_audio

# 5. Run Conformance Test Suite (24/24 passing)
uv run python manage.py test

# 6. Verify linting & system checks
uv run ruff check .
uv run python manage.py check

# 7. Start development server on port 8031
uv run python manage.py runserver 127.0.0.1:8031
```

---

## 3. Conformance Test Suite

The test suite in `apps/core/tests.py` verifies all test vectors defined in `OMNI-CREATOR-SPEC-V1`:
- `ConformanceManifestSyncTestCase`: Validates JSON schema ingestion, creator upsert, and multi-platform parsing.
- `Podcasting20ParserTestCase`: Verifies entity expansion defusing, `<enclosure>` extraction, and `<podcast:valueRecipient>` split percentages.
- `PlaybackFailoverCascadeTestCase`: Tests Blossom BUD-01 -> RSS enclosure -> external embed fallback hierarchy.
- `YouthRingFencingTestCase`: Verifies `U14`, `U14_U18`, and `ADULT` discovery rules.
- `ZeroCustodyStorageInvariantsTestCase`: Asserts zero FileField/ImageField binary upload fields exist on data models.
- `ViewsAndApiTestCase`: Verifies all HTML views, JSON APIs, and PWA manifest/service worker endpoints.

---

## 4. License

Affero General Public License v3.0 (`AGPL-3.0`). Part of the Omni-Social sovereign mesh.
