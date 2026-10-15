// Run: node src/winter-solar.check.js
//
// Hand-calculated unit tests for the pure winter solar numeric contract in
// src/winter-solar.js. Node built-ins only: no DOM, no network, no dependencies.
//
// The PVGIS fixture is the real read-only src/winter-pvgis.json, so the
// generation tests use the exact stored JRC PVGIS 5.3 values. Money, heat,
// battery and payback cases are worked by hand in the comments.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const W = require('./winter-solar.js');

const PVGIS = JSON.parse(fs.readFileSync(path.join(__dirname, 'winter-pvgis.json'), 'utf8'));

function near(actual, expected, eps) {
  eps = eps || 1e-9;
  assert.ok(Math.abs(actual - expected) < eps,
    'expected ' + expected + ' got ' + actual);
}

// Use the real file for every month, not just the reduced widget view.
function monthsOf(city, tilt) {
  return PVGIS.cities[city][tilt].months;
}

// --- number parsing: empty string is not zero ------------------------------
assert.strictEqual(W.toNumber(''), null);
assert.strictEqual(W.toNumber('   '), null);
assert.strictEqual(W.toNumber(null), null);
assert.strictEqual(W.toNumber(undefined), null);
assert.strictEqual(W.toNumber('0'), 0);
assert.strictEqual(W.toNumber(0), 0);
assert.strictEqual(W.toNumber('12.5'), 12.5);
assert.strictEqual(W.toNumber(-3), -3);
assert.strictEqual(W.toNumber('abc'), null);
assert.strictEqual(W.toNumber(NaN), null);
assert.strictEqual(W.toNumber(Infinity), null);
assert.strictEqual(W.toNumber('-Infinity'), null);

// --- generic bounds --------------------------------------------------------
assert.strictEqual(W.inRange(0, 0, 10), true);
assert.strictEqual(W.inRange(10, 0, 10), true);
assert.strictEqual(W.inRange(11, 0, 10), false);
assert.strictEqual(W.inRange(-1, 0, 10), false);
assert.strictEqual(W.inRange(null, 0, 10), false);
assert.strictEqual(W.inRange(NaN, 0, 10), false);
assert.strictEqual(W.isFraction(0.5), true);
assert.strictEqual(W.isFraction(1), true);
assert.strictEqual(W.isFraction(1.01), false);   // over 100%
assert.strictEqual(W.isFraction(0), false);
assert.strictEqual(W.isFraction(-0.1), false);

// --- generation: exact stored PVGIS values for Lahore ----------------------
// Nov E_m 136.85, Dec 137.39, Jan 129.74 (standard); winter 146.81/150.86/140.14.
const genWinter = W.generation(PVGIS, 'Lahore', 'winter', 5, [11, 12, 1]);
assert.strictEqual(genWinter.found, true);
assert.strictEqual(genWinter.months.length, 3);
assert.strictEqual(genWinter.months[0].month, 11);
near(genWinter.months[0].kwh, 146.81 * 5);        // 734.05
near(genWinter.months[1].kwh, 150.86 * 5);        // 754.30
near(genWinter.months[2].kwh, 140.14 * 5);        // 700.70
near(genWinter.totalKwh, 437.81 * 5);             // 2189.05

const genStd = W.generation(PVGIS, 'Lahore', 'standard', 5, [11, 12, 1]);
near(genStd.totalKwh, 403.98 * 5);                // 2019.90
near(genStd.months[0].kwh, 136.85 * 5);

// Scaling has to stay linear in kWp.
near(W.generation(PVGIS, 'Lahore', 'winter', 1, [1]).months[0].kwh, 140.14);
near(W.generation(PVGIS, 'Lahore', 'winter', 10, [1]).months[0].kwh, 1401.4);

// Unknown city and unknown tilt do not fabricate a model.
assert.strictEqual(W.generation(PVGIS, 'Atlantis', 'winter', 5, [1]).found, false);
assert.strictEqual(W.generation(PVGIS, 'Lahore', 'summer', 5, [1]).found, false);
assert.strictEqual(W.generation(PVGIS, 'Lahore', 'winter', null, [1]).found, false);
assert.strictEqual(W.generation(PVGIS, 'Lahore', 'winter', -2, [1]).found, false);
assert.strictEqual(W.generation(PVGIS, 'Lahore', 'winter', 1001, [1]).found, false);
assert.strictEqual(W.generation(PVGIS, 'Lahore', 'winter', 1e308, [1]).found, false);
assert.strictEqual(W.generation(PVGIS, 'Lahore', 'winter', 5, [1]).totalKwh, 140.14 * 5);

