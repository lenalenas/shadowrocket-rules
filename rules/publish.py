"""Stage checked files for preview. Promote only the reviewed bytes to v1."""
import argparse
import hashlib
import json
import re
import shutil

from build import TOKEN, canonical, fingerprint
from pathlib import Path

ENTRY = ("base.conf", "default.module", "hk.module")
LISTS = ("apple.list", "hk-personal.list", "hk-services.list", "international-ai.list",
         "mainland.list", "media.list", "zoom.list")
HEX = re.compile("[0-9a-f]{64}")


def active_id(root):
    if not (root / "v1").exists():
        return None
    match = re.search(r"/r/([0-9a-f]{64})/", (root / "v1/default.module").read_text())
    if not match:
        raise ValueError("Invalid active module")
    return match[1]


def rules(path, release_id):
    return [line.replace(release_id, "{id}") for line in path.read_text().splitlines()
            if line.strip() and (not line.startswith("#") or line.startswith("#!"))]


def stage(root, build):
    manifest = json.loads((build / "manifest.json").read_text())
    rid = manifest["release_id"]
    if not HEX.fullmatch(rid) or set(manifest["files"]) != set(ENTRY + LISTS):
        raise ValueError("Unexpected release inventory")
    candidate = root / "r" / rid
    candidate.mkdir(parents=True, exist_ok=True)
    for name in ENTRY + LISTS:
        data = (build / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != manifest["files"][name]:
            raise ValueError("Invalid digest: " + name)
        out = candidate / name
        if out.exists() and out.read_bytes() != data:
            raise ValueError("Immutable release collision")
        out.write_bytes(data)
    gaps = manifest["missing_approved"]
    if gaps:
        metadata = root / "review-metadata"
        metadata.mkdir(exist_ok=True)
        (metadata / (rid + ".json")).write_text(canonical(gaps))
    verify_candidate(root, rid)
    old = active_id(root)
    if old == rid:
        return rid, "unchanged", []
    reasons = []
    if (root / "withdrawn" / rid).exists():
        reasons.append("Previously rolled back; explicit approval required.")
    if not old:
        reasons.append("First release requires iPhone acceptance.")
    else:
        previous = root / "r" / old
        for name in ENTRY + LISTS:
            before = rules(previous / name, old)
            after = rules(candidate / name, rid)
            if before != after:
                reasons.append(f"{name}: routing content changed ({len(before)} to {len(after)} lines).")
    if manifest["missing_approved"]:
        reasons.append("Missing approved domains: " + ", ".join(manifest["missing_approved"]))
    if reasons:
        return rid, "review", reasons
    promote(root, rid, old)
    return rid, "published", []


def verify_candidate(root, rid):
    candidate = root / "r" / rid
    if set(p.name for p in candidate.iterdir()) != set(ENTRY + LISTS):
        raise ValueError("Incomplete preview")
    files = {}
    for name in ENTRY + LISTS:
        body = (candidate / name).read_bytes().decode()
        if TOKEN in body:
            raise ValueError("Unresolved release token in " + name)
        files[name] = body.replace(rid, TOKEN)
    metadata = root / "review-metadata" / (rid + ".json")
    gaps = json.loads(metadata.read_text()) if metadata.exists() else []
    payload = {"files": files, "missing_approved": gaps} if gaps else files
    if fingerprint(canonical(payload)) != rid:
        raise ValueError("Preview content does not match release ID")


def promote(root, rid, expected, *, rollback=False):
    if not HEX.fullmatch(rid) or active_id(root) != expected:
        raise ValueError("Invalid release ID or active version changed")
    candidate = root / "r" / rid
    verify_candidate(root, rid)
    if rollback and expected and expected != rid:
        (root / "withdrawn").mkdir(exist_ok=True)
        (root / "withdrawn" / expected).touch()
    (root / "v1").mkdir(exist_ok=True)
    for name in ENTRY:
        shutil.copyfile(candidate / name, root / "v1" / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("publication", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--candidate", type=Path)
    group.add_argument("--approve")
    parser.add_argument("--rollback", action="store_true")
    parser.add_argument("--expected", default="none")
    parser.add_argument("--outputs", type=Path, required=True)
    args = parser.parse_args()
    if args.approve:
        promote(args.publication, args.approve, None if args.expected == "none" else args.expected, rollback=args.rollback)
        rid, status, reasons = args.approve, "published", []
    else:
        rid, status, reasons = stage(args.publication, args.candidate)
    with args.outputs.open("a") as stream:
        print("rid=" + rid, "status=" + status,
              "previous=" + (active_id(args.publication) or "none"), sep="\n", file=stream)
    print(rid, status, *reasons, sep="\n")
