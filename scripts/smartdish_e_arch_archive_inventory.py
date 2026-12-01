"""Read-only audit of two public historical CI ZIP/TAR archives, not B QA."""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile
import zipfile


def need(ok, code):
    if not ok:
        raise ValueError(code)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def safe(name):
    p = PurePosixPath(name)
    return bool(name) and not p.is_absolute() and ".." not in p.parts and "\\" not in name


def audit(path, zip_sha, source, run, artifact):
    raw = Path(path).read_bytes()
    need(len(raw) <= 80_000_000 and digest(raw) == zip_sha, "ARCH_ZIP_SHA")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = [i.filename for i in z.infolist() if not i.is_dir()]
        need(len(names) == len(set(names)) == 2 and all(safe(n) for n in names), "ARCH_ZIP_MEMBERS")
        tar_name = next(n for n in names if n.endswith("/a04-live.tar.gz") or n == "a04-live.tar.gz")
        side_name = tar_name + ".sha256"
        need(side_name in names, "ARCH_ZIP_SIDECAR")
        need(z.getinfo(tar_name).file_size <= 80_000_000 and z.getinfo(side_name).file_size < 4096, "ARCH_ZIP_SIZE")
        tar = z.read(tar_name)
        need(digest(tar) == z.read(side_name).decode().split()[0], "ARCH_TAR_SHA")
    hashes = {}
    meta = {}
    total = 0
    seen = set()
    keep = {"SHA256SUMS", "source_sha.txt", "upstream_sha.txt", "session/evidence.json"}
    with tarfile.open(fileobj=io.BytesIO(tar), mode="r:gz") as t:
        for m in t:
            need(safe(m.name) and (m.isfile() or m.isdir()) and not m.issparse()
                 and m.name not in seen and len(seen) < 3000, "ARCH_TAR_MEMBER")
            seen.add(m.name)
            need(m.name == "a04_live" or m.name.startswith("a04_live/"), "ARCH_TAR_ROOT")
            if not m.isfile():
                continue
            name = m.name.removeprefix("a04_live/")
            total += m.size
            need(m.size <= 400_000_000 and total < 1_000_000_000, "ARCH_TAR_SIZE")
            f = t.extractfile(m)
            h = hashlib.sha256()
            if name in keep:
                need(m.size <= 8_000_000, "ARCH_METADATA_SIZE")
                data = f.read()
                need(len(data) == m.size, "ARCH_MEMBER_SIZE")
                meta[name] = data
                h.update(data)
            else:
                read = 0
                while chunk := f.read(1024 * 1024):
                    h.update(chunk)
                    read += len(chunk)
                need(read == m.size, "ARCH_MEMBER_SIZE")
            hashes[name] = h.hexdigest()
    index = {}
    for line in meta["SHA256SUMS"].decode().splitlines():
        sha, name = line.split("  ", 1)
        name = name.removeprefix("./")
        need(safe(name) and name not in index and re.fullmatch("[0-9a-f]{64}", sha), "ARCH_INDEX")
        index[name] = sha
    hashes.pop("SHA256SUMS")
    need(index == hashes, "ARCH_INTERNAL_INDEX")
    e = json.loads(meta["session/evidence.json"])
    need(meta["source_sha.txt"].decode().strip() == source and e["source_sha"] == source
         and str(e["run_id"]) == str(run), "ARCH_IDENTITY")
    cfg = {name: h for name, h in hashes.items() if name.startswith("session/static/") and
           (name.endswith((".sdf", ".yaml", ".pgm", ".json")))}
    required = ("session/static/live_nav2.yaml", "session/static/candidate.pgm",
                "session/static/localization.pgm")
    need(all(k in cfg for k in required), "ARCH_CONFIG_INVENTORY")
    need(cfg[required[0]] == e["params_sha256"] and cfg[required[1]] == e["map_sha256"]
         and cfg[required[2]] == e["localization_map_sha256"], "ARCH_CONFIG_RECEIPT")
    return dict(artifact_id=artifact, historical_run_id=run, source_sha=source,
                zip_sha256=zip_sha, tar_sha256=digest(tar), internal_files=len(index),
                scope=e["scope"], session_verdict=e["verdict"],
                first_error=e.get("first_error"), upstream_sha=meta["upstream_sha.txt"].decode().strip(),
                actual_config_hashes=cfg, live_amcl_sensor_model=e.get("live_amcl_sensor_model"),
                independent_qa="NOT_REEXECUTED", release="HISTORICAL_INVENTORY_ONLY")


def main():
    a = audit(sys.argv[1], "55df964b31155cc554856530b3b903e3c39860cfd608ab4b3e6e6f48b20e7aea",
              "d2ec6f8b89f7bc423724bec13de9b3aa6a536cea", 46348091315, 15345378653)
    b = audit(sys.argv[2], "d42e932d74c78aa0fc49dd90d5cb6e47c6cc865e80b94a1eb4268367b24063af",
              "d2ec6f8b89f7bc423724bec13de9b3aa6a536cea", 46348091290, 15346395100)
    x, y = a["actual_config_hashes"], b["actual_config_hashes"]
    same = sorted(k for k in x.keys() & y.keys() if x[k] == y[k])
    different = sorted(k for k in x.keys() & y.keys() if x[k] != y[k])
    result = dict(scope="ARCH_G00_HISTORICAL_SYNTHETIC_AND_DOUBLE_NOT_AI_OFF_ON",
        artifacts=[a,b], identical=same, different=different,
        only_synthetic=sorted(x.keys()-y.keys()), only_double=sorted(y.keys()-x.keys()),
        historical_cold3_independent_qa="FAIL_POSITIVE_SUPPORT_PRESERVED",
        product_ai_off_on_comparison="NOT_RUN", result="INVENTORY_PASS_NOT_QUALIFICATION")
    Path(sys.argv[3]).write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps(dict(result=result["result"], internal_files=[a["internal_files"],b["internal_files"]],
          identical=len(same), different=len(different), scope=result["scope"])))


if __name__ == "__main__":
    main()
