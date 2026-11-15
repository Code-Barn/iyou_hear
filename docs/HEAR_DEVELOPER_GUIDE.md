# iyou_hear Developer Guide

**Document Identifier:** `HEAR-DEV-GUIDE-V1`  
**Application Slug:** `hear` | **Domain:** `hear.iyou.me` | **Dev Port:** `8031`  
**Palette:** `amber` (`#F59E0B`) | **Cookie Space:** `hear_sessionid`, `hear_csrftoken`  
**Normative Specifications:** `OMNI-CREATOR-SPEC-V1` (§2.4, §3, §4, §5.4, §6) & `STANDARD_UI_SPECIFICATION.md` (v2.2.0)  

---

## 1. System Architecture & Ecosystem Role

### 1.1 The Sovereign Audio & Value-for-Value Paradigm

In the legacy streaming ecosystem, music distributors and podcast networks hold creators captive behind walled gardens, taking 30–80% cuts of royalties, injecting unskippable ads, and trapping payment flows in opaque escrow accounts.

`iyou_hear` activates the fourth priority tier of `OMNI-CREATOR-SPEC-V1`, functioning as the sovereign audio aggregator, Podcasting 2.0 RSS ingester, and non-custodial Value-for-Value (V4V) micropayment router across the Omni-Social mesh:

```
                                  ┌─────────────────────────────┐
                                  │           iyou_idp          │
                                  │ (Root Sovereign Auth & DIDs)│
                                  └──────────────┬──────────────┘
                                                 │ PKCE OIDC (S256)
                                                 ▼
┌────────────────────────┐        ┌─────────────────────────────┐        ┌────────────────────────┐
│       iyou_clar        │        │          iyou_hear          │        │       iyou_show        │
│ (Attestation Authority)│ ─────► │    (Sovereign Audio & V4V)  │ ◄────► │ (Video Channel Indexer)│
│ CreatorPlatformLink    │  HTTP  │   Blossom / RSS / Splits    │  Mesh  │   Zero-Custody Plyr    │
└────────────────────────┘  JSON  └──────────────┬──────────────┘        └────────────────────────┘
                                                 │
                                                 ▼
                                  ┌─────────────────────────────┐
                                  │     Direct Lightning Rails  │
                                  │   (LUD-16 & Ecash Splits)   │
                                  └─────────────────────────────┘
```

- **`iyou_clar` (`clar.iyou.me`, Port 8004):** Canonical directory ledger for creator profiles, platform link attestations (`bandcamp`, `spotify`, `soundcloud`, `apple_music`, `rss_feed`, `blossom_mirror`), and consensus metadata.
- **`iyou_hear` (`hear.iyou.me`, Port 8031):** Sovereign audio player and V4V stream router. Ingests manifests and Podcasting 2.0 RSS feeds, resolves audio playback streams, and visualizes multi-party Lightning split trees.
- **`Blossom BUD-01` Hubs:** Content-addressed media nodes storing immutable audio blobs identified by SHA-256 hashes.
- **Direct Lightning & Ecash Rails:** Streaming sats and boostagrams bypass `iyou_hear` servers entirely, routing point-to-point to creator nodes.

### 1.2 Secretless PKCE (`S256`) OIDC Ingress (`apps/core/auth_pkce.py`)

`iyou_hear` implements confidential client-free, zero-shared-secret OIDC ingress targeting `https://iyou.me` (`IDP_BASE_PUBLIC_URL`):

1. **Authorization Request (`PKCEOIDCAuthenticationRequestView`):**
   - Generates a high-entropy cryptographically secure random `code_verifier` (RFC 7636).
   - Computes `code_challenge = BASE64URL-ENCODE(SHA256(ASCII(code_verifier)))` (`code_challenge_method = "S256"`).
   - Stores the verifier in signed encrypted session cookies (`hear_sessionid`).
2. **Callback Ingress (`PKCEOIDCAuthenticationCallbackView`):**
   - Transmits `code_verifier` in the token exchange payload to `OIDC_OP_TOKEN_ENDPOINT`.
   - Verifies the ID token signature against `OIDC_OP_JWKS_ENDPOINT` using `RS256`.
   - Extracts identity claims and `dep.bracket` for youth ring-fencing.

---

## 2. Zero-Custody Storage & Data Models (`apps/core/models.py`)

In strict adherence to `OMNI-CREATOR-SPEC-V1` §4.2, `iyou_hear` maintains zero binary audio uploads in SQLite, PostgreSQL, or local disk. The database stores metadata, cryptographic hashes, stream URLs, and split trees:

