// Theme: dark navy by default; light only when the visitor chooses it.
//
// The initial <script> in <head> runs before first paint, so there is no flash of
// the wrong theme. With JavaScript off, src/site.css treats a page without a
// data-theme attribute as dark too.
//
// Stored choice: localStorage 'prochuno-theme' = 'light' | 'dark'. Unset means dark.

var THEME_KEY = 'prochuno-theme';
var DEFAULT_THEME = 'dark';

function resolveTheme(stored) {
  return stored === 'light' || stored === 'dark' ? stored : DEFAULT_THEME;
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

function applyTheme(theme) {
  var root = document.documentElement;
  root.setAttribute('data-theme', theme);
  var meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', theme === 'dark' ? '#0B1120' : '#FAF8F5');
  var btn = document.getElementById('themetoggle');
  if (btn) btn.setAttribute('aria-label', theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
}

if (typeof document !== 'undefined' && document.documentElement) {
  applyTheme(resolveTheme(readStored()));

  // Delegated: the button may not exist yet while <head> is parsing.
  document.addEventListener('click', function (e) {
    var el = e.target && e.target.closest ? e.target.closest('#themetoggle') : null;
    if (!el) return;
    var chosen = nextTheme(document.documentElement.getAttribute('data-theme') || DEFAULT_THEME);
    writeStored(chosen);
    applyTheme(chosen);
  });

  // The toggle button is parsed after this script, so refresh its label once the
  // document is ready.
  var relabel = function () {
    applyTheme(document.documentElement.getAttribute('data-theme') || resolveTheme(readStored()));
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', relabel);
  else relabel();
}

if (typeof module !== 'undefined') module.exports = { resolveTheme: resolveTheme, nextTheme: nextTheme };
