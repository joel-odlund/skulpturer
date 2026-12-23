#!/usr/bin/env python3
"""Fill src/data/sculptures.json from the Google Sheet. Standard library only.

    python3 scripts/sync_sheet.py                      download, check, write the JSON
    python3 scripts/sync_sheet.py --prune-dist dist    after the build: delete the photos
                                                       of sculptures not in that JSON

The sheet is edited by hand, so every cell is checked and treated as untrusted text.
All problems are reported together, in Swedish, and nothing is written if there are any.
"""
import argparse
import csv
import http.client
import io
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

WEBAPP = Path(__file__).resolve().parent.parent
# The sheet's CSV address is kept out of this public repo: a secret in GitHub Actions,
# a git-ignored file on the owner's computer.
SHEET_URL_ENV = "SKULPTURER_SHEET_URL"
SHEET_URL_FILE = WEBAPP / "sheet-url.local"
COLUMNS = (
    "id", "visa", "titel", "konstnär", "år", "plats", "koordinater", "wikipedia", "originaltext",
)
VISA = {"true": True, "sant": True, "false": False, "falskt": False}
# Folder -> file extension, the same in public/ and in the built site
IMAGE_DIRS = {"photos": ".jpg", "thumbs/320": ".webp", "thumbs/640": ".webp"}
ID_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

# Generous box around Gothenburg. The two ranges don't overlap, so swapped values are caught.
LAT_RANGE = (57.3, 58.1)
LON_RANGE = (11.3, 12.7)
POINT_PAIR = re.compile(r"(-?[0-9]+(?:\.[0-9]+)?)(?:\s*[,;]\s*|\s+)(-?[0-9]+(?:\.[0-9]+)?)")
COMMA_PAIR = re.compile(r"(-?[0-9]+,[0-9]+)(?:\s*[,;]\s*|\s+)(-?[0-9]+,[0-9]+)")

MIN_ROWS_PER_PHOTO = 0.8
TIMEOUT = 30  # seconds
ATTEMPTS = 3


class SyncError(Exception):
    """One or more problems that must stop the publish."""

    def __init__(self, *problems):
        super().__init__(*problems)
        self.problems = problems


def clean(text, limit=100):
    """Make untrusted text safe to print on one log line, also in GitHub Actions."""
    text = "".join(c if c.isprintable() else " " for c in str(text))
    text = text.replace("##[", "# #[")  # older workflow command syntax, valid mid-line
    return text if len(text) <= limit else text[:limit] + "..."


def report(level, message):
    message = clean(message, 1000)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::{level}::{message.replace('%', '%25')}", flush=True)
    else:
        print(f"{'FEL' if level == 'error' else 'VARNING'}: {message}", file=sys.stderr)


# --- Reading the sheet ---


def sheet_url():
    url = os.environ.get(SHEET_URL_ENV, "").strip()
    if not url and SHEET_URL_FILE.is_file():
        url = SHEET_URL_FILE.read_text(encoding="utf-8").strip()
    if not url:
        raise SyncError(
            f"Kalkylarkets adress saknas. Sätt {SHEET_URL_ENV} eller skriv den i "
            f"{SHEET_URL_FILE.name}."
        )
    return url


def download(url):
    if urlsplit(url).scheme not in ("https", "http"):
        raise SyncError(f"Kalkylarkets adress ({SHEET_URL_ENV}) måste börja med https://.")
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
                return response.read()
        except (OSError, http.client.HTTPException) as e:
            problem = e
        if attempt < ATTEMPTS:
            time.sleep(3 * attempt)
    hint = "Försök igen om en stund."
    if isinstance(problem, urllib.error.HTTPError) and problem.code in (400, 401, 403, 404, 410):
        hint = (
            "Kontrollera att arket och fliken finns kvar och är delade så att "
            "alla med länken kan läsa."
        )
    raise SyncError(f"Kunde inte hämta kalkylarket: {clean(problem)}. {hint}")