### 2.1 `AudioCreator` Model
- `id` (UUID PK)
- `clar_creator_id` (UUID, unique indexed from `iyou_clar`)
- `handle` (SlugField, unique)
- `display_name` (CharField)
- `did` (CharField, e.g. `did:key:...`)
- `nostr_pubkey` (CharField 64-hex)
- `avatar_url` (URLField)
- `rss_feed_url` (URLField, blank=True)
- `lightning_address` (CharField, e.g. `artist@getalby.com`)
- `safety_tier` (`all_ages`, `teen_safe`, `general`)
- `last_synced_at` (DateTimeField)

### 2.2 `AudioTrack` Model
- `id` (UUID PK)
- `creator` (FK `AudioCreator`)
- `title` (CharField)
- `album_or_show` (CharField, blank=True)
- `kind` (`track`, `album`, `podcast_episode`, `live_stream`)
- `blossom_sha256` (CharField 64-hex, blank=True)
- `blossom_url` (URLField, blank=True)
- `enclosure_url` (URLField, blank=True)
- `external_provider` (`bandcamp`, `spotify`, `soundcloud`, `apple_music`, `tidal`, `deezer`, `qobuz`, `rss`, `blossom`, `custom`)
- `external_url` (URLField)
- `cover_art_url` (URLField, blank=True)
- `duration_seconds` (PositiveIntegerField, null=True, blank=True)
- `v4v_splits_json` (JSONField, default=list — Podcasting 2.0 `podcast:valueRecipient` split trees)
- `safety_tier` (`all_ages`, `teen_safe`, `general`)
- `published_at` (DateTimeField)

---

## 3. Podcasting 2.0 RSS & V4V Parser (`apps/core/clar_sync.py`)

### 3.1 Entity Expansion Guard (Safe XML)
The feed parser defuses input XML against Billion Laughs, Quadratic Blowup, and external entity injection attacks prior to parsing:

```python
def defuse_xml_string(xml_text: str) -> str:
    if re.search(r"<!ENTITY", xml_text, re.IGNORECASE):
        raise ValueError("Security violation: XML entity declarations (<!ENTITY) are prohibited.")
    if re.search(r"<!DOCTYPE[^>]*\[", xml_text, re.IGNORECASE):
        raise ValueError("Security violation: Internal DTD subsets are prohibited.")
    return xml_text
```

### 3.2 Value-for-Value `<podcast:value>` Extraction
The parser inspects both channel-level and item-level `<podcast:value>` tags, extracting split recipients:

```xml
<podcast:value type="lightning" method="keysend">
  <podcast:valueRecipient name="Elena" type="lnurl" address="elena@getalby.com" split="85" />
  <podcast:valueRecipient name="Mastering" type="lnurl" address="sound@getalby.com" split="15" />
</podcast:value>
```

---

## 4. Persistent Player & Blossom Failover Cascade

### 4.1 Resolution Cascade (`apps/core/playback.py`)
Audio stream source resolution conforms to the following strict hierarchy:

```
[ Track Play Request ]
         │
         ▼
[ Blossom Hash/URL Present? ] ──(Yes)──► [ Probe Blossom Responsive? ] ──(Yes)──► [ Sovereign Blossom BUD-01 Stream ]
         │ (No)                                        │ (No / Offline)
         ├─────────────────────────────────────────────┘
         ▼
[ Enclosure URL Present? ] ────(Yes)─────────────────────────────────────────────► [ RSS Enclosure Direct Stream ]
         │ (No)
         ▼
[ External Platform Link ] ──────────────────────────────────────────────────────► [ Outbound / Embed Fallback ]
```

### 4.2 Persistent HTML5 Dock & V4V Drawer
The bottom dock stays persistent across page navigation with:
- Track scrubber with seek interaction
- Playback rate cycler (`1x`, `1.25x`, `1.5x`, `2x`)
- Sovereign Blossom badge (`[ ⚡ Sovereign Blossom Stream ]`)
- Slide-over V4V drawer with copyable Lightning address, split percentages, and instant boost triggers (`500`, `1,000`, `5,000` sats).

---

## 5. Youth Ring-Fencing (`apps/core/guard.py`)

Minors in the Omni-Social mesh authenticate through parent-stewarded dependent identities (`OMNI-DEP-GRAD-SPEC-V1`):

| Token Claim | Catalog Filter | External Link Behavior |
|:---|:---|:---|
| `dep.bracket == "U14"` | Filter `safety_tier = "all_ages"` strictly. Non-compliant tracks raise `Http404`. | External streaming links blocked or walled. |
| `dep.bracket == "U14_U18"` | Filter `safety_tier__in = ["all_ages", "teen_safe"]`. | External third-party links guarded by `.dep-interstitial-guard` modal. |
| `dep.bracket == "ADULT"` | Unrestricted catalog access. | Direct outbound navigation. |

---

## 6. Verification & Test Suite

Run the full conformance test suite:
```bash
uv run python manage.py test
```

Expected result: 24 tests passing with zero failures and zero warnings.
