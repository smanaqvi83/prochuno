// Checks for the theme switcher: the pure helpers, the stored-choice rules and
// the DOM wiring (labels, meta theme-color). Run with:
//   node src/theme.check.js

const assert = require('assert');

// ---- pure helpers ----
const api = require('./theme.js');
assert.strictEqual(api.resolveTheme(null), 'light', 'no choice = light (the default theme)');
assert.strictEqual(api.resolveTheme('light'), 'light', 'a stored light choice wins');
assert.strictEqual(api.resolveTheme('dark'), 'dark');
assert.strictEqual(api.resolveTheme('nonsense'), 'light', 'unknown value falls back to light');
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

// First visit, nothing stored: light, and the button offers dark.
let h = harness();
assert.strictEqual(h.root.attrs['data-theme'], 'light', 'light on first load');
assert.strictEqual(h.meta.content, '#F7F9FC', 'theme-color follows the theme');
assert.strictEqual(h.btn.label, 'Switch to dark theme', 'label names the action');

// One click: light -> dark, stored.
h.click();
assert.strictEqual(h.root.attrs['data-theme'], 'dark');
assert.strictEqual(h.store['prochuno-theme'], 'dark', 'choice is stored');
assert.strictEqual(h.meta.content, '#0B1120');
assert.strictEqual(h.btn.label, 'Switch to light theme');

// Clicking again goes back to light.
h.click();
assert.strictEqual(h.root.attrs['data-theme'], 'light');
assert.strictEqual(h.store['prochuno-theme'], 'light');
assert.strictEqual(h.meta.content, '#F7F9FC');

// A stored light choice wins on reload.
h = harness({ store: { 'prochuno-theme': 'light' } });
assert.strictEqual(h.root.attrs['data-theme'], 'light', 'a stored choice wins on reload');
assert.strictEqual(h.meta.content, '#F7F9FC');

// Storage that throws (private mode) must not break the page: light.
global.window = { get localStorage() { throw new Error('blocked'); } };
delete require.cache[require.resolve('./theme.js')];
require('./theme.js');
assert.strictEqual(global.document.documentElement.attrs['data-theme'], 'light', 'blocked storage still renders, in light');

console.log('theme.check.js: all assertions passed');
