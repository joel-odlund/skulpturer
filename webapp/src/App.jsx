import { useMemo, useState } from 'react'
import { MapContainer, TileLayer, Marker, Tooltip, useMap } from 'react-leaflet'
import MarkerClusterGroup from 'react-leaflet-cluster'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import sculptures from './data/sculptures.json'
import Gallery from './Gallery.jsx'
import Book from './Book.jsx'
import DetailOverlay from './DetailOverlay.jsx'
import { thumb } from './thumb.js'
import { isTouch } from './touch.js'
import './App.css'

const GOTHENBURG_CENTER = [57.7089, 11.9746]

const iconCache = new Map()

function photoIcon(item) {
  const cached = iconCache.get(item.id)
  if (cached) return cached
  const icon = L.divIcon({
    className: 'sculpture-pin',
    html: `<span class="sculpture-pin-photo"><img src="${thumb(item, 320)}" alt="" loading="lazy" /></span>`,
    iconSize: [42, 42],
    iconAnchor: [21, 21],
    popupAnchor: [0, -21],
    thumbSrc: thumb(item, 320),
  })
  iconCache.set(item.id, icon)
  return icon
}

function FlyToOnSelect({ item }) {
  const map = useMap()
  if (item && item.lat && item.lon) {
    map.flyTo([item.lat, item.lon], Math.max(map.getZoom(), 15), { duration: 0.6 })
  }
  return null
}

function MapView() {
  const [selectedIndex, setSelectedIndex] = useState(null)
  const [selectedList, setSelectedList] = useState('placed')
  const [query, setQuery] = useState('')
  const [showUnplaced, setShowUnplaced] = useState(false)

  const svSort = (a, b) => (a.title || '').localeCompare(b.title || '', 'sv')

  const placed = useMemo(
    () => sculptures.filter((s) => s.lat && s.lon).sort(svSort),
    []
  )
  const unplaced = useMemo(
    () => sculptures.filter((s) => !s.lat || !s.lon).sort(svSort),
    []
  )

  const filtered = useMemo(() => {
    if (!query.trim()) return placed
    const q = query.toLowerCase()
    return placed
      .filter(
        (s) =>
          (s.title || '').toLowerCase().includes(q) ||
          (s.artist || '').toLowerCase().includes(q) ||
          (s.location || '').toLowerCase().includes(q)
      )
      .sort(svSort)
  }, [placed, query])

  const activeList = selectedList === 'placed' ? filtered : unplaced
  const selected =
    selectedIndex === null ? null : activeList[selectedIndex] ?? null
  const openIn = (list, index) => {
    setSelectedList(list)
    setSelectedIndex(index)
  }
  const goPrev = () =>
    setSelectedIndex((i) => (i === null ? null : (i - 1 + activeList.length) % activeList.length))
  const goNext = () =>
    setSelectedIndex((i) => (i === null ? null : (i + 1) % activeList.length))

  return (
    <>
      <div className="gallery-toolbar">
        <input
          className="search"
          type="search"
          placeholder="Sök titel, konstnär eller plats…"
          value={query}
          onChange={(e) => {
            setSelectedIndex(null)
            setQuery(e.target.value)
          }}
        />
        <div className="counts">
          <span>{placed.length} på kartan</span>
          {unplaced.length > 0 && (
            <button className="unplaced-toggle" onClick={() => setShowUnplaced((v) => !v)}>
              {unplaced.length} utan plats
            </button>
          )}
        </div>
      </div>

      <div className="main">
        <MapContainer
          center={GOTHENBURG_CENTER}
          zoom={12}
          className="map"
          scrollWheelZoom
          fadeAnimation={false}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <MarkerClusterGroup
            chunkedLoading
            maxClusterRadius={40}
            iconCreateFunction={(cluster) => {
              const first = cluster.getAllChildMarkers()[0]
              const src = first?.options?.icon?.options?.thumbSrc
              return L.divIcon({
                className: 'sculpture-cluster',
                html: `<span class="sculpture-cluster-photo">${
                  src ? `<img src="${src}" alt="" />` : ''
                }<b>${cluster.getChildCount()}</b></span>`,
                iconSize: [46, 46],
                iconAnchor: [23, 23],
              })
            }}
          >
            {filtered.map((s, i) => (
              <Marker
                key={s.id}
                position={[s.lat, s.lon]}
                icon={photoIcon(s)}
                eventHandlers={{ click: () => openIn('placed', i) }}
              >
                <Tooltip direction="top" offset={[0, -22]} opacity={1}>
                  <div className="pin-tooltip">
                    <img src={thumb(s, 640)} alt="" />
                    <div className="pin-tooltip-body">
                      <strong>{s.title || 'Namnlös'}</strong>
                      <div className="pin-tooltip-meta">
                        {s.artist}
                        {s.year && ` · ${s.year}`}
                      </div>
                      {s.location && <div className="pin-tooltip-loc">📍 {s.location}</div>}
                    </div>
                  </div>
                </Tooltip>
              </Marker>
            ))}
          </MarkerClusterGroup>
          <FlyToOnSelect item={selectedList === 'placed' ? selected : null} />
        </MapContainer>

        {showUnplaced && (
          <div className="unplaced-panel">
            <div className="unplaced-header">
              <h3>Kunde inte placeras automatiskt</h3>
              <button onClick={() => setShowUnplaced(false)} aria-label="Stäng">
                ✕
              </button>
            </div>
            <ul>
              {unplaced.map((s, i) => (
                <li key={s.id} onClick={() => openIn('unplaced', i)}>
                  <img src={thumb(s, 320)} alt="" />
                  <div>
                    <strong>{s.title || 'Namnlös'}</strong>
                    <div className="muted">
                      {s.artistWikiUrl && !isTouch ? (
                        <a
                          href={s.artistWikiUrl}
                          target="_blank"
                          rel="noreferrer"
                          onClick={(e) => e.stopPropagation()}
                        >
                          {s.artist}
                        </a>
                      ) : (
                        s.artist
                      )}
                    </div>
                    <div className="muted">{s.location || s.raw}</div>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <DetailOverlay item={selected} onClose={() => setSelectedIndex(null)} onPrev={goPrev} onNext={goNext} />
    </>
  )
}

function App() {
  const [view, setView] = useState('gallery')

  return (
    <div className="app">
      <header className="topbar">
        <h1>Skulpturer i Göteborg</h1>
        <div className="view-switch">
          <button
            className={view === 'gallery' ? 'active' : ''}
            onClick={() => setView('gallery')}
          >
            Galleri
          </button>
          <button className={view === 'book' ? 'active' : ''} onClick={() => setView('book')}>
            Bok
          </button>
          <button className={view === 'map' ? 'active' : ''} onClick={() => setView('map')}>
            Karta
          </button>
        </div>
      </header>

      {view === 'gallery' && <Gallery sculptures={sculptures} />}
      {view === 'book' && <Book sculptures={sculptures} />}
      {view === 'map' && <MapView />}
    </div>
  )
}

export default App