def read_table(data):
    """Return (header, [(sheet row number, cells)])."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise SyncError("Kalkylarket kunde inte läsas som text (UTF-8).") from None
    if text.lstrip().startswith("<"):
        raise SyncError(
            "Fick en webbsida i stället för kalkylarkets innehåll, troligen en inloggningssida. "
            "Dela arket så att alla med länken kan läsa."
        )
    try:
        rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    except csv.Error as e:
        raise SyncError(f"Kalkylarket är inte giltig CSV: {clean(e)}.") from None
    if not rows:
        raise SyncError("Kalkylarket är tomt.")
    return rows[0], list(enumerate(rows[1:], start=2))


def column_indexes(header):
    names = [unicodedata.normalize("NFC", h).strip().lower() for h in header]
    missing = [c for c in COLUMNS if c not in names]
    repeated = [c for c in COLUMNS if names.count(c) > 1]
    problems = []
    if missing:
        unknown = [clean(h, 30) for h, n in zip(header, names) if n and n not in COLUMNS]
        problems.append(
            f"Rad 1: kolumnen {', '.join(missing)} saknas."
            + (f" Okända rubriker: {', '.join(unknown[:10])}." if unknown else "")
            + f" Rubrikerna på rad 1 ska vara: {', '.join(COLUMNS)}."
        )
    if repeated:
        problems.append(f"Rad 1: kolumnen {', '.join(repeated)} finns flera gånger. Behåll en.")
    if problems:
        raise SyncError(*problems)
    return {c: names.index(c) for c in COLUMNS}


# --- Checking the cells ---


def parse_coordinates(text):
    """Return (lat, lon), or raise ValueError with an explanation in Swedish."""
    example = 'Skriv latitud och longitud som "57.6908617, 11.9102734", eller lämna cellen tom.'
    if (m := POINT_PAIR.fullmatch(text)) and "." in text:
        lat, lon = (float(g) for g in m.groups())
    elif m := COMMA_PAIR.fullmatch(text):
        lat, lon = (float(g.replace(",", ".")) for g in m.groups())
    else:
        raise ValueError(f'koordinaterna "{clean(text)}" går inte att läsa. {example}')

    def near(a, b):
        return LAT_RANGE[0] <= a <= LAT_RANGE[1] and LON_RANGE[0] <= b <= LON_RANGE[1]

    if near(lat, lon):
        return lat, lon
    if near(lon, lat):
        raise ValueError(
            f'koordinaterna "{clean(text)}" är omkastade. Skriv latituden (57...) först.'
        )
    raise ValueError(f'koordinaterna "{clean(text)}" ligger långt från Göteborg. {example}')


def is_https_url(text):
    try:
        parts = urlsplit(text)
        host = parts.hostname or ""
    except ValueError:
        return False
    return parts.scheme == "https" and "." in host and not re.search(r"[\s<>\"\\]", text)


def list_images(public):
    """Exact file names per folder: macOS ignores case but the build server doesn't."""
    images = {}
    for folder in IMAGE_DIRS:
        try:
            images[folder] = set(os.listdir(public / folder))
        except OSError as e:
            raise SyncError(f"Kan inte läsa bildmappen {folder}: {clean(e)}") from None
    return images


def build_items(header, rows, images, allow_few_rows=False):
    """Return (items to show, number of hidden rows, warnings), or raise SyncError."""
    index = column_indexes(header)
    problems, items, first_row = [], [], {}
    count = hidden = 0

    for number, cells in rows:
        raw = {c: cells[i] if i < len(cells) else "" for c, i in index.items()}
        cell = {c: v.strip() for c, v in raw.items()}
        visa = VISA.get(cell["visa"].lower())
        # An unused row with a checkbox is exported as FALSE and nothing else
        if not any(v.strip() for i, v in enumerate(cells) if i != index["visa"]) and (
            not cell["visa"] or visa is False
        ):
            continue
        count += 1
        item_id = cell["id"]

        def problem(message):
            problems.append(f'Rad {number}, id "{clean(item_id)}": {message}')

        if not item_id:
            problem("id saknas. Fyll i fotots filnamn utan .jpg, eller töm hela raden.")
        elif not ID_RE.fullmatch(item_id):
            problem(
                "ogiltigt id. Använd bara a-z, 0-9 och enkla bindestreck, "
                'till exempel "min-skulptur".'
            )
        elif item_id in first_row:
            problem(f"samma id finns redan på rad {first_row[item_id]}. Varje id får finnas en gång.")
        else:
            first_row[item_id] = number
            missing = [
                f"webapp/public/{folder}/{item_id}{ext}"
                for folder, ext in IMAGE_DIRS.items()
                if item_id + ext not in images[folder]
            ]
            if missing:
                problem(
                    f"bildfil saknas: {', '.join(missing)}. Rätta id så att det stämmer med "
                    "fotots filnamn, eller lägg till fotot och kör scripts/make_thumbnails.py."
                )

        if visa is None:
            problem(f'visa är "{clean(cell["visa"])}". Kryssa i eller ur rutan (TRUE eller FALSE).')

        lat = lon = None
        if cell["koordinater"]:
            try:
                lat, lon = parse_coordinates(cell["koordinater"])
            except ValueError as e:
                problem(str(e))

        if cell["wikipedia"] and not is_https_url(cell["wikipedia"]):
            problem(
                f'wikipedia är "{clean(cell["wikipedia"])}". Klistra in hela adressen, med '
                "https:// först, eller lämna cellen tom."
            )

        if not visa:
            hidden += 1
            continue
        items.append({
            "id": item_id,
            "image": f"photos/{item_id}.jpg",
            "title": cell["titel"] or None,
            "artist": cell["konstnär"] or None,
            "year": cell["år"] or None,
            "location": cell["plats"] or None,
            # Kept exactly as written, including outer spaces
            "raw": raw["originaltext"] if cell["originaltext"] else None,
            "lat": lat,
            "lon": lon,
            "artistWikiUrl": cell["wikipedia"] or None,
        })

    photos = {name for name in images["photos"] if name.endswith(".jpg")}
    if count < len(photos) * MIN_ROWS_PER_PHOTO and not allow_few_rows:
        problems.append(
            f"Kalkylarket har bara {count} rader men det finns {len(photos)} foton. Har rader "
            "raderats av misstag? Återställ dem via Arkiv > Versionshistorik i arket. Är det "
            "meningen: ta bort fotona ur webapp/public, eller kör med --allow-few-rows."
        )
    elif not items and not problems:
        problems.append("Ingen skulptur är ikryssad i kolumnen visa. Sajten skulle bli tom.")
    if problems:
        raise SyncError(*problems)

    warnings = []
    orphans = sorted(photos - {f"{i}.jpg" for i in first_row})
    if orphans:
        more = f" och {len(orphans) - 10} till" if len(orphans) > 10 else ""
        warnings.append(
            f"{len(orphans)} foton saknar rad i kalkylarket och visas inte: "
            f"{', '.join(orphans[:10])}{more}"
        )
    return items, hidden, warnings


