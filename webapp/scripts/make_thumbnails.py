#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow"]
# ///
"""Create small WebP versions of public/photos for the gallery, book and map.

Run after adding or changing photos: uv run --script scripts/make_thumbnails.py
Only missing or outdated thumbnails are rebuilt. Sizes must match src/thumb.js.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

PUBLIC = Path(__file__).resolve().parent.parent / "public"
SIZES = (320, 640)  # longest side, in pixels


def make(src: Path) -> int:
    todo = []
    for size in SIZES:
        dest = PUBLIC / "thumbs" / str(size) / f"{src.stem}.webp"
        if not dest.exists() or dest.stat().st_mtime < src.stat().st_mtime:
            todo.append((size, dest))
    if not todo:
        return 0
    with Image.open(src) as im:
        icc = im.info.get("icc_profile")
        im = ImageOps.exif_transpose(im).convert("RGB")
        for size, dest in todo:
            small = im.copy()
            small.thumbnail((size, size), Image.Resampling.LANCZOS)
            small.save(dest, "WEBP", quality=78, method=6, icc_profile=icc)
    return len(todo)


def main():
    for size in SIZES:
        (PUBLIC / "thumbs" / str(size)).mkdir(parents=True, exist_ok=True)
    photos = sorted((PUBLIC / "photos").glob("*.jpg"))
    with ProcessPoolExecutor(max_workers=4) as pool:
        made = sum(pool.map(make, photos))
    print(f"{len(photos)} photos, {made} thumbnails written")


if __name__ == "__main__":
    main()
