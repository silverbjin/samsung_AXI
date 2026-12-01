"""PERF05 configuration contract, not connected to live runtime yet."""

import hashlib
import json
import re


def resolve(profile, ai_mode, source_sha, run_id):
    if profile is None:
        profile = "ACCEPT"
    if not isinstance(profile, str) or profile not in ("DEV", "PRODUCT", "ACCEPT", "FORENSIC"):
        raise ValueError("invalid profile")
    if not isinstance(ai_mode, str) or ai_mode not in ("OFF", "ON"):
        raise ValueError("invalid ai_mode")
    if not isinstance(source_sha, str) or re.fullmatch(r"[0-9a-f]{40}", source_sha) is None:
        raise ValueError("invalid source_sha")
    if not isinstance(run_id, str) or re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", run_id) is None:
        raise ValueError("invalid run_id")

    result = {
        "schema_version": 1,
        "profile": profile,
        "ai_mode": ai_mode,
        "source_sha": source_sha,
        "run_id": run_id,
        "required": {
            "guard": True,
            "health": True,
            "raw_dds": True,
            "historical_tf": True,
            "contact_ecm": True,
            "strict_b": True,
            "provenance": True,
        },
        "profile_eligible": profile == "ACCEPT",
        "motion_authorization": "NONE",
    }
    canonical = json.dumps(
        result,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    result["config_sha256"] = hashlib.sha256(canonical).hexdigest()
    return result
