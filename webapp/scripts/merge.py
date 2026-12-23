#!/usr/bin/env python3
"""Merge parsed sculpture metadata with geocode cache into the final dataset
consumed by the React app."""
import json
from pathlib import Path

RAW = Path("/Volumes/dev/skulpturer/webapp/src/data/sculptures.raw.json")
CACHE = Path("/Volumes/dev/skulpturer/webapp/scripts/geocode_cache.json")
WIKI_CACHE = Path("/Volumes/dev/skulpturer/webapp/scripts/wiki_cache.json")
OUT = Path("/Volumes/dev/skulpturer/webapp/src/data/sculptures.json")


def main():
    entries = json.loads(RAW.read_text(encoding="utf-8"))
    cache = json.loads(CACHE.read_text(encoding="utf-8"))
    wiki_cache = {}
    if WIKI_CACHE.exists():
        wiki_cache = json.loads(WIKI_CACHE.read_text(encoding="utf-8"))

    placed = 0
    unplaced = 0
    wiki_hits = 0
    out = []
    for e in entries:
        key = e["location"] or e["raw"]
        geo = cache.get(key)
        item = dict(e)
        if geo:
            item["lat"] = geo["lat"]
            item["lon"] = geo["lon"]
            item["geocodedAs"] = geo.get("matched_query")
            placed += 1
        else:
            item["lat"] = None
            item["lon"] = None
            unplaced += 1

        wiki = wiki_cache.get(e["artist"]) if e["artist"] else None
        item["artistWikiUrl"] = wiki["url"] if wiki else None
        if wiki:
            wiki_hits += 1

        out.append(item)

    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Merged {len(out)} entries -> {OUT} "
        f"({placed} placed, {unplaced} unplaced, {wiki_hits} with a Wikipedia link)"
    )


if __name__ == "__main__":
    main()
