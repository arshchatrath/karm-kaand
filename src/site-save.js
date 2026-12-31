export const SITE_KEY = 'margin.mission.site'
export const OLD_SITE_KEY = 'margin.mission.junkyard'

function progress(storage, key) {
  try {
    const value = JSON.parse(storage?.getItem(key))
    if (value?.version === 1 && Number.isInteger(value.progress) &&
        value.progress >= 0 && value.progress <= 3 &&
        Number.isInteger(value.checkpoint) && value.checkpoint >= -1 && value.checkpoint <= 2 &&
        ((value.done === true) === (value.progress === 3))) return value
  } catch {}
}

export function relocateSiteProgress(value) {
  const progress = value.progress
  return { version: 1, progress, checkpoint: -1, ...(progress === 3 && value.done && { done: true }) }
}

export function readSiteProgress(storage) {
  const current = progress(storage, SITE_KEY)
  if (current) return current
  const old = progress(storage, OLD_SITE_KEY)
  if (old) return relocateSiteProgress(old)
}
