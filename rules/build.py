#!/usr/bin/env python3
"""Create one reviewable Shadowrocket release. No production paths are written here."""
import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import sys

from sources import CN_GROUPS, HK_DAILY, MEDIA, collect, group_rule

HERE = Path(__file__).resolve().parent
TOKEN = "{release}"

def fingerprint(data):
    return hashlib.sha256(data.encode()).hexdigest()

def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)

def release_id(files, missing_approved):
    """Hash the templates before inserting the ID into their own URLs."""
    payload = {"files": files, "missing_approved": missing_approved} if missing_approved else files
    return fingerprint(canonical(payload))

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def approved(rules, names):
    """Preserve upstream matcher types for exactly the reviewed source names."""
    allowed = set(names)
    return {rule for rule in rules if rule.split(",")[0] in ("DOMAIN", "DOMAIN-SUFFIX")
            and rule.split(",")[1] in allowed}

def geo_inputs(snapshot, initial):
    visited, active, result = set(), set(), set()
    def visit(name):
        if name in active:
            raise ValueError("cyclic v2fly include: " + name)
        if name in visited:
            return
        active.add(name)
        entry = snapshot["geo-" + name]
        result.update(entry["rules"])
        for child in entry["includes"]:
            visit(child)
        active.remove(name)
        visited.add(name)
    for name in initial:
        visit(name)
    return result

# These shared suffixes would make unrelated tenants or protected services direct.
SHARED_SUFFIXES = set("""
    google.com youtube.com googleapis.com googleusercontent.com gstatic.com azure.com
    cloudfront.net amazonaws.com facebook.com fbcdn.net akamaized.net orstatic.com stripe.com
    volces.com aliyuncs.com myqcloud.com bcebos.com baidubce.com clouddn.com
    qiniucdn.com qiniudn.com qcloudcdn.com aliyuncdn.com jcloudcs.com xip.io
    upyun.com byteplus.com byteplusapi.com
""".split())


def domain_matches(rule, host):
    kind, domain = rule.split(",")[:2]
    return host == domain or (kind == "DOMAIN-SUFFIX" and host.endswith("." + domain))


def mainland_sources(snapshot, protected, hk_only):
    selected, report = set(), {}
    protected_domains = {line.split(",")[1] for line in protected if line.startswith("DOMAIN-SUFFIX,")}
    for name in ("china-acl", "china-dusk"):
        record = snapshot[name]
        deferred = record["deferred"].copy()
        included = set()
        for rule in record["rules"]:
            kind, target, *_ = rule.split(",")
            if kind == "DOMAIN-SUFFIX" and target in SHARED_SUFFIXES:
                deferred[rule] = "Shared suffix would send unrelated services or tenants DIRECT."
            elif rule in protected or (kind.startswith("DOMAIN") and any(
                    target == domain or target.endswith("." + domain) for domain in protected_domains)):
                deferred[rule] = "Covered by an explicit protected PROXY rule."
            elif kind.startswith("DOMAIN") and any(
                    domain_matches(other, target) or domain_matches(rule, other.split(",")[1])
                    for other in hk_only):
                deferred[rule] = "Overlaps a service configured for DIRECT only in Hong Kong."
            else:
                included.add(rule)
        selected.update(included)
        report[name] = {"source_rows": record["source_rows"], "included_unique": len(included),
                        "deferred": dict(sorted(deferred.items())),
                        "duplicate_rows": record["source_rows"] - len(record["rules"]) - len(record["deferred"])}
    return selected, report


