// Theme: light, dark, or whatever the system says until the visitor chooses.
//
// The initial <script> in <head> runs before first paint, so there is no flash of
// the wrong theme. With JavaScript off, src/site.css still applies the dark tokens
// through prefers-color-scheme, because no data-theme attribute is set.
//
// Stored choice: localStorage 'prochuno-theme' = 'light' | 'dark'. Unset means
// follow the system, including when the system changes while the page is open.

var THEME_KEY = 'prochuno-theme';

function resolveTheme(stored, systemIsDark) {
  if (stored === 'light' || stored === 'dark') return stored;
  return systemIsDark ? 'dark' : 'light';
}

function nextTheme(current) {
  return current === 'dark' ? 'light' : 'dark';
}

function readStored() {
  try {
    var v = window.localStorage.getItem(THEME_KEY);
    return v === 'light' || v === 'dark' ? v : null;
  } catch (e) {
    return null;
  }
}

function writeStored(theme) {
  try { window.localStorage.setItem(THEME_KEY, theme); } catch (e) {}
}

function systemIsDark() {
  try { return window.matchMedia('(prefers-color-scheme: dark)').matches; } catch (e) { return false; }
}

function applyTheme(theme) {
  var root = document.documentElement;
  root.setAttribute('data-theme', theme);
  var meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', theme === 'dark' ? '#0F1620' : '#F5F7FA');
  var btn = document.getElementById('themetoggle');
  if (btn) btn.setAttribute('aria-label', theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
}

if (typeof document !== 'undefined' && document.documentElement) {
  applyTheme(resolveTheme(readStored(), systemIsDark()));

  // Delegated: the button may not exist yet while <head> is parsing.
  document.addEventListener('click', function (e) {
    var el = e.target && e.target.closest ? e.target.closest('#themetoggle') : null;
    if (!el) return;
    var current = document.documentElement.getAttribute('data-theme') || resolveTheme(null, systemIsDark());
    var chosen = nextTheme(current);
    writeStored(chosen);
    applyTheme(chosen);
  });

  // The toggle button is parsed after this script, so refresh its label once the
  // document is ready.
  var relabel = function () {
    applyTheme(document.documentElement.getAttribute('data-theme') || resolveTheme(readStored(), systemIsDark()));
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', relabel);
  else relabel();

  try {
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function (e) {
      if (!readStored()) applyTheme(resolveTheme(null, e.matches));
    });
  } catch (e) {
    // Older Safari only has addListener; the choice still applies on the next page.
  }
}

if (typeof module !== 'undefined') module.exports = { resolveTheme: resolveTheme, nextTheme: nextTheme };
