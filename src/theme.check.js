// Checks for the theme switcher: the pure helpers, the stored-choice rules and
// the DOM wiring (labels, meta theme-color). Run with:
//   node src/theme.check.js

const assert = require('assert');

// ---- pure helpers ----
const api = require('./theme.js');
assert.strictEqual(api.resolveTheme(null), 'dark', 'no choice = dark (the default theme)');
assert.strictEqual(api.resolveTheme('light'), 'light', 'a stored light choice wins');
assert.strictEqual(api.resolveTheme('dark'), 'dark');
assert.strictEqual(api.resolveTheme('nonsense'), 'dark', 'unknown value falls back to dark');
assert.strictEqual(api.nextTheme('dark'), 'light');
assert.strictEqual(api.nextTheme('light'), 'dark');
assert.strictEqual(api.nextTheme(null), 'dark', 'no current theme toggles to dark');

// ---- DOM wiring ----
function harness(opts) {
  const o = opts || {};
  const store = Object.assign({}, o.store);
  const root = { attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }, getAttribute(k) { return this.attrs[k] || null; } };
  const meta = { content: '#0B1120', setAttribute(k, v) { if (k === 'content') this.content = v; } };
  const btn = { label: 'Switch colour theme', setAttribute(k, v) { if (k === 'aria-label') this.label = v; } };
  const listeners = {};
  global.window = {
    localStorage: {
      getItem: k => (k in store ? store[k] : null),
      setItem: (k, v) => { store[k] = v; }
    }
  };
  global.document = {
    documentElement: root,
    readyState: 'complete',
    querySelector: sel => (sel.indexOf('theme-color') > -1 ? meta : null),
    getElementById: id => (id === 'themetoggle' ? btn : null),
    addEventListener: (t, fn) => { listeners[t] = fn; }
  };
  delete require.cache[require.resolve('./theme.js')];
  require('./theme.js');
  return { root, meta, btn, store, click() { listeners.click({ target: { closest: () => btn } }); } };
}

// First visit, nothing stored: dark, and the button offers light.
let h = harness();
assert.strictEqual(h.root.attrs['data-theme'], 'dark', 'dark on first load');
assert.strictEqual(h.meta.content, '#0B1120', 'theme-color follows the theme');
assert.strictEqual(h.btn.label, 'Switch to light theme', 'label names the action');

// One click: dark -> light, stored.
h.click();
assert.strictEqual(h.root.attrs['data-theme'], 'light');
assert.strictEqual(h.store['prochuno-theme'], 'light', 'choice is stored');
assert.strictEqual(h.meta.content, '#FAF8F5');
assert.strictEqual(h.btn.label, 'Switch to dark theme');

// Clicking again goes back to dark.
h.click();
assert.strictEqual(h.root.attrs['data-theme'], 'dark');
assert.strictEqual(h.store['prochuno-theme'], 'dark');

// A stored light choice wins on reload.
h = harness({ store: { 'prochuno-theme': 'light' } });
assert.strictEqual(h.root.attrs['data-theme'], 'light', 'a stored choice wins on reload');

// Storage that throws (private mode) must not break the page: dark.
global.window = { get localStorage() { throw new Error('blocked'); } };
delete require.cache[require.resolve('./theme.js')];
require('./theme.js');
assert.strictEqual(global.document.documentElement.attrs['data-theme'], 'dark', 'blocked storage still renders, in dark');

console.log('theme.check.js: all assertions passed');
