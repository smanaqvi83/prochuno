// Run: node src/calc.check.js
const assert = require('assert'), { solarSize } = require('./calc.js');
assert.deepStrictEqual(solarSize(1000), { lo: 7, hi: 8.5, roofLo: 560, roofHi: 850 });
assert.deepStrictEqual(solarSize(300), { lo: 2, hi: 2.5, roofLo: 160, roofHi: 250 });
assert.strictEqual(solarSize(49), null);      // below range
assert.strictEqual(solarSize(20001), null);   // above range
assert.strictEqual(solarSize(NaN), null);     // empty input
assert.strictEqual(solarSize(-5), null);
console.log('calc ok');
