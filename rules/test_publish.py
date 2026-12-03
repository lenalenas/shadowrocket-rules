import json
from pathlib import Path
import tempfile
import unittest

from build import TOKEN, canonical, fingerprint
from publish import ENTRY, LISTS, active_id, promote, stage


class PublishTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "release"
        self.build = Path(temp.name) / "build"
        self.build.mkdir()

    def candidate(self, ai="", gaps=None, comment=""):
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
        return stage(self.root, self.build)

    def test_ai_expansion_requires_review(self):
        old, status, _ = self.candidate()
        self.assertEqual(status, "review")
        promote(self.root, old, None)
        _, status, _ = self.candidate("DOMAIN,example.org\n")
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
