"""Freeze drafts from the running pipeline API into this repo.

Usage: python snapshot.py <idea_id> <version> <slug> [<idea_id> <version> <slug> ...]
       python snapshot.py --reindex   (rebuild index.json from drafts/, no API)

For each draft it saves the inspector JSON (/api/inspect/<idea>/<ver>) to
drafts/<slug>/inspect.json, downloads every asset it points to into
drafts/<slug>/assets/, and rewrites the URLs to those local files, so
viewer.html works offline. Existing assets are not downloaded again.
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests

API = "http://localhost:5000"
ROOT = Path(__file__).resolve().parent
ASSET_RX = re.compile(r"^https?://localhost:9100/\S+$")


def localise(value, assets: Path, rel: str):
    """Copy of value with every asset URL replaced by its downloaded path."""
    if isinstance(value, dict):
        return {k: localise(v, assets, rel) for k, v in value.items()}
    if isinstance(value, list):
        return [localise(v, assets, rel) for v in value]
    if isinstance(value, str) and ASSET_RX.match(value):
        name = Path(urlparse(value).path).name
        target = assets / name
        if not target.exists():
            resp = requests.get(value, timeout=120)
            resp.raise_for_status()
            target.write_bytes(resp.content)
        return f"{rel}/{name}"
    return value


def snapshot(idea_id: str, version: str, slug: str) -> dict:
    resp = requests.get(f"{API}/api/inspect/{idea_id}/{version}", timeout=120)
    resp.raise_for_status()
    out = ROOT / "drafts" / slug
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    data = localise(resp.json(), assets, f"drafts/{slug}/assets")
    (out / "inspect.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    notes = out / "notes.md"
    if not notes.exists():
        notes.write_text(f"# {data.get('title') or slug}\n\nsource: {idea_id} v{version}\n\n## Verdict\n\n## Defects\n")
    return index_entry(slug, data)


def index_entry(slug: str, data: dict) -> dict:
    """One index.json row. Image-gen drafts have grid images; lottie (vector)
    drafts render each shot directly, so their cover is the first shot."""
    grids = [g.get("grid") for g in data.get("grids") or [] if g.get("grid")]
    shots = [s.get("image") for s in data.get("shots") or [] if s.get("image")]
    return {"slug": slug, "title": data.get("title"), "idea_id": data.get("idea_id"),
            "version": data.get("version"), "stage": data.get("stage"),
            "shots": len(data.get("shots") or []),
            "tags": ["img-gen"] if grids else ["lottie-gen"],
            "thumb": (grids or shots or [None])[0]}


def reindex() -> list:
    return [index_entry(p.parent.name, json.loads(p.read_text()))
            for p in sorted((ROOT / "drafts").glob("*/inspect.json"))]


def main(args: list) -> None:
    index_path = ROOT / "index.json"
    if args == ["--reindex"]:
        index_path.write_text(json.dumps(reindex(), indent=1, ensure_ascii=False) + "\n")
        refs = [str(p.relative_to(ROOT)) for d in ("style", "pins")
                for p in sorted((ROOT / "refs" / d).glob("*.jpg"))]
        (ROOT / "refs.json").write_text(json.dumps(refs, indent=1) + "\n")
        return
    if not args or len(args) % 3:
        sys.exit(__doc__)
    index = json.loads(index_path.read_text()) if index_path.exists() else []
    for i in range(0, len(args), 3):
        entry = snapshot(*args[i:i + 3])
        index = [e for e in index if e["slug"] != entry["slug"]] + [entry]
        print(f"saved {entry['slug']}: {entry['shots']} shots")
    index_path.write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
