"""Resolve each upstream branch once. Only parse data files; never execute remote code."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import ipaddress
import json
import os
import re
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

REPOS = {
    "claude": ("ma-wenqian/ai-proxy-rules", "main"),
    "acl": ("ACL4SSR/ACL4SSR", "master"),
    "dusk": ("DuskWander87/shadowrocket-config", "main"),
    "v2fly": ("v2fly/domain-list-community", "master"),
    "zoom": ("proxyBug/zoom-rules", "main"),
}
FILES = {
    "claude": ("claude", "rules/claude.list", "rules"),
    "china-acl": ("acl", "Clash/ChinaDomain.list", "domain-rules"),
    "china-dusk": ("dusk", "rules/ChinaDirect.list", "domain-rules"),
    "zoom-domains": ("zoom", "ZoomDomains.list", "rules"),
    "zoom-crosscheck": ("zoom", "rule/Shadowrocket/ZoomMeetings.list", "rules"),
    "license-acl": ("acl", "LICENCE", "license"),
    "license-dusk": ("dusk", "LICENSE", "license"),
    "license-claude": ("claude", "LICENSE", "license"),
    "license-v2fly": ("v2fly", "LICENSE", "license"),
}
FEEDS = {
    "tencent-meeting": ("https://cdn.meeting.tencent.com/upload/firewall/domain_ip.json", "wemeet"),
    "voice": ("https://openai.com/chatgpt-voice.json", "voice"),
    "zoom-ip4": ("https://assets.zoom.us/docs/ipranges/ZoomMeetings.txt", "ip4"),
    "zoom-ip6": ("https://assets.zoom.us/docs/ipranges/ZoomMeetings-IPv6.txt", "ip6"),
}
MEDIA = "youtube instagram netflix spotify openstreetmap tvb viu hkbn".split()
HK_DAILY = "whatsapp line signal telegram discord duckduckgo bing".split()
CN_GROUPS = "alibaba douyin jd meituan bilibili didi pinduoduo ctrip amap eleme kuaishou xiaohongshu".split()
DOMAIN = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?$")
INCLUDE = re.compile(r"[a-z0-9_!.-]{1,80}")

def download(url):
    request = Request(url, headers={"User-Agent": "sr-policy/1", "Accept-Encoding": "identity"})
    if request.host == "api.github.com" and url.startswith("https://"):
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            request.add_unredirected_header("Authorization", f"Bearer {token}")
    for attempt in range(2):
        try:
            with urlopen(request, timeout=25) as response:
                raw = response.read(4 * 1024 * 1024 + 1)
            break
        except (TimeoutError, URLError) as exc:
            reason = getattr(exc, "reason", exc)
            if attempt == 0 and isinstance(reason, TimeoutError):
                continue
            raise OSError(f"Download failed for {url}: {exc}") from exc
    if not raw or len(raw) > 4 * 1024 * 1024:
        raise ValueError(f"empty or oversized response from {url}")
    return raw

def group_rule(kind, value):
    value = value.lower()
    if kind in ("DOMAIN", "DOMAIN-SUFFIX"):
        if not DOMAIN.fullmatch(value) or re.fullmatch(r"[\d.]+", value):
            raise ValueError(f"invalid domain: {value}")
        return f"{kind},{value}"
    if kind in ("IP-CIDR", "IP-CIDR6"):
        net = ipaddress.ip_network(value, strict=True)
        if net.version != (4 if kind == "IP-CIDR" else 6) or not net.is_global:
            raise ValueError(f"unexpected public prefix: {value}")
        return f"{kind},{net},no-resolve"
    raise ValueError(f"unsupported output rule: {kind}")

def prefix_rule(value, version):
    return group_rule("IP-CIDR" if version == 4 else "IP-CIDR6", value)

def parse(raw, fmt):
    text = raw.decode("utf-8-sig")
    results, children = set(), set()
    deferred, rows = {}, 0
    if fmt == "license":
        if "License" not in text and "LICENSE" not in text and "Attribution-ShareAlike" not in text:
            raise ValueError("unexpected license content")
        return {"text": text}
    if fmt == "wemeet":
        # Read only exact host records under the Meeting tenant on Tencent's shared cloud.
        # Enterprise-only media IPs and the vendor's broad firewall wildcards stay out.
        feed = json.loads(text)
        for section in ("login_domains", "other_domains"):
            for service in feed[section]:
                for group in service["port_group"]:
                    for row in group["full_domain"]:
                        host = row["domain"].lower()
                        bucket = host.split(".", 1)[0]
                        if ((bucket.endswith("-1258344699") and host.endswith(".myqcloud.com"))
                                or host == "meeting-75420.gzc.vod.tencent-cloud.com"):
                            results.add(group_rule("DOMAIN", host))
    elif fmt == "voice":
        for entry in json.loads(text)["prefixes"]:
            if set(entry) == {"ipv4Prefix"}:
                results.add(prefix_rule(entry["ipv4Prefix"], 4))
            elif set(entry) == {"ipv6Prefix"}:
                results.add(prefix_rule(entry["ipv6Prefix"], 6))
            else:
                raise ValueError(f"unexpected voice object: {entry}")
    else:
        for original in text.splitlines():
            line = original.partition("#")[0].strip()
            if not line:
                continue
            if fmt in ("ip4", "ip6"):
                results.add(prefix_rule(line, int(fmt[-1])))
            elif fmt in ("rules", "domain-rules"):
                rows += 1
                fields = [f.strip() for f in line.split(",")]
                kind, value, *opts = fields
                if kind == "DOMAIN-KEYWORD" and len(fields) == 2:
                    deferred[line] = "Substring matching also selects unrelated hostnames."
                    continue
                if kind in ("IP-CIDR", "IP-CIDR6") and opts in ([], ["no-resolve"]):
                    network = ipaddress.ip_network(value, strict=False)
                    if (network.version == 4) != (kind == "IP-CIDR"):
                        raise ValueError(f"wrong address family: {line}")
                    if network.prefixlen == 0:
                        deferred[line] = "Default route would send all unknown IP addresses DIRECT."
                    elif not network.is_global:
                        deferred[line] = "Private or non-global address."
                    elif fmt == "domain-rules" and ipaddress.ip_address(value.split("/")[0]) != network.network_address:
                        deferred[line] = "Non-canonical prefix with host bits set."
                    else:
                        results.add(group_rule(kind, value))
                elif kind in ("DOMAIN", "DOMAIN-SUFFIX") and not opts:
                    if "." not in value and re.fullmatch(r"[a-zA-Z0-9-]+", value):
                        deferred[line] = "Whole TLD also selects domains absent from the lists."
                        continue
                    results.add(group_rule(kind, value))
                else:
                    raise ValueError(f"unsupported rule: {line}")
            elif fmt == "geo":
                word, *attrs = line.split()
                if any(not a.startswith("@") for a in attrs):
                    raise ValueError(f"unexpected geo attributes: {line}")
                kind, sep, value = word.partition(":")
                if not sep:
                    value, kind = word, "domain"
                if kind in ("keyword", "regexp"):
                    continue  # never emit these broad matchers
                if kind == "include":
                    if not INCLUDE.fullmatch(value) or value in (".", "..") or attrs:
                        raise ValueError(f"unsupported include: {line}")
                    children.add(value)
                elif kind in ("full", "domain"):
                    if "." not in value and re.fullmatch(r"[a-zA-Z0-9-]+", value):
                        continue  # do not derive a whole TLD from upstream
                    results.add(group_rule("DOMAIN" if kind == "full" else "DOMAIN-SUFFIX", value))
                else:
                    raise ValueError(f"unexpected geo matcher: {line}")
            else:
                raise ValueError(fmt)
    if not results and not children:
        raise ValueError(f"empty usable {fmt} source")
    record = {"rules": sorted(results), "includes": sorted(children)}
    if fmt == "domain-rules":
        record.update(deferred=deferred, source_rows=rows)
    return record

def collect():
    def resolve(item):
        name, (repo, branch) = item
        sha = json.loads(download(f"https://api.github.com/repos/{repo}/commits/{branch}"))["sha"]
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise ValueError(f"invalid revision for {repo}")
        return name, sha

    with ThreadPoolExecutor(6) as pool:
        revisions = dict(pool.map(resolve, REPOS.items()))
        specs = dict(FILES)
        for name in MEDIA + HK_DAILY + CN_GROUPS + ["category-ai-!cn", "openai", "anthropic"]:
            specs["geo-" + name] = ("v2fly", "data/" + name, "geo")
        for name, (url, fmt) in FEEDS.items():
            specs[name] = (None, url, fmt)
        snapshot = {}
        def get(item):
            name, (repo, path, fmt) = item
            commit = revisions.get(repo)
            url = f"https://raw.githubusercontent.com/{REPOS[repo][0]}/{commit}/{quote(path)}" if repo else path
            raw = download(url)
            try:
                record = parse(raw, fmt)
            except Exception as exc:
                raise ValueError(f"{name}: {exc}") from exc
            record.update(url=url, commit=commit, sha256=sha256(raw).hexdigest())
            return name, record

        while specs:
            snapshot.update(pool.map(get, specs.items()))
            specs = {}
            for value in snapshot.values():
                for name in value.get("includes", []):
                    if "geo-" + name not in snapshot:
                        specs["geo-" + name] = ("v2fly", "data/" + name, "geo")
            if len(specs) + len(snapshot) > 180:
                raise ValueError("v2fly dependency tree exceeds expected size")
    return snapshot
