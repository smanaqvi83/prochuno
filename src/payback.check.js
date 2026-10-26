// Check for src/payback.js: runs the calculator against a minimal DOM stub.
// Usage: node src/payback.check.js
var fs = require('fs');
var assert = require('assert');

function run(inputs) {
  var nodes = {};
  function node(id) {
    if (!nodes[id]) nodes[id] = { id: id, value: '', textContent: '', innerHTML: '', hidden: false, addEventListener: function () {} };
    return nodes[id];
  }
  Object.keys(inputs).forEach(function (k) { node('p-' + k).value = String(inputs[k]); });
  global.window = {};
  global.document = { readyState: 'complete', getElementById: node, addEventListener: function () {} };
  var src = fs.readFileSync(__dirname + '/payback.js', 'utf8')
    .replace('__BUYBACK_DEFAULT__', '11').replace('__OLD_DEFAULT__', '26');
  new Function(src)();
  return function (id) { return node(id).textContent; };
}

var base = { kw: 10, cost: 1200000, units: 900, tariff: 60, yieldM: 125, self: 60, buyback: 11, oldbuyback: 26 };

// Right-sized home: net billing is slower than net metering was.
var r = run(base);
assert.strictEqual(r('r-month'), 'Rs 50,500');
assert.strictEqual(r('r-payback'), '2.0 years');
assert.strictEqual(r('r-nm'), '1.6 years');
assert.strictEqual(r('r-gap'), '+0.4 years longer');

// Oversized system: net metering paid the surplus at the old rate, so it must still win.
r = run(Object.assign({}, base, { kw: 20, cost: 2400000, units: 300 }));
assert.strictEqual(r('r-payback'), '4.7 years');
assert.strictEqual(r('r-nm'), '2.7 years');
assert.ok(/longer$/.test(r('r-gap')), 'net billing must not beat net metering here: ' + r('r-gap'));

// Old rate 0 reproduces the no-surplus-credit comparison.
r = run(Object.assign({}, base, { kw: 20, cost: 2400000, units: 300, oldbuyback: 0 }));
assert.strictEqual(r('r-nm'), '11 years');

console.log('payback.check.js: all assertions passed');
