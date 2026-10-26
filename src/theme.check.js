// Checks for the theme switcher: the pure helpers, the stored-choice rules and
// the DOM wiring (labels, meta theme-color, system follow). Run with:
//   node src/theme.check.js

const assert = require('assert');

// ---- pure helpers ----
const api = require('./theme.js');
assert.strictEqual(api.resolveTheme(null, false), 'light', 'no choice + light system = light');
assert.strictEqual(api.resolveTheme(null, true), 'dark', 'no choice + dark system = dark');
assert.strictEqual(api.resolveTheme('light', true), 'light', 'explicit light beats a dark system');
assert.strictEqual(api.resolveTheme('dark', false), 'dark', 'explicit dark beats a light system');
assert.strictEqual(api.resolveTheme('nonsense', true), 'dark', 'unknown value falls back to the system');
assert.strictEqual(api.nextTheme('dark'), 'light');
assert.strictEqual(api.nextTheme('light'), 'dark');
assert.strictEqual(api.nextTheme(null), 'dark', 'no current theme toggles to dark');

// ---- DOM wiring ----
function harness(opts) {
  const o = opts || {};
  const store = Object.assign({}, o.store);
  const root = { attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }, getAttribute(k) { return this.attrs[k] || null; } };
  const meta = { content: '#F5F7FA', setAttribute(k, v) { if (k === 'content') this.content = v; } };
  const btn = { label: 'Switch colour theme', setAttribute(k, v) { if (k === 'aria-label') this.label = v; } };
  const listeners = {};
  global.window = {
    localStorage: {
      getItem: k => (k in store ? store[k] : null),
      setItem: (k, v) => { store[k] = v; }
    },
    matchMedia: () => ({ matches: !!o.systemDark, addEventListener() {} })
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

// System dark, no stored choice: dark, and the button offers light.
let h = harness({ systemDark: true });
assert.strictEqual(h.root.attrs['data-theme'], 'dark', 'system dark applies on load');
assert.strictEqual(h.meta.content, '#0F1620', 'theme-color follows the theme');
assert.strictEqual(h.btn.label, 'Switch to light theme', 'label names the action');

// One click: dark -> light, stored.
h.click();
assert.strictEqual(h.root.attrs['data-theme'], 'light');
assert.strictEqual(h.store['prochuno-theme'], 'light', 'choice is stored');
assert.strictEqual(h.meta.content, '#F5F7FA');

// Clicking again goes back to dark.
h.click();
assert.strictEqual(h.root.attrs['data-theme'], 'dark');
assert.strictEqual(h.store['prochuno-theme'], 'dark');

// Stored light wins over a dark system.
h = harness({ systemDark: true, store: { 'prochuno-theme': 'light' } });
assert.strictEqual(h.root.attrs['data-theme'], 'light', 'a stored choice wins on reload');

// Stored dark wins over a light system.
h = harness({ systemDark: false, store: { 'prochuno-theme': 'dark' } });
assert.strictEqual(h.root.attrs['data-theme'], 'dark');

// Light system, no choice: light.
h = harness({ systemDark: false });
assert.strictEqual(h.root.attrs['data-theme'], 'light');
assert.strictEqual(h.btn.label, 'Switch to dark theme');

// Storage that throws (private mode) must not break the page.
global.window = {
  get localStorage() { throw new Error('blocked'); },
  matchMedia: () => ({ matches: false, addEventListener() {} })
};
delete require.cache[require.resolve('./theme.js')];
require('./theme.js');
assert.strictEqual(global.document.documentElement.attrs['data-theme'], 'light', 'blocked storage still renders');

console.log('theme.check.js: all assertions passed');
