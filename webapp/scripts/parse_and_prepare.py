#!/usr/bin/env python3
"""Parse sculpture photo filenames into structured metadata and copy/convert
images into public/photos with clean ids. Does NOT geocode (see geocode.py)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

SRC = Path("/Volumes/dev/skulpturer/raw photos")
DEST_DIR = Path("/Volumes/dev/skulpturer/webapp/public/photos")
OUT_JSON = Path("/Volumes/dev/skulpturer/webapp/src/data/sculptures.raw.json")

DEST_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

YEAR_RE = re.compile(r"\b(1[6-9]\d{2}|20[0-4]\d)\b")


def strip_quotes(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] in "\"'" and s[-1] in "\"'":
        s = s[1:-1]
    return s.strip()


def parse_filename(stem: str):
    """Best-effort parse of a sculpture filename stem (no extension).

    Common shapes seen in the corpus:
      "Title", av Artist, YEAR. Location.
      "Title", av Artist. YEAR. Location.
      "Title" Extra, av Artist, YEAR. Location.
      Title, av Artist, YEAR. Location.
      Title. Location.  (no artist)
      Free text without any quoted title.
    """
    raw = stem
    title = None
    artist = None
    year = None
    location = None
    rest = stem

    # Extract a leading quoted title if present.
    m = re.match(r'^\s*["“”]([^"“”]+)["“”]\s*(.*)$', stem)
    if m:
        title = m.group(1).strip()
        rest = m.group(2).strip()
        if rest.startswith(","):
            rest = rest[1:].strip()
    else:
        # No quoted title: split on first ", av " or ". av " to separate title from rest
        m2 = re.split(r",\s*av\s+", stem, maxsplit=1, flags=re.IGNORECASE)
        if len(m2) == 2:
            title = m2[0].strip().rstrip(".")
            rest = "av " + m2[1]
        else:
            # fall back: whole thing is rest, no clean title split
            rest = stem

    # Find "av <artist>" segment within rest
    m3 = re.search(r"\bav\s+([^,\.][^,\.]*)", rest, flags=re.IGNORECASE)
    if m3:
        artist = m3.group(1).strip()
        # trim trailing junk
        artist = artist.strip(" .,")
        after_artist = rest[m3.end():]
    else:
        after_artist = rest

    # Year: first 4-digit year anywhere in the remainder (or whole stem if no artist match)
    year_search_space = after_artist if artist else stem
    ym = YEAR_RE.search(year_search_space)
    if not ym:
        ym = YEAR_RE.search(stem)
    if ym:
        year = ym.group(1)

    # Location: text after the year, else after the artist segment, else after title.
    loc_source = None
    if ym and ym.end() <= len(year_search_space):
        loc_source = year_search_space[ym.end():]
    elif artist:
        loc_source = after_artist
    else:
        loc_source = rest

    loc = loc_source.strip(" .,")
    # remove leading punctuation remnants like leading "." or ","
    loc = re.sub(r"^[\.,;:\s]+", "", loc)
    if loc:
        location = loc.strip(" .")

    if not title:
        # last resort: use text before first comma/period as title
        t = re.split(r"[,.]", stem, maxsplit=1)[0].strip()
        title = t if t else stem

    if title:
        # clean up stray/unmatched quote or asterisk characters left over from
        # inconsistent quoting in the source filenames
        title = title.strip(" \"'*").strip()

    if artist:
        artist = artist.strip(" .")
        if artist.lower() in ("", "?", "okänd"):
            artist = None

    if location:
        location = re.sub(r"\s+", " ", location).strip()
        if location in ("", ".", "?"):
            location = None

    return {
        "title": title.strip() if title else None,
        "artist": artist,
        "year": year,
        "location": location,
        "raw": raw,
    }


def main():
    # This was the one-time import. Ids are now permanent and human readable
    # (photos/arc.jpg); running it again would bring back the old s0001 numbers.
    if any(DEST_DIR.glob("*.jpg")):
        raise SystemExit("Photos are already imported; refusing to overwrite the ids.")

    entries = []
    files = sorted(SRC.iterdir())
    idx = 0
    for f in files:
        if f.name.startswith("."):
            continue
        if f.suffix.lower() not in (".jpeg", ".jpg", ".heic", ".png"):
            continue
        idx += 1
        stem = f.stem
        parsed = parse_filename(stem)
        sid = f"s{idx:04d}"
        dest_name = f"{sid}.jpg"
        dest_path = DEST_DIR / dest_name

        if f.suffix.lower() == ".heic":
            subprocess.run(
                ["sips", "-s", "format", "jpeg", str(f), "--out", str(dest_path)],
                check=True,
                capture_output=True,
            )
        elif f.suffix.lower() == ".jpg":
            shutil.copyfile(f, dest_path)
        else:
            shutil.copyfile(f, dest_path)

        entries.append({
            "id": sid,
            "image": f"photos/{dest_name}",
            **parsed,
        })

    OUT_JSON.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(entries)} entries to {OUT_JSON}")


if __name__ == "__main__":
    main()
