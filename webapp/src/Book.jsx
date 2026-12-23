import { useEffect, useMemo, useRef, useState } from 'react'
import DetailOverlay from './DetailOverlay.jsx'
import { thumb } from './thumb.js'
import { isTouch, useSwipe } from './touch.js'

const PAGE_SIZE = 9

function BookCard({ item, onOpen }) {
  return (
    <div className="book-card">
      <button className="book-card-open" onClick={onOpen} aria-label={item.title || 'Namnlös'} />
      <div className="book-card-image">
        <img src={thumb(item, 640)} alt={item.title || 'Skulptur'} loading="lazy" />
      </div>
      <div className="book-card-info">
        <h3>{item.title || 'Namnlös'}</h3>
        <p className="detail-meta">
          {item.artist &&
            (item.artistWikiUrl && !isTouch ? (
              <a
                className="artist artist-link"
                href={item.artistWikiUrl}
                target="_blank"
                rel="noreferrer"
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
    </div>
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

  const pageRef = useRef(null)
  useEffect(() => {
    pageRef.current.scrollTop = 0
  }, [clampedPage])

  const prevPage = () => setPage(Math.max(0, clampedPage - 1))
  const nextPage = () => setPage(Math.min(pageCount - 1, clampedPage + 1))
  const swipe = useSwipe(prevPage, nextPage)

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

  // Shown beside the grid, or in the footer where the page scrolls (see App.css)
  const prevButton = (
    <button
      className="gallery-nav gallery-nav-prev"
      disabled={clampedPage === 0}
      onClick={prevPage}
      aria-label="Föregående sida"
    >
      ‹
    </button>
  )
  const nextButton = (
    <button
      className="gallery-nav gallery-nav-next"
      disabled={clampedPage >= pageCount - 1}
      onClick={nextPage}
      aria-label="Nästa sida"
    >
      ›
    </button>
  )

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

      <div className="book-page-wrap" ref={pageRef} {...swipe}>
        {prevButton}
        <div className="book-grid">
          {pageItems.map((item) => (
            <BookCard
              key={item.id}
              item={item}
              onOpen={() => setSelectedIndex(items.indexOf(item))}
            />
          ))}
        </div>
        {nextButton}
      </div>

      <div className="book-footer">
        {prevButton}
        <span>
          Sida {clampedPage + 1} av {pageCount}
        </span>
        {nextButton}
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
