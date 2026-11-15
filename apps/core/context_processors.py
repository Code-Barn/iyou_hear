"""
Ecosystem context processor for iyou_hear (hear.iyou.me).
Injects satellite identity, amber palette, clar base URL, and youth ring-fencing brackets.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.http import HttpRequest


def hear_context(request: HttpRequest) -> dict[str, Any]:
    """Ecosystem context processor for iyou_hear."""
    user = getattr(request, "user", None)
    claims: dict[str, Any] = {}
    if user and getattr(user, "is_authenticated", False):
        if hasattr(user, "claims") and isinstance(user.claims, dict):
            claims = user.claims
        elif hasattr(request, "session"):
            claims = request.session.get("oidc_claims", {}) or {}
    elif hasattr(request, "session"):
        claims = request.session.get("oidc_claims", {}) or {}

    dep_bracket = claims.get("dep.bracket") or request.session.get("dep.bracket", "ADULT")
    if dep_bracket in ("U14_U18", "U14-U18"):
        dep_bracket = "U14_U18"
    elif dep_bracket != "U14":
        dep_bracket = "ADULT"

    is_u14 = dep_bracket == "U14"
    is_u14_u18 = dep_bracket == "U14_U18"
    is_dependent_youth = is_u14 or is_u14_u18

    return {
        "satellite_slug": getattr(settings, "SATELLITE_SLUG", "hear"),
        "satellite_name": getattr(settings, "SATELLITE_NAME", "iyou_hear"),
        "satellite_color": getattr(settings, "HEAR_ACCENT_COLOR", "amber"),
        "accent_hex": getattr(settings, "HEAR_ACCENT_HEX", "#F59E0B"),
        "clar_base_url": getattr(
            settings,
            "CLAR_BASE_URL",
            "http://127.0.0.1:8004"
            if getattr(settings, "DEBUG", False)
            else "https://clar.iyou.me",
        ),
        "dep_bracket": dep_bracket,
        "is_u14": is_u14,
        "is_u14_u18": is_u14_u18,
        "is_dependent_youth": is_dependent_youth,
    }