def groups_from(snapshot, policy):
    groups = {}
    for name, spec in policy["local"].items():
        rules = {group_rule("DOMAIN", host) for host in spec["exact"]}
        rules.update(group_rule("DOMAIN-SUFFIX", domain) for domain in spec["suffix"])
        groups[name] = rules
    groups["protected"].update(geo_inputs(snapshot, ["openai", "anthropic"]))
    groups["protected"].update(snapshot["claude"]["rules"])
    groups["protected"].update(snapshot["voice"]["rules"])
    # If either the official feed or the maintained conversion is stale, hold the build.
    zoom = set(snapshot["zoom-ip4"]["rules"]) | set(snapshot["zoom-ip6"]["rules"])
    if zoom != set(snapshot["zoom-crosscheck"]["rules"]):
        raise ValueError("Zoom official and community Meetings CIDRs differ; inspect both inputs")
    if not all(r.startswith("DOMAIN-SUFFIX,") for r in snapshot["zoom-domains"]["rules"]):
        raise ValueError("unexpected Zoom domain matcher")
    groups["zoom"] = zoom | set(snapshot["zoom-domains"]["rules"])
    sources_policy = policy["approved_sources"]
    groups["mainland"].update(approved(geo_inputs(snapshot, CN_GROUPS), sources_policy["mainland"]))
    groups["mainland"].update(snapshot["tencent-meeting"]["rules"])
    media_inputs = geo_inputs(snapshot, MEDIA)
    for group in ("media", "hk-services"):
        groups.setdefault(group, set()).update(approved(media_inputs, sources_policy[group]))
    groups["hk-personal"].update(approved(geo_inputs(snapshot, HK_DAILY), sources_policy["hk-personal"]))
    groups.setdefault("international-ai", set()).update(
        approved(geo_inputs(snapshot, ["category-ai-!cn"]), sources_policy["international-ai"]))
    hk_only = groups["hk-personal"] | groups["media"] | groups["international-ai"]
    china, report = mainland_sources(snapshot, groups["protected"], hk_only)
    groups["mainland"].update(china)
    for name, rules in groups.items():
        if not rules:
            raise ValueError(f"empty output group: {name}")
    return groups, report

def license_comments(snapshot, group):
    applies = {"media": ["v2fly"], "hk-services": ["v2fly"], "hk-personal": ["v2fly"], "international-ai": ["v2fly"],
               "mainland": ["acl", "dusk", "v2fly"]}
    notices = []
    if group == "mainland":
        notices += ["Modified: China lists combined with policy exceptions; v2fly service records and local rules added.",
                    "ACL4SSR-derived list licensed under CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/",
                    "Attribution: " + snapshot["china-acl"]["url"], "Attribution: " + snapshot["china-dusk"]["url"],
                    "Tencent Meeting dedicated cloud hosts: " + snapshot["tencent-meeting"]["url"]]
    if group in ("international-ai", "media", "hk-services", "hk-personal", "mainland"):
        notices += ["Selected service records from https://github.com/v2fly/domain-list-community; filtered and converted."]
    if group == "zoom":
        notices += ["Official Zoom Meetings network data: " + snapshot[n]["url"] for n in ("zoom-ip4", "zoom-ip6")]
        notices += ["Zoom service domains: " + snapshot["zoom-domains"]["url"]]
    for key in applies.get(group, []):
        if key != "acl":  # CC BY-SA is linked above and preserved with the input snapshot.
            notices.extend(snapshot["license-" + key]["text"].splitlines())
    return "".join("# " + line + "\n" for line in notices)

def append_policy(line, policy):
    typ, value, *opts = line.split(",")
    return ",".join([typ, value, policy] + opts)

def approved_gaps(files, groups, policy, orders):
    """Report approved names missing their group or shadowed in a mode that uses it."""
    missing = set()
    for group, names in policy["approved_sources"].items():
        for host in names:
            labels = host.split(".")
            matched = ("DOMAIN," + host in groups[group] or
                       any("DOMAIN-SUFFIX," + ".".join(labels[i:]) in groups[group]
                           for i in range(len(labels))))
            for profile, order in orders.items():
                action = dict(order).get(group)
                if action and (not matched or route(files, profile, host) != action):
                    missing.add(group + "\t" + host)
    return sorted(missing)

