#!/usr/bin/env python3
"""Check an already built release using just its iPhone-facing text files."""

import argparse
import ipaddress
import re
from pathlib import Path
from urllib.parse import urlparse


CASES = {
    # host: (mainland, Hong Kong)
    "chatgpt.com": ("PROXY", "PROXY"),
    "api.anthropic.com": ("PROXY", "PROXY"),
    "claude.ai": ("PROXY", "PROXY"),
    "accounts.youtube.com": ("PROXY", "PROXY"),
    "www.youtube.com": ("PROXY", "PROXY"),
    "youtubei.googleapis.com": ("PROXY", "PROXY"),
    "oauth2.googleapis.com": ("PROXY", "PROXY"),
    "openidconnect.googleapis.com": ("PROXY", "PROXY"),
    "accounts.google.com": ("PROXY", "PROXY"),
    "appleid.apple.com": ("PROXY", "PROXY"),
    "humb.apple.com": ("PROXY", "PROXY"),
    "register.appattest.apple.com": ("PROXY", "PROXY"),
    "api.stripe.com": ("PROXY", "PROXY"),
    "gemini.google.com": ("PROXY", "DIRECT"),
    "r1---sn-example.googlevideo.com": ("PROXY", "DIRECT"),
    "i.ytimg.com": ("PROXY", "DIRECT"),
    "static5.orstatic.com": ("DIRECT", "DIRECT"),
    "www.gov.hk": ("DIRECT", "DIRECT"),
    "zoom.us": ("DIRECT", "DIRECT"),
    "www.taobao.com": ("DIRECT", "DIRECT"),
    "api.weixin.qq.com": ("DIRECT", "DIRECT"),
    "example.com": ("PROXY", "PROXY"),
    "www.unknown-tenant.example.cn": ("PROXY", "PROXY"),
    "tenant.cloudfront.net": ("PROXY", "PROXY"),
    "tenant.googleapis.com": ("PROXY", "PROXY"),
    "privacy-check.example": ("PROXY", "PROXY"),
    "203.0.113.4": ("PROXY", "PROXY"),
    "2001:db8::4": ("PROXY", "PROXY"),
}


def lines(path, section=None):
    active = section is None
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if line.startswith("["):
            active = line.casefold() == f"[{section}]".casefold()
        elif active and line and not line.startswith(("#", "//", ";")):
            yield line


def read_published_rules(module, release):
    for row in lines(module, "rule"):
        fields = [x.strip() for x in row.split(",")]
        kind = fields[0]
        if kind == "FINAL":
            yield kind, None, fields[1]
        elif kind in ("RULE-SET", "DOMAIN-SET"):
            url = urlparse(fields[1])
            path = url.path.split("/")
            prefix = ["", "lenalenas", "shadowrocket-rules", "release", "r", release.name]
            if (url.scheme, url.netloc) != ("https", "raw.githubusercontent.com") or path[:-1] != prefix or url.query or url.fragment:
                raise ValueError(f"{module.name}: mutable or nonlocal dependency {url.path}")
            if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}\.list", path[-1]):
                raise ValueError(f"unexpected public path: {url.path}")
            for rule in lines(release / path[-1]):
                if kind == "DOMAIN-SET":
                    if rule.startswith("."):
                        yield "DOMAIN-SUFFIX", rule[1:], fields[2]
                    else:
                        yield "DOMAIN", rule, fields[2]
                else:
                    rule_fields = [x.strip() for x in rule.split(",")]
                    yield rule_fields[0], rule_fields[1], fields[2]
        else:
            yield kind, fields[1], fields[2]


def route(rules, host):
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    for kind, target, policy in rules:
        if kind == "FINAL":
            return policy
        if kind == "DOMAIN":
            matches = host == target
        elif kind == "DOMAIN-SUFFIX":
            matches = host == target or host.endswith("." + target)
        elif kind in ("IP-CIDR", "IP-CIDR6"):
            matches = ip is not None and ip in ipaddress.ip_network(target)
        else:
            raise ValueError(f"unreviewed rule class: {kind}")
        if matches:
            return policy
    raise AssertionError("Missing FINAL")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path, help=".../r/<64-character release ID>")
    parser.add_argument("--rollback", action="store_true",
                        help="Allow standalone profiles when restoring a pre-stacking release")
    args = parser.parse_args()
    release = args.release.resolve()
    if not re.fullmatch(r"[a-f0-9]{64}", release.name):
        parser.error("Expected a release ID as the last directory name")
    base = release / "base.conf"
    base_rules = list(lines(base, "rule"))
    if base_rules[-1] != "FINAL,PROXY,force-remote-dns":
        raise SystemExit("Unexpected FINAL policy")
    errors = []
    modes = [(("default.module",), 0), (("hk.module",), 1)]
    legacy_default = any(row.endswith("/international-ai.list,PROXY")
                         for row in lines(release / "default.module", "rule"))
    if not (args.rollback and legacy_default):
        modes.extend([((), 0), (("default.module", "hk.module"), 1), (("hk.module", "default.module"), 1)])
    for modules, index in modes:
        rules = [rule for name in (*modules, "base.conf")
                 for rule in read_published_rules(release / name, release)]
        for host, expected in CASES.items():
            actual = route(rules, host)
            if actual != expected[index]:
                errors.append(f"{modules}: {host}: expected {expected[index]}, found {actual}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"PASS {len(CASES) * len(modes)} route decisions in generated files ({release.name})")


if __name__ == "__main__":
    main()
