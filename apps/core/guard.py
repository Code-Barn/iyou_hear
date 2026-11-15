"""
Inherited dep.bracket Youth Ring-Fencing for iyou_hear.
Conforms strictly to OMNI-CREATOR-SPEC-V1 §4.1 and OMNI-DEP-GRAD-SPEC-V1.
"""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet

from apps.core.models import SafetyTier


def get_user_dep_bracket(user_or_request: Any) -> str:
    """
    Extract dep.bracket claim from request, user, or session.
    Conforms to OMNI-CREATOR-SPEC-V1 §4.1 and OMNI-DEP-GRAD-SPEC-V1.
    Values:
    - U14: Strict child whitelist (safety_tier="all_ages")
    - U14_U18: Teen safe (safety_tier in ["all_ages", "teen_safe"]),
      external links interstitial guard
    - ADULT: Full catalog access
    """
    claims: dict[str, Any] = {}
    if hasattr(user_or_request, "session") and hasattr(user_or_request.session, "get"):
        claims = user_or_request.session.get("oidc_claims", {}) or {}

    if hasattr(user_or_request, "user"):
        request = user_or_request
        user = getattr(request, "user", None)
        if user and getattr(user, "is_authenticated", False):
            if hasattr(user, "claims") and isinstance(user.claims, dict):
                claims = user.claims
            elif hasattr(request, "session") and hasattr(request.session, "get"):
                claims = request.session.get("oidc_claims", {}) or claims
        elif hasattr(request, "session") and hasattr(request.session, "get"):
            claims = request.session.get("oidc_claims", {}) or claims
        if not claims and hasattr(user, "claims") and isinstance(user.claims, dict):
            claims = user.claims
    elif hasattr(user_or_request, "claims") and isinstance(user_or_request.claims, dict):
        claims = user_or_request.claims

    session_bracket = None
    if hasattr(user_or_request, "session") and hasattr(user_or_request.session, "get"):
        session_bracket = user_or_request.session.get("dep.bracket")

    bracket = claims.get("dep.bracket") or session_bracket or "ADULT"
    if bracket in ("U14_U18", "U14-U18"):
        return "U14_U18"
    if bracket == "U14":
        return "U14"
    return "ADULT"


def filter_tracks_for_bracket(queryset: QuerySet, bracket_or_request: Any) -> QuerySet:
    """
    Filter AudioTrack QuerySet according to youth ring-fencing rules (OMNI-CREATOR-SPEC-V1 §4.1).
    - U14: strictly safety_tier="all_ages"
    - U14_U18: safety_tier in ["all_ages", "teen_safe"]
    - ADULT: unrestricted
    """
    if isinstance(bracket_or_request, str):
        bracket = bracket_or_request
        if bracket in ("U14_U18", "U14-U18"):
            bracket = "U14_U18"
    else:
        bracket = get_user_dep_bracket(bracket_or_request)

    if bracket == "U14":
        return queryset.filter(safety_tier=SafetyTier.ALL_AGES)
    elif bracket == "U14_U18":
        return queryset.filter(safety_tier__in=[SafetyTier.ALL_AGES, SafetyTier.TEEN_SAFE])
    return queryset


def filter_creators_for_bracket(queryset: QuerySet, bracket_or_request: Any) -> QuerySet:
    """
    Filter AudioCreator QuerySet according to youth ring-fencing rules.
    - U14: strictly safety_tier="all_ages"
    - U14_U18: safety_tier in ["all_ages", "teen_safe"]
    - ADULT: unrestricted
    """
    if isinstance(bracket_or_request, str):
        bracket = bracket_or_request
        if bracket in ("U14_U18", "U14-U18"):
            bracket = "U14_U18"
    else:
        bracket = get_user_dep_bracket(bracket_or_request)

    if bracket == "U14":
        return queryset.filter(safety_tier=SafetyTier.ALL_AGES)
    elif bracket == "U14_U18":
        return queryset.filter(safety_tier__in=[SafetyTier.ALL_AGES, SafetyTier.TEEN_SAFE])
    return queryset
