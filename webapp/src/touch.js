import { useRef } from 'react'

// Lists show artist names as plain text on touch screens, where a small link is easy to hit by mistake.
export const isTouch = window.matchMedia('(pointer: coarse)').matches

const MIN_SWIPE = 50

const isZoomedIn = () => (window.visualViewport?.scale ?? 1) > 1.01

// Returns touch handlers to spread on the element that should react to horizontal swipes.
export function useSwipe(onPrev, onNext) {
  const start = useRef(null)

  return {
    onTouchStart: (e) => {
      const { clientX, clientY } = e.touches[0]
      start.current = e.touches.length === 1 && !isZoomedIn() ? { clientX, clientY } : null
    },
    onTouchCancel: () => {
      start.current = null
    },
    onTouchEnd: (e) => {
      const from = start.current
      start.current = null
      if (!from || isZoomedIn()) return
      const dx = e.changedTouches[0].clientX - from.clientX
      const dy = e.changedTouches[0].clientY - from.clientY
      if (Math.abs(dx) < MIN_SWIPE || Math.abs(dx) < 2 * Math.abs(dy)) return
      if (e.cancelable) e.preventDefault() // no click after a swipe
      if (dx < 0) onNext()
      else onPrev()
    },
  }
}
