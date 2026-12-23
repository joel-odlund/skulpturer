#!/usr/bin/env python3
"""Geocode unique sculpture locations against Nominatim, biased to Gothenburg.
Writes/updates a cache file so re-runs are cheap and resumable."""
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

IN_JSON = Path("/Volumes/dev/skulpturer/webapp/src/data/sculptures.raw.json")
CACHE_JSON = Path("/Volumes/dev/skulpturer/webapp/scripts/geocode_cache.json")

UA = "skulpturer-goteborg-map/1.0 (personal hobby project; contact: joel.odlund@relexsolutions.com)"
# Rough bounding box around Gothenburg municipality, [left,top,right,bottom] = [lon_min,lat_max,lon_max,lat_min]
VIEWBOX = "11.7,57.83,12.15,57.55"

SPLIT_RE = re.compile(r"[.;]")


def nominatim_search(query: str):
    params = {
        "q": query,
        "format": "json",
        "limit": 1,
        "viewbox": VIEWBOX,
        "bounded": 1,
        "countrycodes": "se",
    }
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
    if data:
        return {
            "lat": float(data[0]["lat"]),
            "lon": float(data[0]["lon"]),
            "display_name": data[0]["display_name"],
            "importance": data[0].get("importance", 0),
        }
    return None


def candidates_for(raw_location: str):
    loc = raw_location.strip(" .")
    cands = []
    full = f"{loc}, Göteborg"
    cands.append(full)
    # split into segments by period/semicolon, try each non-trivial one (longest first)
    segs = [s.strip(" ,") for s in SPLIT_RE.split(loc) if s.strip(" ,")]
    segs_sorted = sorted(set(segs), key=len, reverse=True)
    for s in segs_sorted:
        if s.lower() == loc.lower():
            continue
        # skip segments that look like pure sentences/descriptions (too many words, no address-y token)
        cands.append(f"{s}, Göteborg")
    # last resort: just "Göteborg" + first comma-separated token
    first_token = loc.split(",")[0].strip()
    if first_token and f"{first_token}, Göteborg" not in cands:
        cands.append(f"{first_token}, Göteborg")
    return cands


def main():
    entries = json.loads(IN_JSON.read_text(encoding="utf-8"))
    unique_locs = sorted({(e["location"] or e["raw"]) for e in entries})

    cache = {}
    if CACHE_JSON.exists():
        cache = json.loads(CACHE_JSON.read_text(encoding="utf-8"))

    todo = [l for l in unique_locs if l not in cache]
    print(f"{len(unique_locs)} unique locations, {len(todo)} to geocode")

    for i, loc in enumerate(todo):
        result = None
        tried = []
        for cand in candidates_for(loc):
            if cand in tried:
                continue
            tried.append(cand)
            try:
                result = nominatim_search(cand)
            except Exception as e:
                print(f"  ERROR querying {cand!r}: {e}")
                result = None
            time.sleep(1.05)
            if result:
                result["matched_query"] = cand
                break
        cache[loc] = result
        status = "OK" if result else "MISS"
        print(f"[{i+1}/{len(todo)}] {status}: {loc!r} -> {result['matched_query'] if result else tried}")
        if (i + 1) % 10 == 0:
            CACHE_JSON.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")

    CACHE_JSON.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    hits = sum(1 for v in cache.values() if v)
    print(f"Done. {hits}/{len(cache)} geocoded.")


if __name__ == "__main__":
    main()
