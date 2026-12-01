// Catalogue uses song records for deduplication/playback, but Navidrome artwork
// resolves album covers from *album* records. Song ('mf-') images can be missing
// even where the matching album ('al-') cover exists. Resolve the real album
// records so custom album-cover overrides and cache imageHash are respected.
export const distinctCatalogueAlbumIds = (songs) => {
  const ids = []
  const seen = new Set()
  for (const song of songs || []) {
    if (!song?.albumId) continue
    const id = String(song.albumId)
    if (seen.has(id)) continue
    seen.add(id)
    ids.push(id)
  }
  return ids
}

export const loadCatalogueAlbumArt = async (dataProvider, songs, limit = Infinity) => {
  const ids = distinctCatalogueAlbumIds(songs).slice(0, limit)
  if (!ids.length) return {}
  const records = {}
  // Bounded batch requests avoid generating one request per track. getMany
  // returns the same album records used by ordinary Navidrome album views.
  for (let i = 0; i < ids.length; i += 40) {
    const batch = ids.slice(i, i + 40)
    try {
      const result = await dataProvider.getMany('album', { ids: batch })
      for (const album of result?.data || []) {
        if (album?.id) records[String(album.id)] = album
      }
    } catch (error) {
      // Some servers may not support getMany or may reject a batch. Fall back
      // to bounded individual requests without breaking Catalogue playback.
      console.warn('Catalogue album artwork batch unavailable:', error)
    }
    const missing = batch.filter((id) => !records[id])
    for (let j = 0; j < missing.length; j += 6) {
      const results = await Promise.allSettled(missing.slice(j, j + 6).map((id) =>
        dataProvider.getOne('album', { id })))
      results.forEach((result) => {
        if (result.status === 'fulfilled' && result.value?.data?.id) {
          const album = result.value.data
          records[String(album.id)] = album
        }
      })
    }
  }
  return records
}