// Daily value is the stored E_d, also scaled.
near(genWinter.months[2].kwhDay, 4.52 * 5);       // 22.60

// --- soil loss and money ---------------------------------------------------
near(W.soilLoss(400, 10).kwh, 40);
near(W.soilLoss(400, 0).kwh, 0);
near(W.soilLoss(400, 25).kwh, 100);
assert.strictEqual(W.soilLoss(400, null), null);
assert.strictEqual(W.soilLoss(400, -1), null);
assert.strictEqual(W.soilLoss(400, 101), null);
near(W.money(218.905, 50), 10945.25);
near(W.money(100, 0), 0);
assert.strictEqual(W.money(100, null), null);
assert.strictEqual(W.money(100, -50), null);
assert.strictEqual(W.money(1e308, 1e308), null);

// --- recovery: cleaning-only, tilt-only and combined -----------------------
// 5 kWp, 10% additional soiling, Lahore, Nov+Dec+Jan.
// winter clean 2189.05; winter dirty = *0.9 = 1970.145
// standard clean 2019.90; standard dirty = *0.9 = 1817.91
// cleaning-only 218.905; tilt-only 169.15; combined 371.14
const rec = W.recovery(PVGIS, 'Lahore', 5, 10);
near(rec.winterClean, 2189.05);
near(rec.winterDirty, 1970.145);
near(rec.standardClean, 2019.9);
near(rec.standardDirty, 1817.91);
near(rec.cleaningOnly, 218.905);
near(rec.tiltOnly, 169.15);
near(rec.combined, 371.14);
assert.strictEqual(rec.soilPct, 10);
assert.strictEqual(rec.kwp, 5);

// Negative tilt delta must stay negative. Quetta is not modelled, so use a
// real city where the winter heuristic is worse in one month: Karachi July is
// out of the winter window, but the function must not clamp a negative month.
const karStd = W.generation(PVGIS, 'Karachi', 'standard', 1, [11]);
const karWin = W.generation(PVGIS, 'Karachi', 'winter', 1, [11]);
near(karWin.totalKwh - karStd.totalKwh, (158.69 - 146.91)); // +11.78, positive here
// Explicitly assert the raw-delta helper never clamps: feeding a tiltKnown
// negative through recovery months where winter is worse (Lahore Apr) stays < 0.
const aprRec = W.recovery(PVGIS, 'Lahore', 1, 0, [4]);
near(aprRec.tiltOnly, 137.42 - 148.05);           // -10.63, kept negative
assert.ok(aprRec.tiltOnly < 0);

// Zero soiling means cleaning-only is zero but tilt-only is unchanged.
const rec0 = W.recovery(PVGIS, 'Lahore', 5, 0);
near(rec0.cleaningOnly, 0);
near(rec0.tiltOnly, 169.15);
near(rec0.combined, 169.15);

// --- daytime heating energy ------------------------------------------------
// geyser 2000 W x 2 h = 4.0, AC 1100 W x 3 h = 3.3, induction 1500 W x 1 h = 1.5
const apps = [
  { name: 'Storage geyser', watts: 2000, hours: 2 },
  { name: 'AC', watts: 1100, hours: 3 },
  { name: 'Induction', watts: 1500, hours: 1 }
];
near(W.dailyHeatingKwh(apps), 8.8);
near(W.dailyHeatingKwh([]), 0);
assert.strictEqual(W.dailyHeatingKwh([{ name: 'x', watts: NaN, hours: 1 }]), null);
assert.strictEqual(W.dailyHeatingKwh([{ name: 'x', watts: -1, hours: 1 }]), null);
assert.strictEqual(W.dailyHeatingKwh([{ name: 'x', watts: 1e308, hours: 5 }]), null);

