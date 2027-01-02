"""Fetch only the pinned native archives of an unpublished release."""
import hashlib
import json
import os
import subprocess

from prepare import archives, checks, tag


def fetch(endpoint):
    return subprocess.check_output([
        "gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/releases/{endpoint}",
        "-H", "Accept: application/octet-stream" if endpoint.startswith("assets/")
        else "Accept: application/vnd.github+json",
    ])


if __name__ == "__main__":
    release = json.loads(fetch(str(int(os.environ["DRAFT_ID"]))))
    if not release["draft"] or release["tag_name"] != tag:
        raise ValueError(f"Expected a draft of {tag}")
    ids = {asset["name"]: asset["id"] for asset in release["assets"]}
    archives.mkdir(parents=True, exist_ok=True)
    for name, sha in checks.items():
        data = fetch(f"assets/{ids[name]}")
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(f"Checksum mismatch for {name}")
        (archives / name).write_bytes(data)
        print(f"Verified {name}")
