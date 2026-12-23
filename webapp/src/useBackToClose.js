import { useEffect } from 'react'

// True while our own history.back() is on its way. Shared, since switching view replaces the overlay.
let leaving = false

// Keeps exactly one history entry while the overlay is open, so that the system Back button closes it.
export function useBackToClose(open, onClose) {
  useEffect(() => {
    const sync = () => {
      const onEntry = Boolean(window.history.state?.overlay)
      if (open && !onEntry) window.history.pushState({ overlay: true }, '')
      if (!open && onEntry && !leaving) {
        leaving = true
        window.history.back()
      }
    }
    const onPop = () => {
      const wasOurs = leaving
      leaving = false
      if (open && !wasOurs && !window.history.state?.overlay) onClose()
      else sync()
    }
    sync()
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [open, onClose])
}
