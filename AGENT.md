# AGENT.md: Operational Contract for Autonomous & Human Engineers

**Satellite:** `iyou_hear` (`hear.iyou.me`)  
**Ecosystem:** Omni-Social Sovereign Mesh  
**Role:** Zero-Custody Audio, Podcast & Value-for-Value (V4V) Stream Satellite  
**Standard Specification:** `OMNI-CREATOR-SPEC-V1` (§2.4, §3, §4, §5.4, §6) & `STANDARD_UI_SPECIFICATION.md` (v2.2.0)  
**Port:** `8031` | **Accent:** `amber` (`#F59E0B`) | **License:** `AGPL-3.0`  
**OIDC Client ID:** `iyou-hear-satellite-client`  

---

## 1. Project Mission & Identity

`iyou_hear` is a distraction-free, zero-custody sovereign audio, music, stem, and podcast player with native Value-for-Value (V4V) micro-payment routing in the Omni-Social sovereign mesh. Operating alongside sibling creator satellites (`iyou_clar` for identity and attestation authority, `iyou_show` for video channels, and `iyou_muse` for museum-grade visual exhibitions), `iyou_hear` empowers musicians, sound designers, and podcasters to stream high-fidelity audio directly from sovereign Blossom `BUD-01` content-addressed blobs and Podcasting 2.0 RSS enclosures, routing streaming satoshis and boostagrams directly to creator Lightning wallets and split trees without platform escrow.

---

## 2. The 7 Uncompromising Invariants of `iyou_hear`

Every autonomous agent, AI assistant, and human engineer operating in this repository MUST preserve these seven architectural invariants under all circumstances:

### Invariant 1: Zero-Custody Storage Invariant
- **Zero Raw Audio Payloads:** Never store binary audio files (`.mp3`, `.flac`, `.ogg`, `.wav`, `.m4a`) in SQLite, PostgreSQL, or local repository disk storage (`OMNI-CREATOR-SPEC-V1` §4.2).
- **Metadata-Only Data Models (`apps/core/models.py`):** Store strictly cryptographic content-addressed SHA-256 hashes (`blossom_sha256`), direct Blossom stream URLs (`blossom_url`), podcast audio enclosure URLs (`enclosure_url`), external provider identifiers, and Podcasting 2.0 `podcast:valueRecipient` split arrays (`v4v_splits_json`).

### Invariant 2: Blossom-First Failover Cascade
- **Sovereign Hierarchy:** Audio playback follows a strict three-tier cascade (`apps/core/playback.py`):
  1. **Primary:** Sovereign Blossom `BUD-01` Direct Stream (content-addressed SHA-256 blob).
  2. **Secondary:** Podcasting 2.0 RSS `<enclosure>` Direct Stream (`<audio>` HTML5 compatible).
  3. **Tertiary:** External Platform Embed / Outbound Link (`bandcamp`, `spotify`, `soundcloud`, `apple_music`).
- **Indicator Badges:** When Blossom is active, display the `[ ⚡ Sovereign Blossom Stream ]` badge. Never fail silently.

### Invariant 3: Zero-Escrow Value-for-Value (V4V) Invariant
- **No Platform Escrow:** `iyou_hear` MUST NOT take custody of user funds or escrow micropayments (`OMNI-CREATOR-SPEC-V1` §2.4).
- **Direct Settlement:** Micropayments, per-minute streaming sats, and boostagrams route directly to recipient node pubkeys or Lightning addresses (LUD-16) parsed from Podcasting 2.0 `<podcast:valueRecipient>` tags.

### Invariant 4: Anti-Algorithm & Anti-Noise Invariant
- **No Autoplay Doom Loops:** Never implement algorithmic autoplay rabbit holes, engagement dopamine loops, or uncurated recommendation engines. Playback occurs solely on explicit user intent.
- **Zero Audio Ads:** Never inject interstitial audio ads, pre-roll commercials, or telemetry trackers into audio streams.

### Invariant 5: Inherited `dep.bracket` Youth Ring-Fencing
- **Enclave Policy Invariant (`apps/core/guard.py`):** Consume the `dep.bracket` token claim from OIDC identity tokens and session claims (`OMNI-CREATOR-SPEC-V1` §4.1).
  - `U14`: Walled-garden experience restricted exclusively to `safety_tier = "all_ages"`. Non-compliant tracks raise `Http404`.
  - `U14_U18`: Discovery restricted to `safety_tier__in = ["all_ages", "teen_safe"]`. Any interaction navigating out to external third-party platforms requires the `.dep-interstitial-guard` modal (`templates/includes/_interstitial_guard_modal.html`).
  - `ADULT`: Unrestricted catalog access.

### Invariant 6: Zero-CDN Runtime Asset Rule (Rules 7 & 8)
- **Rule 7 (No Runtime Compilers):** Never load `cdn.tailwindcss.com` or runtime Babel/Tailwind script compilers. Tailwind CSS MUST be statically compiled to `static/css/output.css` via `npm run build:css`.
- **Rule 8 (Zero CDN Dependencies):** Persistent player logic, icons, and fonts must be hosted locally within `static/`.

### Invariant 7: Cookie & Port Isolation
- **Cookie Isolation:** Retain satellite-isolated cookie identifiers:
  ```python
  SESSION_COOKIE_NAME = "hear_sessionid"
  CSRF_COOKIE_NAME = "hear_csrftoken"
  ```
- **Port Contract:** Local development binds to `127.0.0.1:8031`. `CLAR_BASE_URL` defaults to `http://127.0.0.1:8004` when `DEBUG=True` and `https://clar.iyou.me` when `DEBUG=False`.