def build(snapshot, policy, base):
    groups, mainland_report = groups_from(snapshot, policy)
    if TOKEN in base:
        raise ValueError("unexpected template token inside base")
    common_direct = [(group, "DIRECT") for group in ("apple", "zoom", "mainland", "hk-services")]
    # Outside Hong Kong these domains rely on FINAL,PROXY. A direct rule for
    # even one subdomain would defeat that fallback.
    for group, _ in common_direct:
        for rule in groups[group]:
            if not rule.startswith("DOMAIN"):
                continue
            host = rule.split(",")[1]
            for ai_rule in groups["international-ai"]:
                if domain_matches(ai_rule, host) or domain_matches(rule, ai_rule.split(",")[1]):
                    raise ValueError(f"Conflicting mainland routes: {group} {rule} and {ai_rule}")
    orders = {
        "default": [("protected", "PROXY")] + common_direct,
        "hk": [("protected", "PROXY"), ("international-ai", "DIRECT")] + common_direct
              + [("hk-personal", "DIRECT"), ("media", "DIRECT")],
    }
    referenced = {group for order in orders.values() for group, _ in order}
    mismatch = referenced.symmetric_difference(groups)
    if mismatch:
        raise ValueError("Generated groups and profile references disagree: " + ", ".join(sorted(mismatch)))
    files = {}
    for name, rules in groups.items():
        if name != "protected":
            files[name + ".list"] = license_comments(snapshot, name) + "\n".join(sorted(rules)) + "\n"
    direct, protected, layout = [], [], {}
    for profile, order in orders.items():
        lines = []
        for name, action in order:
            footprint = [f"{profile}\t{name}\t{r}" for r in sorted(groups[name])]
            (direct if action == "DIRECT" else protected).extend(footprint)
            if name == "protected":
                # Keep the identity/payment overrides even when a phone has lost its rule-set cache.
                lines.extend(append_policy(r, action) for r in sorted(groups[name]))
            else:
                url = f"{policy['public_origin']}/r/{TOKEN}/{name}.list"
                lines.append(f"RULE-SET,{url},{action}")
        lines += ["# Claude community rules (ma-wenqian): " + snapshot["claude"]["url"]]
        lines += ["# " + line for line in snapshot["license-claude"]["text"].splitlines()]
        lines += ["# OpenAI and Anthropic domain records (v2fly): " + snapshot["geo-" + service]["url"]
                  for service in ("openai", "anthropic")]
        lines += ["# " + line for line in snapshot["license-v2fly"]["text"].splitlines()]
        rules_text = "\n".join(lines) + "\n"
        if profile == "default":
            # Keep the legacy module functional for clients still using an older base.
            header = ["#!name=Default (legacy)", "#!desc=After refreshing base.conf, disable this module."]
            marker = "[Rule]\n"
            if base.count(marker) != 1:
                raise ValueError("Expected one base rule section")
            files["base.conf"] = "# Release " + TOKEN + "\n" + base.replace(marker, marker + rules_text)
        else:
            # Common rules here also support clients that refresh HK before the base.
            header = ["#!name=Hong Kong (HK only)", "#!desc=Turn on in Hong Kong and off when you leave.",
                      "# Listed AI, messaging, and media hosts connect directly in Hong Kong.",
                      "# Protected sign-in and verification hosts still use the proxy."]
        files[profile + ".module"] = "\n".join(header + ["# Release " + TOKEN, "[Rule]"]) + "\n" + rules_text
        layout[profile] = order
    # Module order includes inline data, but data changes have their own footprint checks.
    layout_sha = fingerprint(canonical({"base": base, "order": layout, "origin": policy["public_origin"],
                                        "template": ["inline-protected"]}))
    missing = approved_gaps(files, groups, policy, orders)
    # A policy-only change can add a missing expectation without changing client rules.
    # Give such a candidate a distinct ID so it can be reviewed against the active one.
    release = release_id(files, missing)
    files = {name: body.replace(TOKEN, release) for name, body in files.items()}
    manifest = {
        "release_id": release, "layout_sha256": layout_sha,
        "files": {name: fingerprint(body) for name, body in files.items()},
        "sources": {name: {k: entry[k] for k in ("url", "commit", "sha256")} for name, entry in snapshot.items()},
        "mainland_sources": mainland_report,
        "direct_rules": sorted(direct), "protected_rules": sorted(protected), "missing_approved": missing,
    }
    return files, manifest

