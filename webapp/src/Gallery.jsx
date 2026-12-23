import { useMemo, useState } from 'react'
import DetailOverlay from './DetailOverlay.jsx'
import { thumb } from './thumb.js'

const MIN_TILE = 60
const MAX_TILE = 320
const DEFAULT_TILE = 140

export default function Gallery({ sculptures }) {
  const [tile, setTile] = useState(DEFAULT_TILE)
  const [selectedIndex, setSelectedIndex] = useState(null)
  const [query, setQuery] = useState('')

  const items = useMemo(() => {
    const svSort = (a, b) => (a.title || '').localeCompare(b.title || '', 'sv')
    const q = query.trim().toLowerCase()
    const base = q
      ? sculptures.filter(
          (s) =>
            (s.title || '').toLowerCase().includes(q) ||
            (s.artist || '').toLowerCase().includes(q) ||
            (s.location || '').toLowerCase().includes(q)
        )
      : sculptures
    return [...base].sort(svSort)
  }, [sculptures, query])

  const onWheelZoom = (e) => {
    if (!e.ctrlKey && !e.metaKey) return
    e.preventDefault()
    setTile((t) => Math.min(MAX_TILE, Math.max(MIN_TILE, t - e.deltaY * 0.4)))
  }

  const selected = selectedIndex === null ? null : items[selectedIndex] ?? null
  const goPrev = () =>
    setSelectedIndex((i) => (i === null ? null : (i - 1 + items.length) % items.length))
  const goNext = () =>
    setSelectedIndex((i) => (i === null ? null : (i + 1) % items.length))

  return (
    <div className="gallery">
      <div className="gallery-toolbar">
        <input
          className="search"
          type="search"
          placeholder="Sök titel, konstnär eller plats…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <div className="zoom-control">
          <span aria-hidden="true">🔍−</span>
          <input
            type="range"
            min={MIN_TILE}
            max={MAX_TILE}
            value={tile}
            onChange={(e) => setTile(Number(e.target.value))}
          />
          <span aria-hidden="true">🔍+</span>
        </div>
        <span className="gallery-count">{items.length} bilder</span>
      </div>

      <div
        className="gallery-grid"
        style={{ '--tile-size': `${tile}px` }}
        onWheel={onWheelZoom}
      >
        {items.map((s, i) => (
          <button
            key={s.id}
            className="gallery-tile"
            onClick={() => setSelectedIndex(i)}
            title={s.title || 'Namnlös'}
          >
            <img src={thumb(s, tile <= 160 ? 320 : 640)} alt={s.title || 'Skulptur'} loading="lazy" />
            {tile >= 130 && (
              <span className="gallery-tile-label">{s.title || 'Namnlös'}</span>
            )}
          </button>
        ))}
      </div>

      <DetailOverlay
        item={selected}
        onClose={() => setSelectedIndex(null)}
        onPrev={goPrev}
        onNext={goNext}
      />
    </div>
  )
}