// --- window generation: measured value or explicit user fraction -----------
near(W.windowGeneration({ mode: 'measured', measuredKwh: 9 }), 9);
near(W.windowGeneration({ mode: 'fraction', fraction: 50, modeledKwh: 22.6 }), 11.3);
assert.strictEqual(W.windowGeneration({ mode: 'measured', measuredKwh: null }), null);
assert.strictEqual(W.windowGeneration({ mode: 'fraction', fraction: null, modeledKwh: 22.6 }), null);
assert.strictEqual(W.windowGeneration({ mode: 'fraction', fraction: 101, modeledKwh: 22.6 }), null);
assert.strictEqual(W.windowGeneration({ mode: 'measured', measuredKwh: -1 }), null);

// --- duration, uniqueness and inverter-cap invariants ---------------------
const sch = W.buildSchedule(apps, 5, 300);
assert.strictEqual(sch.feasible, true);
assert.strictEqual(sch.slots.length, 10);
assert.deepStrictEqual(sch.placed.map(p => p.placed), [2, 3, 1]);
for (const slot of sch.slots) {
  assert.strictEqual(new Set(slot.items.map(x => x.key)).size, slot.items.length,
    'an appliance cannot run twice within a time slot');
  assert.ok(slot.load <= 5);
  near(slot.load, 0.3 + slot.items.reduce((n,x)=>n+x.watts/1000,0));
}
near(sch.slots.reduce((sum,s)=>sum+(s.load-0.3)*0.5,0), 8.8);
const fractional = W.buildSchedule([{name:'Geyser',watts:2000,hours:1.5}], 2);
assert.strictEqual(fractional.feasible,true);
near(fractional.placed[0].placed,1.5);
assert.strictEqual(fractional.slots.filter(s=>s.items.length).length,3);
assert.strictEqual(W.buildSchedule([{name:'Geyser',watts:2000,hours:1}],2,500).feasible,false);
assert.strictEqual(W.buildSchedule([{name:'Heater',watts:500,hours:6}],5).feasible,false);
assert.strictEqual(W.buildSchedule([{name:'Heater',watts:500,hours:0.3}],5).feasible,false);
assert.strictEqual(W.buildSchedule([{name:'x',watts:-1,hours:1}],5).feasible,false);
assert.strictEqual(W.buildSchedule(apps,0).feasible,false);
assert.strictEqual(W.buildSchedule(apps,NaN).feasible,false);

// --- battery sizing ---------------------------------------------------------
// evening 1000 W x 4 h = 4.0 kWh usable; nominal = 4 / (0.8 * 0.9) = 5.5555...
const bat = W.batteryNominal({ eveningWatts: 1000, hours: 4, dod: 0.8, efficiency: 0.9 });
assert.strictEqual(bat.valid, true);
near(bat.usableKwh, 4.0);
near(bat.nominalKwh, 4 / (0.8 * 0.9));
// A battery never creates energy: usable and nominal are finite and positive.
assert.ok(bat.nominalKwh >= bat.usableKwh);

assert.strictEqual(W.batteryNominal({ eveningWatts: 1000, hours: 4, dod: 1.1, efficiency: 0.9 }).valid, false);
assert.strictEqual(W.batteryNominal({ eveningWatts: 1000, hours: 4, dod: 0.8, efficiency: 1.2 }).valid, false);
assert.strictEqual(W.batteryNominal({ eveningWatts: 1000, hours: 4, dod: 0, efficiency: 0.9 }).valid, false);
assert.strictEqual(W.batteryNominal({ eveningWatts: null, hours: 4, dod: 0.8, efficiency: 0.9 }).valid, false);
assert.strictEqual(W.batteryNominal({ eveningWatts: -1000, hours: 4, dod: 0.8, efficiency: 0.9 }).valid, false);
assert.strictEqual(W.batteryNominal({ eveningWatts: 1e308, hours: 100, dod: 0.8, efficiency: 0.9 }).valid, false);

