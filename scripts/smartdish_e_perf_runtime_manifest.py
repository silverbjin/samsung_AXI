"""PERF05 candidate slot: no runtime activation until independently verified."""
import hashlib
import json
import re
from smartdish_e_perf_profile import resolve

def build(profile, ai_mode, source_sha, run_id, runtime_hashes):
    runtime_keys = ("world_sha256", "robot_sha256", "bridge_sha256",
                    "map_sha256", "localization_map_sha256", "params_sha256",
                    "observer_plugin_sha256")
    if type(runtime_hashes) is not dict or set(runtime_hashes) != set(runtime_keys):
        raise ValueError("PERF_RUNTIME_HASH_SET")
    if not all(type(v) is str and re.fullmatch("[0-9a-f]{64}", v) for v in runtime_hashes.values()):
        raise ValueError("PERF_RUNTIME_HASH_VALUE")
    result = dict(profile_contract=resolve(profile, ai_mode, source_sha, run_id),
                  runtime_hashes=dict(runtime_hashes))
    result["manifest_sha256"] = hashlib.sha256(json.dumps(
        result, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")).hexdigest()
    return result
