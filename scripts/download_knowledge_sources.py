#!/usr/bin/env python3
"""Download official Hussmann manuals listed in source_manifest.json."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "knowledge" / "source_manifest.json"
METADATA = ROOT / "data" / "knowledge" / "vendor" / "hussmann" / "download_metadata.json"
MIN_BYTES = 20_000
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept": "application/pdf,*/*",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_pdf(path: Path) -> bool:
    with path.open("rb") as handle:
        return handle.read(5) == b"%PDF-"


def download_one(source: dict, refresh: bool) -> dict:
    dest_dir = ROOT / source["local_directory"]
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / source["target_filename"]
    url = source["official_document_url"]
    if dest.exists() and not refresh:
        if not is_pdf(dest) or dest.stat().st_size < MIN_BYTES:
            dest.unlink()
        else:
            return {
                "product_family": source["product_family"],
                "status": "reused",
                "url": url,
                "local_path": str(dest.relative_to(ROOT)),
                "bytes": dest.stat().st_size,
                "sha256": sha256(dest),
                "downloaded_at": None,
            }

    with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=60.0) as client:
        response = client.get(url)
        if response.status_code >= 400:
            raise RuntimeError(f"{source['product_family']}: HTTP {response.status_code} from {url}")
        body = response.content

    if len(body) < MIN_BYTES:
        raise RuntimeError(
            f"{source['product_family']}: download too small ({len(body)} bytes). Not a valid manual."
        )
    if not body.startswith(b"%PDF-"):
        raise RuntimeError(
            f"{source['product_family']}: response is not a PDF (first bytes={body[:12]!r})."
        )

    dest.write_bytes(body)
    return {
        "product_family": source["product_family"],
        "status": "downloaded",
        "url": url,
        "local_path": str(dest.relative_to(ROOT)),
        "bytes": dest.stat().st_size,
        "sha256": sha256(dest),
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Re-download even if the file exists")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    results = []
    try:
        for source in manifest["sources"]:
            if not source.get("official_document_url"):
                raise RuntimeError(f"Missing official_document_url for {source}")
            result = download_one(source, refresh=args.refresh)
            results.append(result)
            print(f"{result['status']:10} {result['product_family']:10} {result['bytes']} bytes  {result['sha256'][:12]}…")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    METADATA.parent.mkdir(parents=True, exist_ok=True)
    METADATA.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "manifest_version": manifest.get("version"),
                "results": results,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {METADATA.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