def route(files, profile, target, *additional_profiles):
    """Evaluate only the grammar emitted here, using the actual generated module and list bytes."""
    try:
        ip = ipaddress.ip_address(target)
    except ValueError:
        ip = None
    def matches(rule):
        kind, value, *_ = rule.split(",")
        if kind == "DOMAIN": return ip is None and target == value
        if kind == "DOMAIN-SUFFIX": return ip is None and (target == value or target.endswith("." + value))
        if kind in ("IP-CIDR", "IP-CIDR6"): return ip is not None and ip in ipaddress.ip_network(value)
        raise ValueError(rule)
    lines = []
    for name in (profile, *additional_profiles):
        if name != "none":
            lines.extend(files[name + ".module"].partition("[Rule]")[2].splitlines())
    base_rules = files["base.conf"].partition("[Rule]")[2].strip().splitlines()
    if not base_rules or base_rules[-1] != "FINAL,PROXY,force-remote-dns":
        raise ValueError("unexpected base final route")
    lines.extend(base_rules[:-1])
    for line in lines:
        if not line or line.startswith(("#", "[")):
            continue
        kind, value, action, *_ = line.split(",")
        if kind == "RULE-SET":
            body = files[value.rsplit("/", 1)[1]].splitlines()
            if any(matches(r) for r in body if r and not r.startswith("#")):
                return action
        elif matches(line):
            return action
    return "PROXY"

def verify(files, manifest):
    for name, digest in manifest["files"].items():
        if fingerprint(files[name]) != digest:
            raise ValueError(f"digest mismatch: {name}")
    for line in HERE.joinpath("fixtures.tsv").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        target, cn, hk = line.split()
        for profiles, expected in ((("default",), cn), (("hk",), hk), (("default", "hk"), hk),
                                   (("hk", "default"), hk), (("none",), cn)):
            actual = route(files, profiles[0], target, *profiles[1:])
            if actual != expected:
                raise ValueError(f"{profiles}: {target}: expected {expected}, got {actual}")
    for name in ("base.conf", "default.module", "hk.module"):
        records = [l for l in files[name].splitlines() if l.startswith("RULE-SET,")]
        for row in records:
            if not re.fullmatch("RULE-SET," + re.escape(read_json(HERE / "policy.json")["public_origin"]) + "/r/" + manifest["release_id"]
                                + r"/[a-z][a-z0-9-]*\.list,(PROXY|DIRECT)", row):
                raise ValueError(f"invalid release reference in {name}: {row}")
    for line in manifest["direct_rules"]:
        profile, group, rule = line.split("\t")
        if rule.startswith("IP-") and (group not in ("zoom", "mainland") or not rule.endswith(",no-resolve")):
            raise ValueError("unexpected direct IP range: " + line)
        if rule.startswith("DOMAIN-SUFFIX,"):
            domain = rule.split(",")[1]
            if domain in SHARED_SUFFIXES:
                raise ValueError("overbroad direct suffix: " + line)
            if "." not in domain:
                raise ValueError("unexpected direct TLD: " + line)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="resolve and validate current upstream inputs")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
        parser.error("--output must be a new or empty directory")
    if args.online:
        data = collect()
    else:
        seed = HERE / "seed/sources.json"
        expected = (HERE / "seed/SHA256SUMS").read_text().split()[0]
        if hashlib.sha256(seed.read_bytes()).hexdigest() != expected:
            raise ValueError("bundled snapshot failed SHA-256 check")
        data = read_json(seed)
    files, manifest = build(data, read_json(HERE / "policy.json"), (HERE / "base.conf").read_text())
    verify(files, manifest)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (args.output / name).write_text(body, encoding="utf-8")
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(f"Validated {manifest['release_id']}: {len(data)} sources, {len(files)} public files.")

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        sys.exit(f"Build stopped: {exc}")
