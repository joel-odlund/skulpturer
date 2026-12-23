#!/usr/bin/env python3
"""Find a Wikipedia article for each sculpture artist, preferring Swedish
Wikipedia and falling back to English. Writes a resumable cache keyed by
artist name: {"title": ..., "url": ..., "lang": "sv"|"en"} or None."""
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

IN_JSON = Path("/Volumes/dev/skulpturer/webapp/src/data/sculptures.raw.json")
CACHE_JSON = Path("/Volumes/dev/skulpturer/webapp/scripts/wiki_cache.json")

UA = "skulpturer-goteborg-map/1.0 (personal hobby project; contact: joel.odlund@relexsolutions.com)"

ART_KEYWORDS = re.compile(
    r"konstn|skulpt|bildhugg|formgiv|målare|tecknare|designer|arkitekt|"
    r"artist|sculpt|painter|illustrat",
    re.IGNORECASE,
)

# Names that are clearly not real people (filename-parsing noise) — skip these.
SKIP = {
    "2000 svenska sjömän som föll offer för krigshandlingar mellan 1939-1945",
}


def http_get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def summary(lang, title):
    url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title)
    try:
        return http_get_json(url)
    except Exception:
        return None


def opensearch(lang, query):
    params = {
        "action": "opensearch",
        "search": query,
        "limit": 3,
        "namespace": 0,
        "format": "json",
    }
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
    try:
        data = http_get_json(url)
        return data[1] if data and len(data) > 1 else []
    except Exception:
        return []


def looks_like_artist(summary_obj):
    if not summary_obj:
        return False
    if summary_obj.get("type") == "disambiguation":
        return False
    extract = summary_obj.get("extract", "") or ""
    return bool(ART_KEYWORDS.search(extract))


def find_for_lang(lang, name):
    s = summary(lang, name)
    if s and s.get("type") != "disambiguation":
        if looks_like_artist(s) or s.get("description", "") and ART_KEYWORDS.search(s.get("description", "")):
            return s
        # exact title match on a person page without clear keywords: still accept
        # if it's not obviously a disambiguation/other-topic page and title matches closely
        if s.get("title", "").lower() == name.lower():
            return s
    for cand in opensearch(lang, name):
        if cand.lower() == name.lower() or name.lower() in cand.lower():
            s2 = summary(lang, cand)
            if looks_like_artist(s2):
                return s2
    return None


def main():
    entries = json.loads(IN_JSON.read_text(encoding="utf-8"))
    artists = sorted({e["artist"] for e in entries if e["artist"]} - SKIP)

    cache = {}
    if CACHE_JSON.exists():
        cache = json.loads(CACHE_JSON.read_text(encoding="utf-8"))

    todo = [a for a in artists if a not in cache]
    print(f"{len(artists)} unique artists, {len(todo)} to look up")

    for i, name in enumerate(todo):
        result = None
        for lang in ("sv", "en"):
            s = find_for_lang(lang, name)
            time.sleep(0.4)
            if s:
                result = {
                    "title": s.get("title"),
                    "url": s.get("content_urls", {}).get("desktop", {}).get("page"),
                    "lang": lang,
                }
                break
        cache[name] = result
        status = "OK" if result else "MISS"
        print(f"[{i+1}/{len(todo)}] {status}: {name!r} -> {result['url'] if result else None}")
        if (i + 1) % 10 == 0:
            CACHE_JSON.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")

    CACHE_JSON.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    hits = sum(1 for v in cache.values() if v)
    print(f"Done. {hits}/{len(cache)} matched.")


if __name__ == "__main__":
    main()
