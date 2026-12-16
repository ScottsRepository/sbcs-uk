document.addEventListener('DOMContentLoaded', () => {
  const container = document.getElementById('updates-container');

  if (!container) {
    return;
  }

  const renderMessage = (text) => {
    container.textContent = '';
    const card = document.createElement('article');
    card.className = 'card update-card';
    const paragraph = document.createElement('p');
    paragraph.className = 'update-meta';
    paragraph.textContent = text;
    card.appendChild(paragraph);
    container.appendChild(card);
  };

  const renderUpdates = (items) => {
    if (!Array.isArray(items) || items.length === 0) {
      renderMessage('No updates are listed right now. Please check back later.');
      return;
    }

    container.textContent = '';

    items.slice(0, 12).forEach((item) => {
      if (!item || typeof item !== 'object') {
        return;
      }

      const title = typeof item.title === 'string' ? item.title.trim() : '';
      const source = typeof item.source === 'string' ? item.source.trim() : '';
      const date = typeof item.date === 'string' ? item.date.trim() : '';
      const link = typeof item.link === 'string' ? item.link.trim() : '';

      if (!title || !link) {
        return;
      }

      let safeUrl = '';
      try {
        const parsed = new URL(link);
        if (parsed.protocol === 'https:' || parsed.protocol === 'http:') {
          safeUrl = parsed.href;
        }
      } catch (err) {
        safeUrl = '';
      }

      if (!safeUrl) {
        return;
      }

      const article = document.createElement('article');
      article.className = 'card update-card';

      const meta = document.createElement('p');
      meta.className = 'update-meta';
      const parts = [source, date].filter(Boolean);
      meta.textContent = parts.join(' - ');

      const heading = document.createElement('h3');
      heading.textContent = title;

      const actionWrap = document.createElement('p');
      actionWrap.className = 'update-link-wrap';

      const anchor = document.createElement('a');
      anchor.className = 'text-link';
      anchor.href = safeUrl;
      anchor.target = '_blank';
      anchor.rel = 'noopener noreferrer';
      anchor.textContent = 'Read source';

      actionWrap.appendChild(anchor);
      article.appendChild(meta);
      article.appendChild(heading);
      article.appendChild(actionWrap);
      container.appendChild(article);
    });

    if (!container.children.length) {
      renderMessage('No updates are listed right now. Please check back later.');
    }
  };

  fetch('updates.json', { cache: 'no-store' })
    .then((response) => {
      if (!response.ok) {
        throw new Error('Failed to load updates');
      }
      return response.json();
    })
    .then((data) => {
      const list = Array.isArray(data) ? data : (Array.isArray(data.items) ? data.items : []);
      renderUpdates(list);
    })
    .catch(() => {
      renderMessage('Unable to load updates right now. Please try again later.');
    });
});