// --- net monthly saving -----------------------------------------------------
// avoided LPG 8000 - grid 1500 - opportunity 100 x 11 = 5400
near(W.netMonthlySaving({ avoidedLpg: 8000, incrementalGridCost: 1500, selfConsumedKwh: 100, exportCredit: 11 }), 5400);
assert.strictEqual(W.netMonthlySaving({ avoidedLpg: null, incrementalGridCost: 1500, selfConsumedKwh: 0, exportCredit: 11 }), null);
assert.strictEqual(W.netMonthlySaving({ avoidedLpg: 8000, incrementalGridCost: -1, selfConsumedKwh: 0, exportCredit: 11 }), null);
assert.strictEqual(W.netMonthlySaving({ avoidedLpg: 8000, incrementalGridCost: 1500, selfConsumedKwh: -5, exportCredit: 11 }), null);

// --- ETC hot water ----------------------------------------------------------
// 4 people x 40 L/person/day = 160 L/day -> the 200 L model, not a silent cap.
near(W.hotWaterDemand(4, 40), 160);
assert.strictEqual(W.etcCapacity(160).liters, 200);
assert.strictEqual(W.etcCapacity(150).liters, 150);
assert.strictEqual(W.etcCapacity(150.1).liters, 200);
assert.strictEqual(W.etcCapacity(300).liters, 300);
assert.strictEqual(W.etcCapacity(301).custom, true);
assert.strictEqual(W.etcCapacity(301).liters, null);
assert.strictEqual(W.etcCapacity(null).valid, false);
assert.strictEqual(W.etcCapacity(-5).valid, false);

// heat kWh/day = litres x temperature rise x 0.001163
// 160 x 40 x 0.001163 = 7.4432
near(W.heatKwhPerDay(160, 40), 7.4432);
near(W.heatKwhPerDay(160, 0), 0);
assert.strictEqual(W.heatKwhPerDay(160, -1), null);
assert.strictEqual(W.heatKwhPerDay(null, 40), null);

// annual electricity saving = heat x 365 x solar fraction x tariff
// 7.4432 x 365 x 0.7 x 50 = 95086.88
near(W.annualElectricSaving(7.4432, 70, 50), 95086.88);
assert.strictEqual(W.annualElectricSaving(7.4432, 101, 50), null); // over 100%
assert.strictEqual(W.annualElectricSaving(7.4432, -1, 50), null);
assert.strictEqual(W.annualElectricSaving(7.4432, 70, null), null);

// LPG avoided annual expense = entered annual LPG spend x solar fraction
near(W.annualLpgSaving(60000, 70), 42000);
assert.strictEqual(W.annualLpgSaving(60000, 101), null);

// payback = installed cost / (annual saving - annual maintenance)
// 250000 / (95086.88 - 5000) = 2.77509...
near(W.payback(250000, 95086.88, 5000), 250000 / (95086.88 - 5000));
assert.strictEqual(W.payback(250000, 4000, 5000), null);   // saving <= maintenance
assert.strictEqual(W.payback(250000, 10000, 10000), null); // saving == maintenance
assert.strictEqual(W.payback(null, 95086.88, 5000), null);
assert.strictEqual(W.payback(250000, 95086.88, null), null);
assert.strictEqual(W.payback(-1, 95086.88, 5000), null);

// a low/high installed-cost quote gives a payback range only with valid costs
const pr = W.paybackRange(200000, 300000, 95086.88, 5000);
assert.strictEqual(pr.valid, true);
near(pr.low, 200000 / (95086.88 - 5000));
near(pr.high, 300000 / (95086.88 - 5000));
assert.strictEqual(W.paybackRange(300000, 200000, 95086.88, 5000).valid, false); // low > high
assert.strictEqual(W.paybackRange(200000, null, 95086.88, 5000).valid, false);
assert.strictEqual(W.paybackRange(200000, 300000, 4000, 5000).valid, false);

// --- no NaN / Infinity escapes the whole surface ---------------------------
function finiteDeep(v) {
  if (typeof v === 'number') return Number.isFinite(v);
  if (Array.isArray(v)) return v.every(finiteDeep);
  if (v && typeof v === 'object') return Object.keys(v).every(k => finiteDeep(v[k]));
  return true;
}
assert.strictEqual(finiteDeep(genWinter), true);
assert.strictEqual(finiteDeep(rec), true);
assert.strictEqual(finiteDeep(sch), true);
assert.strictEqual(finiteDeep(bat), true);
assert.strictEqual(finiteDeep(pr), true);

console.log('winter-solar ok');
