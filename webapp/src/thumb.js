// Sizes (longest side in pixels, 320 or 640) must match SIZES in scripts/make_thumbnails.py.
// The path stays relative so it works from a subpath as well as a custom domain.
export function thumb(item, size) {
  return item.image.replace(/^photos\/(.+)\.\w+$/, `thumbs/${size}/$1.webp`)
}
