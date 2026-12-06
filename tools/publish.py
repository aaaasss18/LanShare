"""Publish the three vetted platform builds together using the authenticated gh CLI."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

REPO = "aaaasss18/LanShare"
BASE = "https://github.com/" + REPO
VERSION = r"(\d+\.\d+\.\d+)"
NAMES = {
    "windows": re.compile(fr"LanShareSetup-{VERSION}\.exe"),
    "android": re.compile(fr"LanShare-Android-{VERSION}-arm64-v8a\.apk"),
    "ios": re.compile(fr"LanShare-iOS-{VERSION}-unsigned\.ipa"),
}


def gh(*args, capture=False):
    return subprocess.run(["gh", *map(str, args)], check=True, capture_output=capture).stdout


def draft_for(tag):
    view = subprocess.run(["gh", "release", "view", tag, "--repo", REPO,
                           "--json", "isDraft,databaseId"], capture_output=True, text=True)
    if view.returncode:
        if "release not found" in view.stderr.lower():
            return None
        raise RuntimeError(view.stderr.strip())
    info = json.loads(view.stdout)
    if not info["isDraft"]:
        raise ValueError(f"Release {tag} is already published")
    return info["databaseId"]


def upload_and_verify(tag, release_id, files):
    digests = {}
    for path in files:
        with path.open("rb") as artifact:
            digests[path.name] = "sha256:" + hashlib.file_digest(artifact, "sha256").hexdigest()

    def uploaded_assets():
        response = gh("api", f"repos/{REPO}/releases/{release_id}", capture=True)
        return {asset["name"]: asset for asset in json.loads(response)["assets"]}

    def matches(path, assets):
        asset = assets.get(path.name)
        return (asset and asset["size"] == path.stat().st_size and
                asset.get("digest") == digests[path.name])

    uploaded = uploaded_assets()
    pending = [path for path in files if not matches(path, uploaded)]
    if pending:
        gh("release", "upload", tag, *pending, "--repo", REPO, "--clobber")
        uploaded = uploaded_assets()
    for path in files:
        if not matches(path, uploaded):
            raise ValueError(f"Upload verification failed for {path.name}; the release remains a draft")


def inspect_builds(paths):
    entries = {}
    for platform, path in paths.items():
        match = NAMES[platform].fullmatch(path.name)
        if not match or not path.is_file() or path.stat().st_size < 1024 * 1024:
            raise ValueError(f"Invalid {platform} release asset: {path}")
        with path.open("rb") as artifact:
            expected = b"MZ" if platform == "windows" else b"PK"
            if artifact.read(2) != expected:
                raise ValueError(f"Invalid archive signature: {path.name}")
            artifact.seek(0)
            digest = hashlib.file_digest(artifact, "sha256").hexdigest()
        entries[platform] = (match[1], path, digest)
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for platform in NAMES:
        parser.add_argument(f"--{platform}", type=Path, required=True)
    parser.add_argument("--notes", type=Path, required=True)
    parser.add_argument("--ios-relink", type=Path, required=True)
    parser.add_argument("--tag", help="Override the Windows-based release tag for a mobile-only update")
    parser.add_argument("--draft", action="store_true", help="Upload and verify without publishing")
    parser.add_argument("--check", action="store_true", help="Validate names, formats and hashes locally")
    args = parser.parse_args()
    entries = inspect_builds({platform: getattr(args, platform).resolve() for platform in NAMES})
    relink = args.ios_relink.resolve()
    if relink.name != f"LanShare-iOS-{entries['ios'][0]}-relink.zip" or not relink.is_file():
        raise ValueError("The iPhone IPA must include its matching verified Qt relink package")
    with ZipFile(relink) as kit:
        if not {"relink/link.json", "relink/README.md", "relink/relink-ios.py"} <= set(kit.namelist()):
            raise ValueError("The Qt relink package is incomplete")
    tag = args.tag or "v" + entries["windows"][0]
    if not re.fullmatch(r"[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*", tag):
        raise ValueError("Use a release tag formed from letters, numbers, hyphens and periods")
    artifacts = {}
    with TemporaryDirectory(prefix="lanshare-release-") as tmp:
        directory = Path(tmp)
        manifest = directory / "updates.json"
        checksums = directory / "SHA256SUMS.txt"
        for platform, (version, path, digest) in entries.items():
            artifacts[platform] = {
                "version": version,
                "url": f"{BASE}/releases/download/{tag}/{path.name}",
                "sha256": digest,
            }
        manifest.write_text(json.dumps({"schema": 1, "platforms": artifacts}, indent=2) + "\n", encoding="utf-8")
        with relink.open("rb") as stream:
            relink_digest = hashlib.file_digest(stream, "sha256").hexdigest()
        checksums.write_text("".join(f"{digest}  {path.name}\n" for _, path, digest in entries.values()) +
                             f"{relink_digest}  {relink.name}\n", encoding="utf-8")
        if args.check:
            print(manifest.read_text(encoding="utf-8"), end="")
            return
        metadata = json.loads(gh("api", f"repos/{REPO}", capture=True))
        if metadata["private"] or metadata["full_name"].lower() != REPO.lower():
            raise ValueError("The update channel requires the designated public repository")
        release_id = draft_for(tag)
        title = f"LanShare {args.tag or entries['windows'][0]}"
        if release_id is None:
            gh("release", "create", tag, "--repo", REPO, "--draft", "--title", title,
               "--notes-file", args.notes.resolve(), "--target", metadata["default_branch"])
            release_id = draft_for(tag)
        else:
            gh("release", "edit", tag, "--repo", REPO, "--title", title, "--notes-file", args.notes.resolve())
        repo_dir = Path(__file__).resolve().parents[1]
        notices = [repo_dir / filename for filename in ("THIRD-PARTY.md", "LGPL-3.0.txt", "GPL-3.0.txt")]
        files = [path for _, path, _ in entries.values()] + [relink, manifest, checksums, *notices]
        upload_and_verify(tag, release_id, files)
        if not args.draft:
            gh("release", "edit", tag, "--repo", REPO, "--draft=false", "--latest")
        print(f"{BASE}/releases/tag/{tag}")


if __name__ == "__main__":
    main()
