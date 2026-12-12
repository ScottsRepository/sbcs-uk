document.addEventListener('DOMContentLoaded', () => {
  const emailLink = document.querySelector('[data-copy-email]');
  const feedbackEl = document.getElementById('copy-feedback');

  if (!emailLink || !feedbackEl) return;

  emailLink.addEventListener('click', () => {
    const address = emailLink.getAttribute('data-copy-email') || 'hello@sbcs.uk';
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      navigator.clipboard.writeText(address).then(() => {
        feedbackEl.textContent = `Copied ${address} to clipboard.`;
      }).catch(() => {
        feedbackEl.textContent = `Enquiries: ${address}`;
      });
    } else {
      feedbackEl.textContent = `Enquiries: ${address}`;
    }
  });
});