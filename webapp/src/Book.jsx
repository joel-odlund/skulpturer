import { useEffect, useMemo, useState } from 'react'
import DetailOverlay from './DetailOverlay.jsx'
import { thumb } from './thumb.js'

const PAGE_SIZE = 9

function BookCard({ item, onOpen }) {
  return (
    <button className="book-card" onClick={onOpen}>
      <div className="book-card-image">
        <img src={thumb(item, 640)} alt={item.title || 'Skulptur'} loading="lazy" />
      </div>
      <div className="book-card-info">
        <h3>{item.title || 'Namnlös'}</h3>
        <p className="detail-meta">
          {item.artist &&
            (item.artistWikiUrl ? (
              <a
                className="artist artist-link"
                href={item.artistWikiUrl}
                target="_blank"
                rel="noreferrer"
                onClick={(e) => e.stopPropagation()}
              >
                {item.artist}
              </a>
            ) : (
              <span className="artist">{item.artist}</span>
            ))}
          {item.year && <span className="year">{item.year}</span>}
        </p>
        {item.location && <p className="detail-location">📍 {item.location}</p>}
        {item.raw && <p className="book-card-raw">{item.raw}</p>}
      </div>
    </button>
  )
}

export default function Book({ sculptures }) {
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const [selectedIndex, setSelectedIndex] = useState(null)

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

  const pageCount = Math.max(1, Math.ceil(items.length / PAGE_SIZE))
  const clampedPage = Math.min(page, pageCount - 1)

  useEffect(() => {
    setPage(0)
  }, [query])

  useEffect(() => {
    if (selectedIndex !== null) return // DetailOverlay handles its own arrow keys
    const onKey = (e) => {
      if (e.key === 'ArrowLeft') setPage((p) => Math.max(0, p - 1))
      if (e.key === 'ArrowRight') setPage((p) => Math.min(pageCount - 1, p + 1))
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [pageCount, selectedIndex])

  const pageItems = items.slice(clampedPage * PAGE_SIZE, clampedPage * PAGE_SIZE + PAGE_SIZE)

  const selected = selectedIndex === null ? null : items[selectedIndex] ?? null
  const goPrev = () =>
    setSelectedIndex((i) => {
      const next = (i - 1 + items.length) % items.length
      setPage(Math.floor(next / PAGE_SIZE))
      return next
    })
  const goNext = () =>
    setSelectedIndex((i) => {
      const next = (i + 1) % items.length
      setPage(Math.floor(next / PAGE_SIZE))
      return next
    })

  return (
    <div className="book">
      <div className="gallery-toolbar">
        <input
          className="search"
          type="search"
          placeholder="Sök titel, konstnär eller plats…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <span className="gallery-count">{items.length} bilder</span>
      </div>

      <div className="book-page-wrap">
        <button
          className="gallery-nav gallery-nav-prev"
          disabled={clampedPage === 0}
          onClick={() => setPage((p) => Math.max(0, p - 1))}
          aria-label="Föregående sida"
        >
          ‹
        </button>

        <div className="book-grid">
          {pageItems.map((item) => (
            <BookCard
              key={item.id}
              item={item}
              onOpen={() => setSelectedIndex(items.indexOf(item))}
            />
          ))}
        </div>

        <button
          className="gallery-nav gallery-nav-next"
          disabled={clampedPage >= pageCount - 1}
          onClick={() => setPage((p) => Math.min(pageCount - 1, p + 1))}
          aria-label="Nästa sida"
        >
          ›
        </button>
      </div>

      <div className="book-footer">
        Sida {clampedPage + 1} av {pageCount}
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
