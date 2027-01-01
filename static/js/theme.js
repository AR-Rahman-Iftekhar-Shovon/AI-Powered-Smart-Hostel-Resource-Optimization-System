/* ═══════════════════════════════════════════
   LIGHT AND DARK THEME
   Loaded in <head>, so the page never shows the wrong theme first.
═══════════════════════════════════════════ */
function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  const icon = document.getElementById('themeIcon');
  if (icon) icon.className = theme === 'dark' ? 'bi bi-sun' : 'bi bi-moon-stars';
}

function savedTheme() {
  return localStorage.getItem('theme') === 'dark' ? 'dark' : 'light';
}

function toggleTheme() {
  const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  localStorage.setItem('theme', next);
  applyTheme(next);
}

applyTheme(savedTheme());
window.addEventListener('DOMContentLoaded', () => applyTheme(savedTheme()));  // the icon exists now
window.addEventListener('pageshow', () => applyTheme(savedTheme()));  // after the Back button
