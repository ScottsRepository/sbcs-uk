(function () {
  function initNav() {
    var navToggle = document.querySelector('.nav-toggle');
    var primaryNav = document.getElementById('primary-nav');
    if (!navToggle || !primaryNav) return;
    navToggle.setAttribute('data-nav-ready', 'true');
    function closeMenu() { var navCheck = document.getElementById('nav-toggle-check'); if (navCheck) { navCheck.checked = false; }
      navToggle.setAttribute('aria-expanded', 'false');
      primaryNav.classList.remove('is-open');
    }
    navToggle.addEventListener('click', function () {
      var open = navToggle.getAttribute('aria-expanded') !== 'true';
      navToggle.setAttribute('aria-expanded', String(open));
      if (open) { primaryNav.classList.add('is-open'); } else { primaryNav.classList.remove('is-open'); }
    });
    Array.prototype.forEach.call(primaryNav.querySelectorAll('a'), function (link) {
      link.addEventListener('click', function () {
        if (window.innerWidth <= 960) closeMenu();
      });
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') closeMenu();
    });
    window.addEventListener('resize', function () {
      if (window.innerWidth > 960) closeMenu();
    });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initNav);
  } else {
    initNav();
  }
})();