def write_json(items, output):
    """Write through a temporary file, so a failure can't leave a half-written one."""
    temporary = output.with_name(output.name + ".tmp")
    try:
        temporary.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)


# --- Pruning the built site ---


def prune(dist, data_file, public):
    """Delete every image in the built site that doesn't belong to a shown sculpture."""
    try:
        ids = [item["id"] for item in json.loads(data_file.read_text(encoding="utf-8"))]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise SyncError(f"Kan inte läsa {data_file}: {clean(e)}") from None
    if not ids or not all(isinstance(i, str) and ID_RE.fullmatch(i) for i in ids):
        raise SyncError(f"{data_file} är tom eller har ogiltiga id. Inga bilder raderades.")

    # Never the originals, and never through a link that leads out of the built site
    dist = dist.resolve()
    folders = {dist / folder: ext for folder, ext in IMAGE_DIRS.items()}
    if dist == public.resolve() or not (dist / "index.html").is_file():
        raise SyncError(f"{dist} är inte en byggd sajt. Inga bilder raderades.")
    for folder in folders:
        if not folder.is_dir() or folder.resolve() != folder:
            raise SyncError(f"{folder} saknas eller är en länk. Inga bilder raderades.")

    # Check everything before deleting anything
    doomed, missing = [], []
    for folder, ext in folders.items():
        keep = {i + ext for i in ids}
        names = set(os.listdir(folder))
        missing += [str(folder / name) for name in sorted(keep - names)]
        doomed += [folder / name for name in sorted(names - keep) if not (folder / name).is_dir()]
    if missing:
        raise SyncError(
            f"{len(missing)} bilder saknas i den byggda sajten, till exempel {missing[0]}. "
            "Inga bilder raderades."
        )
    for path in doomed:
        path.unlink()
    print(f"{len(doomed)} bildfiler som inte ska visas togs bort från den byggda sajten.")


def sync(args):
    if args.csv:
        try:
            data = args.csv.read_bytes()
        except OSError as e:
            raise SyncError(f"Kan inte läsa CSV-filen: {clean(e)}") from None
    else:
        data = download(sheet_url())
    header, rows = read_table(data)
    items, hidden, warnings = build_items(
        header, rows, list_images(args.public), args.allow_few_rows
    )
    for warning in warnings:
        report("warning", warning)
    write_json(items, args.output)
    print(f"{len(items)} skulpturer visas, {hidden} är dolda. Skrev {args.output}")


def main():
    parser = argparse.ArgumentParser(description="Hämta skulpturerna från kalkylarket.")
    parser.add_argument("--csv", type=Path, help="read this CSV file instead of downloading")
    parser.add_argument("--output", type=Path, default=WEBAPP / "src/data/sculptures.json",
                        help="the JSON file to write (read when pruning)")
    parser.add_argument("--public", type=Path, default=WEBAPP / "public",
                        help="folder with photos/ and thumbs/")
    parser.add_argument("--allow-few-rows", action="store_true",
                        help="accept far fewer rows than photos")
    parser.add_argument("--prune-dist", type=Path, metavar="DIST",
                        help="don't sync: delete images of sculptures not in --output from DIST")
    args = parser.parse_args()
    try:
        if args.prune_dist:
            prune(args.prune_dist, args.output, args.public)
        else:
            sync(args)
    except SyncError as e:
        for problem in e.problems:
            report("error", problem)
        print(f"{len(e.problems)} fel. Ingenting ändrades.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
