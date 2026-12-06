"""Offline checks, including regressions the source parser and route fixtures must catch."""
import copy
import json
from io import BytesIO
import unittest
from unittest.mock import patch

import build
from sources import collect, download, parse

class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = build.read_json(build.HERE / "seed/sources.json")
        cls.policy = build.read_json(build.HERE / "policy.json")
        cls.base = (build.HERE / "base.conf").read_text()

    def test_roundtrip_and_fixtures(self):
        files, manifest = build.build(self.snapshot, self.policy, self.base)
        build.verify(files, manifest)
        self.assertEqual((files, manifest), build.build(self.snapshot, self.policy, self.base))
        for key, version in (("zoom-ip4", "4"), ("zoom-ip6", "6"), ("voice", "voice")):
            rule = self.snapshot[key]["rules"][0]
            address = rule.split(",")[1].split("/")[0]
            for profile in ("none", "default", "hk"):
                self.assertEqual(build.route(files, profile, address), "PROXY" if version == "voice" else "DIRECT")

    def test_modules_still_work_if_they_refresh_before_the_base(self):
        files, _ = build.build(self.snapshot, self.policy, self.base)
        # Earlier subscribers have a base with only FINAL until their next refresh.
        files["base.conf"] = self.base
        for row in (build.HERE / "fixtures.tsv").read_text().splitlines():
            if row and not row.startswith("#"):
                host, mainland, hk = row.split()
                self.assertEqual(build.route(files, "default", host), mainland, host)
                self.assertEqual(build.route(files, "hk", host), hk, host)

    def test_protected_services_win_over_conflicting_direct_rules(self):
        policy = copy.deepcopy(self.policy)
        targets = ["api.openai.com", "openai.qualtrics.com", "ant.dev", "api.anthropic.com",
                   "accounts.google.com", "oauth2.googleapis.com", "appleid.apple.com",
                   "inquiry.withpersona.com", "sdk.withpersona.com", "cdn.withpersona.com",
                   "webrtc-stun.withpersona.com", "age.yoti.com", "auth0.com", "workos.com",
                   "challenges.cloudflare.com", "recaptchaenterprise.googleapis.com",
                   "hcaptcha.com", "funcaptcha.com", "js.stripe.com"]
        policy["local"]["apple"]["exact"].extend(targets)
        files, _ = build.build(self.snapshot, policy, self.base)
        for profile in ("none", "default", "hk"):
            for target in targets:
                with self.subTest(profile=profile, target=target):
                    self.assertEqual(build.route(files, profile, target), "PROXY")

    def test_common_direct_rule_cannot_override_ai_proxy_fallback(self):
        for kind, host in (("exact", "gemini.google.com"), ("suffix", "cohere.ai")):
            with self.subTest(host=host):
                policy = copy.deepcopy(self.policy)
                policy["local"]["apple"][kind].append(host)
                with self.assertRaisesRegex(ValueError, "Conflicting mainland routes"):
                    build.build(self.snapshot, policy, self.base)

    def test_remote_html_unknown_matcher_and_empty_abort(self):
        for payload, kind in [(b"<!DOCTYPE html>", "rules"), (b"URL-REGEX,.*", "rules"),
                              (b"@@@", "geo"), (b'{"prefixes":[]}', "voice"),
                              (b"0.0.0.0/33", "ip4"), (b"\n# empty\n", "rules")]:
            with self.subTest(payload=payload), self.assertRaises((ValueError, TypeError)):
                parse(payload, kind)

    def test_meeting_imports_only_documented_hosts_on_the_selected_tenant(self):
        allowed = "test-1258344699.cos.ap-shanghai.myqcloud.com"
        rows = [allowed, "test-0000000000.cos.ap-shanghai.myqcloud.com",
                "unrelated.myqcloud.com", "test-1258344699.shared.example", "9.9.9.9"]
        group = {"full_domain": [{"domain": host} for host in rows],
                 "universal_domain": [{"domain": "*.myqcloud.com"}]}
        feed = {"login_domains": [], "other_domains": [{"port_group": [group]}],
                "ip_business": [{"ip": "9.9.9.9"}]}
        result = parse(json.dumps(feed).encode(), "wemeet")
        self.assertEqual(result["rules"], ["DOMAIN," + allowed])

    def test_refuse_disagreeing_zoom_feeds(self):
        changed = copy.deepcopy(self.snapshot)
        changed["zoom-crosscheck"]["rules"].pop()
        with self.assertRaisesRegex(ValueError, "Zoom official"):
            build.build(changed, self.policy, self.base)

    def test_whole_mainland_sources_follow_new_domains_and_keep_boundaries(self):
        changed = copy.deepcopy(self.snapshot)
        # Neither new name has ever appeared in our local policy.
        for source, rule in (("china-dusk", "DOMAIN-SUFFIX,new-retail.example"),
                             ("china-acl", "DOMAIN,new-travel.example"),
                             ("china-acl", "DOMAIN,new.whatsapp.com"),
                             ("china-dusk", "DOMAIN-SUFFIX,whatsapp.net"),
                             ("china-acl", "DOMAIN-SUFFIX,withpersona.com")):
            changed[source]["rules"].append(rule)
            changed[source]["source_rows"] += 1
        files, manifest = build.build(changed, self.policy, self.base)
        for mode in ("default", "hk"):
            for host, expected in (("img.new-retail.example", "DIRECT"), ("new-travel.example", "DIRECT"),
                                   ("cdn.new-travel.example", "PROXY"), ("unlisted.example", "PROXY"),
                                   ("139.220.243.27", "DIRECT"), ("139.220.243.28", "PROXY"),
                                   ("foo.withpersona.com", "PROXY")):
                self.assertEqual(build.route(files, mode, host), expected)
        for host in ("new.whatsapp.com", "new.whatsapp.net"):
            self.assertEqual(build.route(files, "default", host), "PROXY")
            self.assertEqual(build.route(files, "hk", host), "DIRECT")
        self.assertIn("DOMAIN-SUFFIX,withpersona.com", manifest["mainland_sources"]["china-acl"]["deferred"])
        for report in manifest["mainland_sources"].values():
            self.assertEqual(report["source_rows"], report["duplicate_rows"] + report["included_unique"]
                             + len(report["deferred"]))
        self.assertEqual(build.route(files, "none", "img.new-retail.example"), "DIRECT")

    def test_mainland_parser_accounts_for_every_row(self):
        data = """DOMAIN,one.example
DOMAIN,one.example
DOMAIN-SUFFIX,cn
DOMAIN-KEYWORD,alipay
IP-CIDR,172.16.0.0/12
IP-CIDR,0.0.0.0/0
IP-CIDR6,::/0
IP-CIDR,8.8.8.1/24
IP-CIDR,8.8.8.8/32
"""
        result = parse(data.encode(), "domain-rules")
        self.assertEqual(result["source_rows"], 9)
        self.assertEqual(result["rules"], ["DOMAIN,one.example", "IP-CIDR,8.8.8.8/32,no-resolve"])
        self.assertEqual(len(result["deferred"]), 6)

    def test_shared_suffix_in_china_input_cannot_open_unknowns(self):
        changed = copy.deepcopy(self.snapshot)
        changed["china-dusk"]["rules"] += ["DOMAIN-SUFFIX,cloudfront.net", "DOMAIN-SUFFIX,google.com"]
        changed["china-dusk"]["source_rows"] += 2
        files, manifest = build.build(changed, self.policy, self.base)
        self.assertIn("DOMAIN-SUFFIX,google.com", manifest["mainland_sources"]["china-dusk"]["deferred"])
        for profile in ("hk", "default"):
            for name in ("tenant.cloudfront.net", "random.google.com"):
                self.assertEqual(build.route(files, profile, name), "PROXY")

    def test_unsupported_input_and_cycles(self):
        with self.assertRaisesRegex(ValueError, "unsupported"):
            parse(b"include:../../x", "geo")
        with self.assertRaisesRegex(ValueError, "cyclic"):
            build.geo_inputs({"geo-abc":{"rules":[],"includes":["abc"]}}, ["abc"])

    def test_direct_apple_without_external_protected_list(self):
        files, _ = build.build(self.snapshot, self.policy, self.base)
        for name in list(files):
            if name.endswith(".list"):
                files[name] = ""
        for profile in ("none", "default", "hk"):
            self.assertEqual(build.route(files, profile, "humb.apple.com"), "PROXY")
            self.assertEqual(build.route(files, profile, "accounts.youtube.com"), "PROXY")
            self.assertEqual(build.route(files, profile, "www.openrice.com"), "PROXY")

    def test_approved_names_are_effective_in_the_release(self):
        _, manifest = build.build(self.snapshot, self.policy, self.base)
        self.assertEqual(manifest["missing_approved"], [])

    def test_missing_approved_name_is_reported_without_widening_routes(self):
        _, original = build.build(self.snapshot, self.policy, self.base)
        policy = copy.deepcopy(self.policy)
        policy["approved_sources"]["mainland"].append("missed.example")
        files, manifest = build.build(self.snapshot, policy, self.base)
        self.assertEqual(manifest["missing_approved"], ["mainland\tmissed.example"])
        self.assertNotEqual(manifest["release_id"], original["release_id"])
        self.assertEqual(build.route(files, "default", "missed.example"), "PROXY")

    def test_shadowed_approval_is_reported(self):
        policy = copy.deepcopy(self.policy)
        policy["local"]["protected"]["exact"].append("jd.com")
        _, manifest = build.build(self.snapshot, policy, self.base)
        self.assertIn("mainland\tjd.com", manifest["missing_approved"])

    def test_direct_cannot_open_an_entire_tld(self):
        policy = copy.deepcopy(self.policy)
        policy["local"]["hk-services"]["suffix"].append("hk")
        with self.assertRaisesRegex(ValueError, "invalid domain"):
            build.build(self.snapshot, policy, self.base)

    def test_unreferenced_list_is_rejected(self):
        policy = copy.deepcopy(self.policy)
        policy["local"]["hk-persnoal"] = {"suffix": [], "exact": ["test.example"]}
        with self.assertRaisesRegex(ValueError, "hk-persnoal"):
            build.build(self.snapshot, policy, self.base)

    def test_network_failure_returns_error(self):
        with patch("sources.download", side_effect=OSError("upstream unavailable")):
            with self.assertRaisesRegex(OSError, "upstream unavailable"):
                collect()

    def test_token_only_sent_to_github_api_without_forwarding_on_redirect(self):
        for url, authenticated in [
            ("https://api.github.com/repos/example/rules/commits/main", True),
            ("https://raw.githubusercontent.com/example/rules/main/list", False),
            ("https://example.org/rules", False),
        ]:
            with self.subTest(url=url), patch.dict("os.environ", GITHUB_TOKEN="test-token"):
                with patch("sources.urlopen", return_value=BytesIO(b"list")) as fetch:
                    download(url)
                request = fetch.call_args.args[0]
                self.assertEqual(request.get_header("Authorization"), "Bearer test-token" if authenticated else None)
                self.assertNotIn("Authorization", request.headers)

    def test_transient_download_timeout(self):
        with patch("sources.urlopen", side_effect=[TimeoutError(), BytesIO(b"list")]) as fetch:
            self.assertEqual(download("https://example.org/rules"), b"list")
            self.assertEqual(fetch.call_count, 2)

    def test_persistent_timeout_identifies_source(self):
        url = "https://example.org/rules"
        with patch("sources.urlopen", side_effect=TimeoutError("read timed out")) as fetch:
            with self.assertRaises(OSError) as error:
                download(url)
            self.assertIn(url, str(error.exception))
            self.assertEqual(fetch.call_count, 2)

    def test_corrupt_digest_is_rejected(self):
        files, manifest = build.build(self.snapshot, self.policy, self.base)
        files["base.conf"] += "# changed"
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            build.verify(files, manifest)

    def test_direct_dns_is_shared_and_changes_affect_layout(self):
        files, manifest = build.build(self.snapshot, self.policy, self.base)
        self.assertIn("dns-direct-system = true", files["base.conf"].splitlines())
        self.assertNotIn("direct-dns-server =", files["base.conf"])
        for name in ("hk.module", "default.module"):
            self.assertNotIn("[General]", files[name])
        changed = self.base.replace("dns-direct-system = true", "dns-direct-system = false")
        _, candidate = build.build(self.snapshot, self.policy, changed)
        self.assertNotEqual(candidate["layout_sha256"], manifest["layout_sha256"])
        self.assertNotEqual(candidate["release_id"], manifest["release_id"])

if __name__ == "__main__":
    unittest.main()
