import { useEffect, useRef } from 'react'
import { useSwipe } from './touch.js'
import { useBackToClose } from './useBackToClose.js'

export default function DetailOverlay({ item, onClose, onPrev, onNext }) {
  const ref = useRef(null)
  const swipe = useSwipe(onPrev, onNext)
  useBackToClose(Boolean(item), onClose)

  useEffect(() => {
    if (!item) return
    const onKey = (e) => {
      if (e.key === 'Escape') onClose()
      if (e.key === 'ArrowLeft') onPrev()
      if (e.key === 'ArrowRight') onNext()
    }
    window.addEventListener('keydown', onKey)
    ref.current?.focus({ preventScroll: true })
    return () => window.removeEventListener('keydown', onKey)
  }, [item, onClose, onPrev, onNext])

  if (!item) return null

  return (
    <div className="gallery-overlay" onClick={onClose} {...swipe}>
      <button
        className="gallery-nav gallery-nav-prev"
        onClick={(e) => {
          e.stopPropagation()
          onPrev()
        }}
        aria-label="Föregående"
      >
        ‹
      </button>
      <div
        className="gallery-detail"
        role="dialog"
        aria-modal="true"
        tabIndex={-1}
        ref={ref}
        onClick={(e) => e.stopPropagation()}
      >
        <button className="detail-close" onClick={onClose} aria-label="Stäng">
          ✕
        </button>
        <div className="gallery-detail-image">
          <img src={item.image} alt={item.title || 'Skulptur'} />
        </div>
        <div className="gallery-detail-info" key={item.id}>
          <h2>{item.title || 'Namnlös'}</h2>
          <p className="detail-meta">
            {item.artist &&
              (item.artistWikiUrl ? (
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
          {item.raw && <p className="detail-raw">{item.raw}</p>}
        </div>
      </div>
      <button
        className="gallery-nav gallery-nav-next"
        onClick={(e) => {
          e.stopPropagation()
          onNext()
        }}
        aria-label="Nästa"
      >
        ›
      </button>
    </div>
  )
}
