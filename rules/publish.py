"""Publish checked online updates and keep immutable releases for rollback."""
import argparse
import hashlib
import json
import math
import re
import shutil

from build import TOKEN, canonical, release_id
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


def routing(directory):
    return {name: rules(directory / name, directory.name) for name in ENTRY + LISTS}


def layout(lines):
    # A contiguous block of inline protected hosts can grow without moving
    # behind a DIRECT list. Keep its position in the comparison.
    result = []
    for line in lines:
        if line.startswith(("DOMAIN,", "DOMAIN-SUFFIX,", "IP-CIDR,", "IP-CIDR6,")) and ",PROXY" in line:
            if result and result[-1] == "<protected>":
                continue
            line = "<protected>"
        result.append(line)
    return result


def review_reasons(before, after):
    """Count replacements twice, but count shared inline proxy rules only once."""
    reasons = []
    changes = set()
    for name in ENTRY + LISTS:
        old, new = before[name], after[name]
        if old == new:
            continue
        if name in ENTRY:
            if layout(old) != layout(new):
                reasons.append(f"{name}: configuration or routing order changed.")
            if any(r.startswith(("DOMAIN", "IP-")) for r in set(old) - set(new)):
                reasons.append(f"{name}: protected route removed.")
        elif any(r.startswith("IP-") for r in set(old) ^ set(new)):
            reasons.append(f"{name}: DIRECT network ranges changed.")
        delta = set(old) ^ set(new)
        if len(delta) > max(3, math.ceil(len(old) * 0.05)):
            reasons.append(f"{name}: {len(delta)} additions and removals exceed the file limit.")
        changes.update(("inline" if name in ENTRY else name, r) for r in delta)
    if len(changes) > 50:
        reasons.append(f"{len(changes)} additions and removals exceed the release limit.")
    return reasons


def stage(root, build, *, online=False):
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
    if old and online:
        verify_candidate(root, old)
        previous = root / "r" / old
        if any((root / "v1" / name).read_bytes() != (previous / name).read_bytes() for name in ENTRY):
            raise ValueError("Active subscription differs from its immutable release")
    if old == rid:
        return rid, "unchanged", []
    if not online:
        return rid, "preview", []
    reasons = []
    after = routing(candidate)
    for marker in (root / "withdrawn").glob("*"):
        if marker.name == rid or routing(root / "r" / marker.name) == after:
            reasons.append("Previously rolled back; explicit approval required.")
            break
    if not old:
        reasons.append("First release requires iPhone acceptance.")
    else:
        reasons.extend(review_reasons(routing(previous), after))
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
    if release_id(files, gaps) != rid:
        raise ValueError("Preview content does not match release ID")


def promote(root, rid, expected, *, rollback=False):
    if not HEX.fullmatch(rid) or active_id(root) != expected:
        raise ValueError("Invalid release ID or active version changed")
    candidate = root / "r" / rid
    verify_candidate(root, rid)
    if rollback and expected and expected != rid:
        (root / "withdrawn").mkdir(exist_ok=True)
        (root / "withdrawn" / expected).touch()
    if expected and expected != rid:
        (root / "previous").write_text("" if rollback else expected + "\n")
    (root / "v1").mkdir(exist_ok=True)
    for name in ENTRY:
        shutil.copyfile(candidate / name, root / "v1" / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("publication", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--candidate", type=Path)
    group.add_argument("--approve")
    parser.add_argument("--online", action="store_true")
    parser.add_argument("--rollback", action="store_true")
    parser.add_argument("--expected", default="none")
    parser.add_argument("--outputs", type=Path, required=True)
    args = parser.parse_args()
    if args.approve:
        promote(args.publication, args.approve, None if args.expected == "none" else args.expected, rollback=args.rollback)
        rid, status, reasons = args.approve, "published", []
    else:
        rid, status, reasons = stage(args.publication, args.candidate, online=args.online)
    with args.outputs.open("a") as stream:
        if status == "review":
            digest = hashlib.sha256(canonical(routing(args.publication / "r" / rid)).encode()).hexdigest()
            print("routing=" + digest, file=stream)
        print("rid=" + rid, "status=" + status,
              "previous=" + (active_id(args.publication) or "none"), sep="\n", file=stream)
    print(rid, status, *reasons, sep="\n")
