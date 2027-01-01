#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Download and verify an original XR1710G Actions ZIP. No extraction or publication."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

REPO = "To1and/Toland-OpenWrt-XR1710g"
DEVICE = "gemtek,xr1710g-ubi"
PREFIX = "openwrt-airoha-an7581-gemtek_xr1710g-ubi"
IMAGE = PREFIX + "-squashfs-sysupgrade.itb"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def api(path, output=None):
    cmd = ["gh", "api", "--hostname", "github.com", f"repos/{REPO}/actions/{path}"]
    if output is None:
        return json.loads(subprocess.check_output(cmd, stderr=subprocess.PIPE, timeout=60))
    # Redirect errors can include temporary signed URLs. Keep them out of logs.
    subprocess.run(cmd, stdout=output, stderr=subprocess.PIPE, check=True, timeout=600)


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def inspect_bundle(path, artifact):
    match = re.fullmatch(r"XR1710G-(tuned|performance|baseline)-([a-f0-9]{12})-([a-f0-9]{12})",
                         artifact["name"])
    require(match, "unexpected artifact name")
    profile, upstream, layer = match.groups()
    require(path.stat().st_size == artifact["size_in_bytes"], "ZIP size mismatch")
    with path.open("rb") as stream:
        checksum = digest(stream)
    require("sha256:" + checksum == artifact["digest"], "ZIP digest mismatch")
    with ZipFile(path) as bundle:
        names = set(bundle.namelist())
        require(len(names) == len(bundle.infolist()), "duplicate ZIP entries")
        manifest = PREFIX + ".manifest"
        if manifest not in names and profile == "tuned":
            manifest = "openwrt-airoha-an7581-tuned.manifest"  # first hosted build
        expected = {"build.json", "metadata.json", "feeds.buildinfo", "version.buildinfo",
                    manifest, IMAGE}
        if profile == "performance":
            expected.add("READ-ME-FIRST.txt")
        require(names == expected | {"SHA256SUMS"}, "unexpected or missing files")
        for entry in bundle.infolist():
            limit = 512 if entry.filename == IMAGE else 2
            require(0 < entry.file_size <= limit * 1024 * 1024, "unexpected entry size")
            file_type = (entry.external_attr >> 16) & 0o170000
            require(file_type in (0, 0o100000), "non-file entry")
        sums = {}
        for line in bundle.read("SHA256SUMS").decode().splitlines():
            value, name = line.split("  ", 1)
            require(name in expected and name not in sums, "invalid checksum list")
            with bundle.open(name) as stream:
                require(digest(stream) == value, "internal checksum mismatch: " + name)
            sums[name] = value
        require(sums.keys() == expected, "incomplete checksum list")
        build = json.loads(bundle.read("build.json"))
        meta = json.loads(bundle.read("metadata.json"))
        require(build["variant"] == profile and re.fullmatch("[0-9a-f]{40}", build["openwrt"])
                and build["openwrt"].startswith(upstream), "unexpected profile or source")
        require(meta["supported_devices"] == build["supported_devices"] == [DEVICE]
                and meta["version"]["target"] == "airoha/an7581"
                and meta["version"]["board"] == "gemtek_xr1710g-ubi", "wrong target")
        require(build["file"] == IMAGE and build["sha256"] == sums[IMAGE]
                and build["bytes"] == bundle.getinfo(IMAGE).file_size, "ITB mismatch")
        packages = dict(line.split(" - ", 1) for line in
                        bundle.read(manifest).decode().splitlines() if line)
        require(len(packages) == build["package_count"] and set(build["required"]) <= packages.keys(),
                "package manifest mismatch")
        feeds = bundle.read("feeds.buildinfo").decode().splitlines()
        require(feeds and all(re.fullmatch(r"src-git [\w-]+ https://[^\s@?#]+\^[0-9a-f]{40}", line)
                              for line in feeds), "review feed locks")
        return {"zip_sha256": checksum, "profile": profile, "openwrt": build["openwrt"],
                "layer": layer, "itb_sha256": sums[IMAGE], "itb_bytes": build["bytes"],
                "kernel": packages["kernel"], "package_count": len(packages),
                "feeds_sha256": sums["feeds.buildinfo"], "manifest_sha256": sums[manifest]}


def archive(artifact_id, dest, source):
    artifact = api(f"artifacts/{artifact_id}")
    job = artifact["workflow_run"]
    run = api(f"runs/{job['id']}")
    require(artifact["id"] == artifact_id and not artifact["expired"], "expired or wrong artifact")
    require(run["id"] == job["id"] and run["head_sha"] == job["head_sha"]
            and run["repository"]["full_name"] == REPO
            and job["head_repository_id"] == run["repository"]["id"]
            and run["path"] == ".github/workflows/firmware.yml"
            and run["status"] == "completed" and run["conclusion"] == "success",
            "expected a successful firmware run in the project repository")
    folder = dest / f"{run['id']}-{artifact_id}"
    require(not folder.exists(), "archive already exists")
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        stage = Path(tmp) / "bundle"
        stage.mkdir()
        raw = stage / "original.zip"
        with raw.open("xb") as output:
            if source:
                with source.open("rb") as stream:
                    shutil.copyfileobj(stream, output)
            else:
                api(f"artifacts/{artifact_id}/zip", output)
        report = inspect_bundle(raw, artifact)
        report.update(repository=REPO, project=run["head_sha"], run_id=run["id"],
                      artifact_id=artifact_id, expires_at=artifact["expires_at"])
        name = f"XR1710G-{report['profile']}-{report['openwrt'][:12]}-{artifact_id}.zip"
        raw.rename(stage / name)
        (stage / "SHA256SUMS").write_text(f"{report['zip_sha256']}  {name}\n")
        (stage / "source.json").write_text(json.dumps(report, indent=2) + "\n")
        stage.rename(folder)
    print(f"Verified archive: {folder}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=int, help="Actions artifact ID (not run ID)")
    parser.add_argument("--out", type=Path, default=Path("dist/archive"))
    parser.add_argument("--zip", type=Path, help="use local ZIP, still check GitHub metadata")
    args = parser.parse_args()
    try:
        archive(args.artifact, args.out, args.zip)
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, subprocess.SubprocessError) as err:
        sys.exit(f"Archive stopped: {err}")
