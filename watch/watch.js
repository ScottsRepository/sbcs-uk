document.addEventListener('DOMContentLoaded', () => {
  const isSafeUrl = (value) => {
    if (typeof value !== 'string' || !value.trim()) {
      return false;
    }
    try {
      const parsed = new URL(value.trim());
      return parsed.protocol === 'https:' || parsed.protocol === 'http:';
    } catch (err) {
      return false;
    }
  };

  const applyEntry = (prefix, entry, fallbackLabel) => {
    if (!entry || typeof entry !== 'object') {
      return;
    }

    const titleEl = document.getElementById(`${prefix}-title`);
    const dateEl = document.getElementById(`${prefix}-date`);
    const linkEl = document.getElementById(`${prefix}-link`);
    const thumbLinkEl = document.getElementById(`${prefix}-thumb-link`);
    const thumbEl = document.getElementById(`${prefix}-thumb`);

    if (titleEl && typeof entry.title === 'string' && entry.title.trim()) {
      titleEl.textContent = entry.title.trim();
    }

    if (dateEl) {
      const dateText = typeof entry.date === 'string' && entry.date.trim()
        ? `${fallbackLabel} - ${entry.date.trim()}`
        : fallbackLabel;
      dateEl.textContent = dateText;
    }

    if (isSafeUrl(entry.watch_url)) {
      const safeWatchUrl = entry.watch_url.trim();
      if (linkEl) {
        linkEl.href = safeWatchUrl;
      }
      if (thumbLinkEl) {
        thumbLinkEl.href = safeWatchUrl;
      }
    }

    if (thumbEl && isSafeUrl(entry.thumbnail_url)) {
      thumbEl.src = entry.thumbnail_url.trim();
      if (typeof entry.title === 'string' && entry.title.trim()) {
        thumbEl.alt = `Thumbnail for ${entry.title.trim()}`;
      }
    }
  };

  fetch('../data/latest-video.json', { cache: 'no-store' })
    .then((response) => {
      if (!response.ok) {
        throw new Error('Failed to load latest-video.json');
      }
      return response.json();
    })
    .then((data) => {
      if (!data || typeof data !== 'object') {
        return;
      }
      applyEntry('latest-video', data.latest_video, 'Public video');
      applyEntry('latest-short', data.latest_short, 'Public Short');
    })
    .catch(() => {
      // Keep fallback HTML and JSON-backed defaults on fetch error.
    });
});
