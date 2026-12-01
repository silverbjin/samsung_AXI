"""Trusted runtime evidence binding. Never grants acceptance or motion authority."""
import hashlib
import json
import re
from smartdish_e_perf_profile import resolve

RUNTIME = ("world_sha256", "robot_sha256", "bridge_sha256", "map_sha256",
           "localization_map_sha256", "params_sha256", "observer_plugin_sha256")

def expected(profile, ai_mode, source_sha, run_id, runtime_hashes):
    if type(runtime_hashes) is not dict or set(runtime_hashes) != set(RUNTIME):
        raise ValueError("PERF_RUNTIME_HASH_SET")
    if not all(type(v) is str and re.fullmatch("[0-9a-f]{64}", v) for v in runtime_hashes.values()):
        raise ValueError("PERF_RUNTIME_HASH_VALUE")
    result = dict(profile_contract=resolve(profile, ai_mode, source_sha, run_id),
                  runtime_hashes=dict(runtime_hashes))
    result["manifest_sha256"] = hashlib.sha256(json.dumps(
        result, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")).hexdigest()
    return result

def attach(evidence, profile, ai_off):
    """Called by trusted runner before launch; no physical configuration changes."""
    from smartdish_e_perf_runtime_manifest import build
    if type(ai_off) is not bool or "perf_runtime_manifest" in evidence:
        raise ValueError("PERF_RUNTIME_BINDING")
    mode = "OFF" if ai_off else "ON"
    hashes = {k:evidence[k] for k in RUNTIME}
    args = (profile, mode, evidence["source_sha"], str(evidence["run_id"]), hashes)
    truth = expected(*args)
    candidate = build(*args)
    if json.dumps(candidate,sort_keys=True,separators=(",",":"),ensure_ascii=True) != json.dumps(truth,sort_keys=True,separators=(",",":"),ensure_ascii=True) or hashes != {k:evidence[k] for k in RUNTIME}:
        raise ValueError("PERF_RUNTIME_CANDIDATE_DRIFT")
    # Serialize trusted truth, not an agent-owned mutable object.
    evidence["perf_runtime_manifest"] = truth

def verify(evidence, source, run, ai_off, *, acceptance=True):
    """Independent exact recomputation; caller must first verify archive integrity."""
    if type(ai_off) is not bool or evidence["source_sha"] != source or str(evidence["run_id"]) != str(run):
        raise ValueError("PERF_RUNTIME_IDENTITY")
    manifest = evidence["perf_runtime_manifest"]
    profile = manifest["profile_contract"]["profile"]
    truth = expected(profile, "OFF" if ai_off else "ON", source, str(run),
                     {k:evidence[k] for k in RUNTIME})
    if json.dumps(manifest,sort_keys=True,separators=(",",":"),ensure_ascii=True) != json.dumps(truth,sort_keys=True,separators=(",",":"),ensure_ascii=True):
        raise ValueError("PERF_RUNTIME_MANIFEST_DRIFT")
    if acceptance and profile != "ACCEPT":
        raise ValueError("PERF_RUNTIME_PROFILE_NOT_ACCEPT")
    return truth

def verify_archive(evidence, repo, source, run, ai_off):
    """Historical compatibility only when exact source proves no hook."""
    if "perf_runtime_manifest" in evidence:
        return verify(evidence, source, run, ai_off)
    import subprocess
    if not isinstance(source, str) or not re.fullmatch("[0-9a-f]{40}", source):
        raise ValueError("PERF_RUNTIME_SOURCE")
    try:
        text = subprocess.check_output(
            ["git", "-C", str(repo), "show", source+":scripts/smartdish_a04_no_goal.py"],
            text=True, timeout=10)
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError("PERF_RUNTIME_SOURCE_UNPROVEN") from exc
    if "perf_runtime_binding" in text or "perf_runtime_manifest" in text:
        raise ValueError("PERF_RUNTIME_MANIFEST_MISSING")
    return None