---

## 3. Repository Architecture Map

```
~/CODE_BASE/iyou_hear/
├── config/
│   ├── settings.py           # Django settings, PKCE OIDC, amber palette, cookie isolation
│   ├── urls.py               # Root urlconf routing to apps.core.urls
│   ├── wsgi.py               # WSGI entrypoint
│   └── asgi.py               # ASGI entrypoint
├── apps/
│   └── core/
│       ├── models.py         # AudioCreator, AudioTrack, SafetyTier, TrackKind, AudioProvider
│       ├── views.py          # StreamView, CreatorListView, CreatorDetailView, TrackDetailView, SyncView
│       ├── urls.py           # Core urlconf & API routes
│       ├── playback.py       # resolve_audio_source failover cascade engine
│       ├── clar_sync.py      # iyou_clar manifest sync & defused Podcasting 2.0 XML parser
│       ├── guard.py          # Inherited dep.bracket youth ring-fencing
│       ├── auth_pkce.py      # Secretless S256 PKCE OIDC authentication engine
│       ├── context_processors.py # hear_context injecting satellite identity & amber accents
│       ├── admin.py          # Admin registrations
│       ├── management/commands/seed_demo_audio.py # Demo audio seeder
│       └── tests.py          # 24 conformance unit/integration tests
├── templates/
│   ├── base.html             # 4-Layer UI chassis with persistent player dock
│   ├── core/
│   │   ├── stream.html       # Audio stream feed & category filter pills
│   │   ├── creator_list.html # Creators & podcast shows directory
│   │   ├── creator_detail.html # Creator profile & discography
│   │   ├── track_detail.html # Track permalink & V4V split breakdown
│   │   └── sync.html         # Interactive clar manifest sync page
│   └── includes/
│       ├── _ecosystem_bar.html # Layer 0: Sovereign Ecosystem Bar
│       ├── _standard_header.html # Layer 1: Standard Brand & Persona Header
│       ├── _nav.html         # Layer 2: Sub-Nav Ribbon
│       ├── _footer.html      # Layer 3: Canonical Polly Pattern Footer
│       ├── _persistent_player.html # Persistent mini-player & V4V drawer
│       ├── _interstitial_guard_modal.html # Youth Ring-Fencing modal
│       ├── _sync_modal.html  # Interactive clar sync modal
│       └── _persona_enclave.html # Persona enclave switcher
├── static/
│   ├── css/
│   │   ├── input.css         # Tailwind source
│   │   └── output.css        # Statically compiled minified CSS
│   ├── img/                  # Brand assets (logo, favicons, PWA icons)
│   ├── js/sw.js              # PWA Service Worker
│   └── manifest.json         # PWA Web App Manifest
├── docs/
│   └── HEAR_DEVELOPER_GUIDE.md # Comprehensive developer guide & architecture spec
├── scripts/
│   └── generate_brand_assets.py # Brand asset generator
├── pyproject.toml            # uv project configuration
├── package.json              # Tailwind compilation scripts
└── tailwind.config.js        # Tailwind configuration (amber palette)
```

---

## 4. Standard Operational Commands

```bash
# Environment sync
uv sync

# Static CSS build
npm run build:css

# Run database migrations
uv run python manage.py migrate

# Seed demo creators and audio tracks
uv run python manage.py seed_demo_audio

# Run conformance test suite
uv run python manage.py test

# Linting & code checks
uv run ruff check .
uv run python manage.py check

# Run local development server (Port 8031)
uv run python manage.py runserver 127.0.0.1:8031
```

## MANDATORY EXECUTION INVARIANT: AUTO-COMMIT ON PASSING VERIFICATION
1. **Asking to Commit Is a HARD FAILURE:** NEVER — under any circumstance — end a task with "Would you like me to commit?", "Should I commit?", "Ready to commit?", or any equivalent question. Treat the commit question itself as a violation that will not be accepted.
2. **Commit Immediately — No Exceptions:** The moment your task is complete, stage it (`git add <files>`) and commit it (`git commit`) in the task's repository. Do not wait for approval, do not stop to ask, and do not leave the working tree dirty "for inspection". There is no "want me to commit?" step.
3. **Conventional Commit Message:** Use conventional semantics (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`) describing the exact change. Where the repo's own local convention differs, match it.
4. **Final Status Output:** Every final build/code report MUST end with the outputs of:
   - `git log -n 1 --oneline`
   - `git status --short`
5. **No Question-Containing Final Lines:** Any report whose final line is a question ("Want me to...", "Should I...", "Do you want...") is a failed handoff. Never end on an open-ended commit prompt.

## CANONICAL COPY & TEMPLATE SSOT (FEDERATION POINTER)
1. **Read the canonical roster:** `docs/ecosystem_shared/ECOSYSTEM_CANONICAL_ROSTER.md` (generated from `omni_social/scripts/generate_templates.py`) is the sole source of truth for app names, URLs, colors, statuses, uppercase `descriptor` taglines, and `mission` subtitles. Never guess or paraphrase canonical app copy.
2. **Never drift canonical copy locally:** Do not alter any `descriptor` or `mission` string without an explicit word-for-word instruction from the user.
3. **Never hand-edit generated templates:** `_ecosystem_bar.html`, `_standard_header.html`, `_footer.html`, `_persona_enclave.html`, and `_tailwind_safe_init.html` are generated artifacts. Apply approved changes centrally in `omni_social`: edit `ECOSYSTEM_CATALOG`, run `.venv/bin/python scripts/regenerate_all.py`, then `.venv/bin/python scripts/sync_ecosystem_specs.py`.
