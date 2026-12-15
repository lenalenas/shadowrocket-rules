import json
from pathlib import Path
import tempfile
import unittest

from build import TOKEN, canonical, fingerprint
from publish import ENTRY, LISTS, active_id, promote, review_reasons, stage


class PublishTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "release"
        self.build = Path(temp.name) / "build"
        self.build.mkdir()

    def candidate(self, ai="", gaps=None, comment="", online=True):
        files = dict.fromkeys(ENTRY + LISTS, "")
        files["default.module"] = "#!desc=/r/" + TOKEN + "/\n" + comment
        files["international-ai.list"] = ai
        gaps = gaps or []
        rid = fingerprint(canonical({"files": files, "missing_approved": gaps} if gaps else files))
        files = {name: body.replace(TOKEN, rid) for name, body in files.items()}
        for name, body in files.items():
            (self.build / name).write_text(body)
        manifest = {"release_id": rid, "files": {n: fingerprint(b) for n, b in files.items()},
                    "missing_approved": gaps}
        (self.build / "manifest.json").write_text(json.dumps(manifest))
        return stage(self.root, self.build, online=online)

    def test_small_online_change_publishes_after_initial_review(self):
        old, status, _ = self.candidate()
        self.assertEqual(status, "review")
        promote(self.root, old, None)
        new, status, _ = self.candidate("DOMAIN,example.org\n")
        self.assertEqual(status, "published")
        self.assertEqual(active_id(self.root), new)
        self.assertEqual((self.root / "previous").read_text().strip(), old)

    def test_preview_gaps_and_large_changes_preserve_active_files(self):
        old, _, _ = self.candidate()
        promote(self.root, old, None)
        saved = [(self.root / "v1" / name).read_bytes() for name in ENTRY]
        self.assertEqual(self.candidate("DOMAIN,seed.org", online=False)[1], "preview")
        self.assertEqual(self.candidate(gaps=["media\texample.org"])[1], "review")
        _, status, _ = self.candidate("".join(f"DOMAIN,{i}.example.org\n" for i in range(4)))
        self.assertEqual(saved, [(self.root / "v1" / name).read_bytes() for name in ENTRY])
        self.assertEqual(status, "review")
        self.assertEqual(active_id(self.root), old)

    def test_comment_update_and_rollback(self):
        old, _, _ = self.candidate()
        promote(self.root, old, None)
        new, status, _ = self.candidate(comment="# source changed\n")
        self.assertEqual(status, "published")
        promote(self.root, old, new, rollback=True)
        self.assertEqual(self.candidate(comment="# source changed\n")[1], "review")

    def test_approval_verifies_gaps_and_bytes(self):
        rid, _, _ = self.candidate(gaps=["media\texample.org"])
        promote(self.root, rid, None)
        (self.root / "r" / rid / "apple.list").write_text("# changed\n")
        with self.assertRaisesRegex(ValueError, "release ID"):
            promote(self.root, rid, rid)

    def test_rollback_blocks_equivalent_routes_even_after_source_refresh(self):
        old, _, _ = self.candidate()
        promote(self.root, old, None)
        new, _, _ = self.candidate("DOMAIN,example.org")
        promote(self.root, old, new, rollback=True)
        self.assertEqual((self.root / "previous").read_text(), "")
        self.assertEqual(self.candidate("DOMAIN,example.org", comment="# refreshed")[1], "review")
        self.assertEqual(active_id(self.root), old)

    def test_validation_failure_keeps_subscription(self):
        old, _, _ = self.candidate()
        promote(self.root, old, None)
        self.candidate("DOMAIN,other.example", online=False)
        (self.build / "base.conf").write_text("bad")
        with self.assertRaisesRegex(ValueError, "digest"):
            stage(self.root, self.build, online=True)
        for name in ENTRY:
            self.assertEqual((self.root / "v1" / name).read_bytes(),
                             (self.root / "r" / old / name).read_bytes())

    def test_sensitive_and_cumulative_deltas(self):
        blank = dict.fromkeys(ENTRY + LISTS, [])
        for name, rule in [("base.conf", "DOMAIN,login.example,PROXY"),
                           ("hk.module", "RULE-SET,foo,DIRECT"),
                           ("base.conf", "IP-CIDR,192.0.2.0/24,PROXY,no-resolve"),
                           ("zoom.list", "IP-CIDR,192.0.2.0/24,no-resolve")]:
            self.assertTrue(review_reasons({**blank, name: [rule]}, blank))
        before = {name: [str(i) for i in range(200)] for name in LISTS}
        after = {name: rows[8:] for name, rows in before.items()}
        self.assertEqual(len(review_reasons({**blank, **before}, {**blank, **after})), 1)
        self.assertTrue(review_reasons({**blank, "media.list": ["a", "b"]},
                                       {**blank, "media.list": ["c", "d"]}))

    def test_unchanged_id_still_checks_active_files(self):
        old, _, _ = self.candidate()
        promote(self.root, old, None)
        (self.root / "v1" / "base.conf").write_text("damaged")
        with self.assertRaisesRegex(ValueError, "subscription"):
            self.candidate()
