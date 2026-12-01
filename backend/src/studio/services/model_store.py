"""Model weights live in data/models/, fetched once from their official source.

TLS is verified against certifi's CA bundle: Windows' store on some PCs carries an expired
Let's Encrypt chain and rejects valid servers (seen with cloud.cp.jku.at, Dec 2026).
"""

import hashlib
import json
import ssl
import urllib.request
from pathlib import Path

import certifi

ATTEMPTS = 20  # slow servers drop the connection; each attempt resumes where the last stopped


class ModelDownloadError(Exception):
    pass


def fetch_model(url: str, dest: Path, licence: str) -> Path:
    """Download url to dest unless it is already there; record source, licence and sha256 in manifest.json."""
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_name(dest.name + ".part")
    context = ssl.create_default_context(cafile=certifi.where())
    for _ in range(ATTEMPTS):
        have = partial.stat().st_size if partial.exists() else 0
        request = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})
        try:
            with urllib.request.urlopen(request, context=context, timeout=60) as response:
                resumed = response.status == 206
                total = _total_size(response, have if resumed else 0)
                with partial.open("ab" if resumed else "wb") as out:
                    while chunk := response.read(1 << 20):
                        out.write(chunk)
        except OSError:
            continue  # dropped connection or timeout: resume on the next attempt
        if total is None or partial.stat().st_size >= total:
            break  # complete (or the server gave no size to check against)
    else:
        raise ModelDownloadError(f"Couldn't download {dest.name}; try again later (the partial file is kept).")
    partial.replace(dest)
    _record(dest, url, licence)
    return dest


def _total_size(response, offset: int) -> int | None:
    length = response.headers.get("Content-Length")
    return offset + int(length) if length else None


def _record(dest: Path, url: str, licence: str) -> None:
    digest = hashlib.sha256()
    with dest.open("rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
    manifest = dest.parent / "manifest.json"
    entries = json.loads(manifest.read_text()) if manifest.exists() else {}
    entries[dest.name] = {"source": url, "licence": licence, "sha256": digest.hexdigest()}
    manifest.write_text(json.dumps(entries, indent=2))
