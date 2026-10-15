/* ProChuno winter solar calculations (pure).
 *
 * One source of truth for the winter solar guide pages, the three-part
 * calculator and the compact home generation widget. No DOM, no network and
 * no dependencies: the same file is required by Node in
 * src/winter-solar.check.js and loaded as a plain script in the browser.
 *
 * Honesty rules baked in here:
 *  - The PVGIS numbers are the exact stored JRC PVGIS 5.3 responses for
 *    1 kWp and 14% model system losses; output scales linearly by user kWp.
 *  - Additional soiling is a user assumption applied on top of that baseline.
 *    It is never an observed local smog figure.
 *  - A battery never creates energy: nominal capacity is usable / (DoD x eff).
 *  - Missing inputs return null/valid:false; an empty string is not zero.
 *  - Results are finite; NaN and Infinity never leave this module.
 */
(function (root) {
  'use strict';

  // Jan, Nov and Dec are the winter comparison months used by the spec.
  var WINTER_MONTHS = [11, 12, 1];
  var DAY_SLOTS = Array.from({length:10}, function(_,i) { var mins=600+i*30; function time(m){return Math.floor(m/60)+':'+(m%60?'30':'00');} return time(mins)+'–'+time(mins+30); });
  var HEAT_FACTOR = 0.001163;        // kWh to raise one litre by one degree C
  var LITERS_PER_PERSON = 40;        // labelled illustrative assumption
  var DEFAULT_APPLIANCES = [
    { key: 'ac', name: 'Air conditioner', watts: 1100, hours: 0 },
    { key: 'geyser', name: 'Storage geyser', watts: 2000, hours: 0 },
    { key: 'induction', name: 'Induction cooker', watts: 1500, hours: 0 },
    { key: 'heater', name: 'Room heater', watts: 1200, hours: 0 }
  ];
  var MONTH_NAMES = { 1: 'January', 2: 'February', 3: 'March', 4: 'April', 5: 'May', 6: 'June',
    7: 'July', 8: 'August', 9: 'September', 10: 'October', 11: 'November', 12: 'December' };

  function toNumber(v) {
    if (v === null || v === undefined) return null;
    if (typeof v === 'string') {
      if (v.trim() === '') return null;         // empty string is not zero
      var s = Number(v);
      return Number.isFinite(s) ? s : null;
    }
    if (typeof v === 'number') return Number.isFinite(v) ? v : null;
    return null;
  }

  function inRange(n, lo, hi) {
    var x = toNumber(n);
    return x !== null && x >= lo && x <= hi;
  }

  function isFraction(n) {
    var x = toNumber(n);
    return x !== null && x > 0 && x <= 1;
  }

  function round(x, dp) {
    var n = toNumber(x);
    if (n === null) return null;
    var f = Math.pow(10, dp == null ? 2 : dp);
    return Math.round((n + Number.EPSILON) * f) / f;
  }

  function findSeries(pvgis, city, tilt) {
    if (!pvgis || !pvgis.cities || !pvgis.cities[city]) return null;
    var entry = pvgis.cities[city];
    if (tilt !== 'standard' && tilt !== 'winter') return null;
    var series = entry[tilt];
    if (!series || !Array.isArray(series.months)) return null;
    return series;
  }

  // Modeled PVGIS output for one city/tilt, scaled linearly by kWp.
  // monthNums defaults to the winter window [Nov, Dec, Jan].
  function generation(pvgis, city, tilt, kwp, monthNums) {
    var monthsWanted = Array.isArray(monthNums) && monthNums.length ? monthNums : WINTER_MONTHS;
    var out = { found: false, city: city, tilt: tilt, kwp: toNumber(kwp),
      months: [], totalKwh: null, totalKwhDay: null };
    var k = toNumber(kwp);
    if (k === null || k <= 0 || k > 1000) return out;
    var series = findSeries(pvgis, city, tilt);
    if (!series) return out;
    var byMonth = {};
    series.months.forEach(function (m) { byMonth[m.month] = m; });
    var total = 0, any = false;
    for (var i = 0; i < monthsWanted.length; i++) {
      var m = byMonth[monthsWanted[i]];
      if (!m) continue;
      var kwh = m.E_m * k;
      var kwhDay = m.E_d * k;
      if (!Number.isFinite(kwh) || !Number.isFinite(kwhDay)) return out;
      out.months.push({ month: m.month, E_m: m.E_m, E_d: m.E_d, kwh: kwh, kwhDay: kwhDay });
      total += kwh;
      any = true;
    }
    if (!any || !Number.isFinite(total)) return out;
    out.found = true;
    out.totalKwh = total;
    out.totalKwhDay = out.months.reduce(function (s, m) { return s + m.kwhDay; }, 0);
    if (!Number.isFinite(out.totalKwhDay)) return { found: false, city: city, tilt: tilt, kwp: k, months: [], totalKwh: null, totalKwhDay: null };
    out.requestUrl = series.request_url || '';
    out.slope = series.slope;
    return out;
  }

  function soilLoss(baselineKwh, pct) {
    var k = toNumber(baselineKwh);
    var p = toNumber(pct);
    if (k === null || k < 0 || p === null || p < 0 || p > 100) return null;
    var loss = k * p / 100;
    return Number.isFinite(loss) ? { kwh: loss, pct: p, baselineKwh: k } : null;
  }

  function money(kwh, rate) {
    var k = toNumber(kwh);
    var r = toNumber(rate);
    if (k === null || k < 0 || r === null || r < 0) return null;
    var result = k * r;
    return Number.isFinite(result) ? result : null;
  }

  // Cleaning-only, tilt-only and combined deltas for the winter window.
  // The "dirty scenario" is the standard tilt with the user's soiling percent,
  // which is the honest status quo; the winter tilt is an illustrative geometry
  // comparison, not an optimum. A negative tilt delta is kept negative.
  function recovery(pvgis, city, kwp, soilPct, monthNums) {
    var p = toNumber(soilPct);
    if (p === null || p < 0 || p > 100) return null;
    var wc = generation(pvgis, city, 'winter', kwp, monthNums);
    var sc = generation(pvgis, city, 'standard', kwp, monthNums);
    if (!wc.found || !sc.found) return null;
    var winterClean = wc.totalKwh;
    var standardClean = sc.totalKwh;
    var winterDirty = winterClean * (1 - p / 100);
    var standardDirty = standardClean * (1 - p / 100);
    var result = {
      city: city, kwp: toNumber(kwp), soilPct: p,
      winterClean: winterClean,
      standardClean: standardClean,
      winterDirty: winterDirty,
      standardDirty: standardDirty,
      cleaningOnly: winterClean - winterDirty,
      tiltOnly: winterClean - standardClean,
      combined: winterClean - standardDirty
    };
    return Object.keys(result).every(function (key) { return typeof result[key] !== 'number' || Number.isFinite(result[key]); }) ? result : null;
  }

  function dailyHeatingKwh(appliances) {
    if (!Array.isArray(appliances)) return null;
    var sum = 0;
    for (var i = 0; i < appliances.length; i++) {
      var a = appliances[i] || {};
      var w = toNumber(a.watts);
      var h = toNumber(a.hours);
      if (w === null || w < 0 || h === null || h < 0) return null;
      sum += w * h;
      if (!Number.isFinite(sum)) return null;
    }
    return sum / 1000;
  }

  // User-entered measured window energy, or an explicit user fraction of the
  // modeled daily energy. There is no third automatic answer.
  function windowGeneration(opts) {
    opts = opts || {};
    if (opts.mode === 'measured') {
      var m = toNumber(opts.measuredKwh);
      return (m === null || m < 0) ? null : m;
    }
    if (opts.mode === 'fraction') {
      var f = toNumber(opts.fraction);
      var d = toNumber(opts.modeledKwh);
      if (f === null || f <= 0 || f > 100 || d === null || d < 0) return null;
      var energy = d * f / 100;
      return Number.isFinite(energy) ? energy : null;
    }
    return null;
  }

  // Pack each requested hour into the five 10:00-15:00 slots without exceeding
  // the inverter kW cap. This is a feasibility allocation of the user's own
  // hours, not a promise of hourly PVGIS power.
  function buildSchedule(appliances, inverterKw, backgroundWatts) {
    var cap=toNumber(inverterKw), bg=toNumber(backgroundWatts == null ? 0 : backgroundWatts);
    var slots=DAY_SLOTS.map(function(label){return {label:label,load:bg/1000,items:[]};});
    var placed=[], reasons=[];
    if(!Array.isArray(appliances)||cap===null||cap<=0||bg===null||bg<0||bg/1000>cap)
      return {slots:slots,placed:placed,feasible:false,reasons:[{name:'Background/inverter',reason:'input'}]};
    appliances.forEach(function(a,index){
      var w=toNumber(a.watts),h=toNumber(a.hours),key=String(index);
      if(w===null||w<0||h===null||h<0||h>5||!Number.isInteger(h*2)){
        reasons.push({name:a.name,reason:'hours/input'});placed.push({name:a.name,requested:h,placed:0});return;
      }
      var needed=h*2,done=0;
      // Balance a sample allocation across distinct half-hour slots. This is
      // an inverter-cap check, not an optimized hourly solar forecast.
      slots.slice().sort(function(a,b){return a.load-b.load;}).forEach(function(slot){
        if(done<needed && slot.load+w/1000<=cap+1e-9){
          slot.load+=w/1000;slot.items.push({key:key,name:a.name,watts:w,hours:0.5});done++;
        }
      });
      placed.push({name:a.name,requested:h,placed:done/2});
      if(done<needed) reasons.push({name:a.name,reason:'cap'});
    });
    return {slots:slots,placed:placed,feasible:reasons.length===0,reasons:reasons};
  }

  function batteryNominal(opts) {
    opts = opts || {};
    var w = toNumber(opts.eveningWatts);
    var h = toNumber(opts.hours);
    var dod = toNumber(opts.dod);
    var eff = toNumber(opts.efficiency);
    var errors = [];
    if (w === null || w < 0) errors.push('eveningWatts');
    if (h === null || h < 0) errors.push('hours');
    if (!isFraction(dod)) errors.push('dod');
    if (!isFraction(eff)) errors.push('efficiency');
    var usable = (w === null || h === null) ? null : w * h / 1000;
    if (usable !== null && !Number.isFinite(usable)) errors.push('usableKwh');
    var nominal = (usable === null || errors.length) ? null : usable / (dod * eff);
    if (nominal !== null && !Number.isFinite(nominal)) { errors.push('nominalKwh'); nominal = null; }
    if (errors.length) usable = null;
    return { valid: errors.length === 0, usableKwh: usable, nominalKwh: nominal, errors: errors };
  }

  function netMonthlySaving(opts) {
    opts = opts || {};
    var lpg = toNumber(opts.avoidedLpg);
    var grid = toNumber(opts.incrementalGridCost);
    var self = toNumber(opts.selfConsumedKwh);
    var credit = toNumber(opts.exportCredit);
    if (lpg === null || lpg < 0 || grid === null || grid < 0 ||
        self === null || self < 0 || credit === null || credit < 0) return null;
    var saving = lpg - grid - self * credit;
    return Number.isFinite(saving) ? saving : null;
  }

  function hotWaterDemand(persons, litersPerPerson) {
    var p = toNumber(persons);
    var l = toNumber(litersPerPerson);
    if (p === null || p <= 0 || l === null || l <= 0) return null;
    var demand = p * l;
    return Number.isFinite(demand) ? demand : null;
  }

  function etcCapacity(demandLiters) {
    var d = toNumber(demandLiters);
    if (d === null || d <= 0) return { valid: false, liters: null, custom: false };
    if (d <= 150) return { valid: true, liters: 150, custom: false };
    if (d <= 200) return { valid: true, liters: 200, custom: false };
    if (d <= 300) return { valid: true, liters: 300, custom: false };
    return { valid: true, liters: null, custom: true };
  }

  function heatKwhPerDay(liters, tempRiseC) {
    var l = toNumber(liters);
    var t = toNumber(tempRiseC);
    if (l === null || l < 0 || t === null || t < 0) return null;
    var heat = l * t * HEAT_FACTOR;
    return Number.isFinite(heat) ? heat : null;
  }

  function annualElectricSaving(heatKwhDay, solarFraction, tariff) {
    var h = toNumber(heatKwhDay);
    var f = toNumber(solarFraction);
    var r = toNumber(tariff);
    if (h === null || h < 0 || f === null || f < 0 || f > 100 || r === null || r < 0) return null;
    var saving = h * 365 * (f / 100) * r;
    return Number.isFinite(saving) ? saving : null;
  }

  function annualLpgSaving(annualLpgSpend, solarFraction) {
    var s = toNumber(annualLpgSpend);
    var f = toNumber(solarFraction);
    if (s === null || s < 0 || f === null || f < 0 || f > 100) return null;
    var saving = s * (f / 100);
    return Number.isFinite(saving) ? saving : null;
  }

  function payback(installedCost, annualSaving, annualMaintenance) {
    var c = toNumber(installedCost);
    var s = toNumber(annualSaving);
    var m = toNumber(annualMaintenance);
    if (c === null || c <= 0 || s === null || s < 0 || m === null || m < 0) return null;
    var denom = s - m;
    if (denom <= 0) return null;
    var years = c / denom;
    return Number.isFinite(years) ? years : null;
  }

  function paybackRange(costLow, costHigh, annualSaving, annualMaintenance) {
    var lo = toNumber(costLow);
    var hi = toNumber(costHigh);
    var s = toNumber(annualSaving);
    var m = toNumber(annualMaintenance);
    var bad = { valid: false, low: null, high: null };
    if (lo === null || hi === null || lo <= 0 || hi <= 0 || lo > hi) return bad;
    if (s === null || s < 0 || m === null || m < 0) return bad;
    var denom = s - m;
    if (denom <= 0) return bad;
    var low = lo / denom, high = hi / denom;
    return Number.isFinite(low) && Number.isFinite(high) ? { valid: true, low: low, high: high } : bad;
  }

  var api = {
    WINTER_MONTHS: WINTER_MONTHS,
    DAY_SLOTS: DAY_SLOTS,
    HEAT_FACTOR: HEAT_FACTOR,
    LITERS_PER_PERSON: LITERS_PER_PERSON,
    DEFAULT_APPLIANCES: DEFAULT_APPLIANCES,
    MONTH_NAMES: MONTH_NAMES,
    toNumber: toNumber,
    inRange: inRange,
    isFraction: isFraction,
    round: round,
    generation: generation,
    soilLoss: soilLoss,
    money: money,
    recovery: recovery,
    dailyHeatingKwh: dailyHeatingKwh,
    windowGeneration: windowGeneration,
    buildSchedule: buildSchedule,
    batteryNominal: batteryNominal,
    netMonthlySaving: netMonthlySaving,
    hotWaterDemand: hotWaterDemand,
    etcCapacity: etcCapacity,
    heatKwhPerDay: heatKwhPerDay,
    annualElectricSaving: annualElectricSaving,
    annualLpgSaving: annualLpgSaving,
    payback: payback,
    paybackRange: paybackRange
  };

  root.ProChunoWinter = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
