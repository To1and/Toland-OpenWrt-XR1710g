# SPDX-License-Identifier: GPL-2.0-only
"""Offline fixtures for release archival and maintainer attribution checks."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile


def tool(name):
    path = Path(__file__).resolve().parents[1] / f"xr-{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


archive = tool("archive")
identity = tool("git-check")


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source.zip"
        self.out = self.root / "archive"
        self.job = dict(id=1, head_sha="b" * 40, head_repository_id=42)
        self.artifact = dict(id=2, workflow_run=self.job, expired=False, expires_at="later",
                             name="XR1710G-performance-aaaaaaaaaaaa-bbbbbbbbbbbb")
        self.run = dict(id=1, head_sha=self.job["head_sha"], status="completed",
                        conclusion="success", path=".github/workflows/firmware.yml",
                        repository=dict(full_name=archive.REPO, id=42))
        self.build = dict(variant="performance", openwrt="a" * 40,
                          file=archive.IMAGE, bytes=3, sha256=hashlib.sha256(b"itb").hexdigest(),
                          supported_devices=[archive.DEVICE], package_count=1, required=["kernel"])
        self.meta = dict(supported_devices=[archive.DEVICE],
                         version=dict(board="gemtek_xr1710g-ubi", target="airoha/an7581"))
        self.files = {archive.IMAGE: b"itb", "READ-ME-FIRST.txt": b"warning",
                      "version.buildinfo": b"version",
                      "feeds.buildinfo": b"src-git packages https://example.org/p.git^" + b"a" * 40,
                      archive.PREFIX + ".manifest": b"kernel - 6.18.71\n"}

    def pack(self, corrupt=False):
        self.files.update({"build.json": json.dumps(self.build).encode(),
                           "metadata.json": json.dumps(self.meta).encode()})
        with ZipFile(self.source, "w") as z:
            sums = []
            for name, data in self.files.items():
                sums.append(hashlib.sha256(data).hexdigest() + "  " + name)
                z.writestr(name, b"bad" if corrupt and name == archive.IMAGE else data)
            z.writestr("SHA256SUMS", "\n".join(sums) + "\n")
        self.artifact.update(size_in_bytes=self.source.stat().st_size,
                             digest="sha256:" + hashlib.sha256(self.source.read_bytes()).hexdigest())

    def collect(self):
        with patch.object(archive, "api", side_effect=[self.artifact, self.run]), patch("builtins.print"):
            archive.archive(2, self.out, self.source)

    def reject(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            self.collect()
        self.assertFalse((self.out / "1-2").exists())

    def test_original_bytes_and_no_overwrite(self):
        self.pack()
        self.collect()
        folder = self.out / "1-2"
        original, = folder.glob("*.zip")
        self.assertEqual(original.read_bytes(), self.source.read_bytes())
        self.assertEqual(json.loads((folder / "source.json").read_text())["project"], self.run["head_sha"])
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.collect()

    def test_bad_provenance(self):
        self.pack()
        self.artifact["expired"] = True
        self.reject("expired")
        self.artifact["expired"] = False
        self.run["conclusion"] = "failure"
        self.reject("successful firmware")
        self.run["conclusion"] = "success"
        self.job["head_repository_id"] = 123
        self.reject("successful firmware")

    def test_mismatched_digests(self):
        self.pack()
        self.artifact["digest"] = "sha256:" + "0" * 64
        self.reject("ZIP digest")
        self.pack(corrupt=True)
        self.reject("internal checksum")
        self.build["sha256"] = "0" * 64
        self.pack()
        self.reject("ITB mismatch")

    def test_wrong_board_and_source(self):
        self.meta["supported_devices"] = ["gemtek,w1700k-ubi"]
        self.pack()
        self.reject("wrong target")
        self.build["openwrt"] = "c" * 40
        self.pack()
        self.reject("profile or source")

    def test_extra_path(self):
        self.files["../unexpected"] = b"extra"
        self.pack()
        self.reject("unexpected or missing")
        self.assertFalse((self.root / "unexpected").exists())

    def test_missing_warning(self):
        del self.files["READ-ME-FIRST.txt"]
        self.pack()
        self.reject("unexpected or missing")


class IdentityTests(unittest.TestCase):
    def check(self, role=None, committer=None, body="Normal", email="a@example.invalid", divergent=False):
        ident = "Example <a@example.invalid>"

        def read(*args):
            return {"config": "Example" if args[-1] == "user.name" else "a@example.invalid",
                    "var": (role or ident) + " 1 +0000",
                    "api": json.dumps(dict(login="To1and", id=42, email=email)),
                    "rev-list": "123abc",
                    "show": "\0".join([ident, committer or ident, body])}[args[1]]

        result = subprocess.CompletedProcess([], int(divergent))
        with patch.object(identity, "read", read), patch.object(subprocess, "run", return_value=result), \
                patch("builtins.print"):
            identity.main()

    def test_maintainer(self):
        self.check()

    def test_review(self):
        for kwargs in [dict(role="Other <b@example.invalid>"), dict(committer="Other <b@example.invalid>"),
                       dict(email=None), dict(body="Subject\n\nCo-authored-by: Codex <bot@example.invalid>"),
                       dict(body="Generated with ChatGPT"), dict(divergent=True)]:
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(SystemExit, "REVIEW"):
                self.check(**kwargs)


if __name__ == "__main__":
    unittest.main()
