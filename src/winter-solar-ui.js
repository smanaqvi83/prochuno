/* ProChuno winter solar UI.
 *
 * Progressive enhancement only: the guide tables, FAQs and every form field
 * are already in the static HTML. This file reads the user's own inputs,
 * calls the pure ProChunoWinter helpers and writes results with textContent /
 * createElement. It never uses innerHTML with input values, and it never sends
 * anything automatically: WhatsApp opens only when the visitor clicks.
 *
 * It initialises whichever of these is on the page:
 *   [data-winter-widget]   compact home generation widget
 *   [data-winter-calc]     the three-part calculator
 *   [data-winter-enquiry]  guide-page service request forms
 */
(function () {
  'use strict';
  var W = window.ProChunoWinter;
  if (!W) return;

  function $(id, root) { return root ? root.querySelector('#' + id) : document.getElementById(id); }
  function qsa(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function readJson(id) {
    var el = document.getElementById(id);
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }
  function clear(node) { while (node && node.firstChild) node.removeChild(node.firstChild); }
  function addLine(node, text, cls) {
    var p = document.createElement('p');
    if (cls) p.className = cls;
    p.textContent = text;
    node.appendChild(p);
    return p;
  }
  function addTable(node, caption, headers, rows) {
    var scroll = document.createElement('div');
    scroll.className = 'table-scroll';
    scroll.setAttribute('role', 'region');
    scroll.setAttribute('aria-label', caption);
    scroll.setAttribute('tabindex', '0');
    var table = document.createElement('table');
    table.className = 'winter-table';
    var cap = document.createElement('caption');
    cap.textContent = caption;
    table.appendChild(cap);
    var thead = document.createElement('thead');
    var htr = document.createElement('tr');
    headers.forEach(function (h) {
      var th = document.createElement('th');
      th.setAttribute('scope', 'col');
      th.textContent = h;
      htr.appendChild(th);
    });
    thead.appendChild(htr);
    table.appendChild(thead);
    var tbody = document.createElement('tbody');
    rows.forEach(function (r) {
      var tr = document.createElement('tr');
      r.forEach(function (cell, i) {
        var td = document.createElement(i === 0 ? 'th' : 'td');
        if (i === 0) td.setAttribute('scope', 'row');
        td.textContent = cell;
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    scroll.appendChild(table);
    node.appendChild(scroll);
  }
  function fmt(n, dp) {
    if (n === null || n === undefined || !isFinite(n)) return '\u2014';
    var d = dp == null ? 2 : dp;
    return Number(n).toLocaleString('en', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function addWhatsApp(node, wa, message) {
    var a = document.createElement('a');
    a.className = 'btn wa';
    a.target = '_blank';
    a.rel = 'noopener';
    a.href = 'https://wa.me/' + wa + '?text=' + encodeURIComponent(message);
    a.textContent = 'Ask ProChuno about availability on WhatsApp';
    node.appendChild(a);
  }
  function showErr(err, out, msg) {
    if (err) { err.textContent = msg; err.hidden = false; }
    if (out) out.hidden = true;
  }
  function hideErr(err, out) {
    if (err) { err.hidden = true; err.textContent = ''; }
    if (out) out.hidden = true;
  }
  function val(id, root) { var el = $(id, root); return el ? el.value : ''; }
  function numVal(id, root) { return W.toNumber(val(id, root)); }

  // ------------------------------------------------------------ calculator

  function initCalc() {
    var root = document.querySelector('[data-winter-calc]');
    if (!root) return;
    var data = readJson('winter-calc-data');
    var wa = root.getAttribute('data-wa') || '';
    if (!data) return;

    // Simple buttons + aria-expanded, not a fake ARIA tab widget.
    var tabs = qsa('[data-winter-tab]', root);
    var panels = qsa('[data-winter-panel]', root);
    function activate(key) {
      panels.forEach(function (p) { p.hidden = p.getAttribute('data-winter-panel') !== key; });
      tabs.forEach(function (b) { b.setAttribute('aria-expanded', String(b.getAttribute('data-winter-tab') === key)); });
    }
    tabs.forEach(function (b) {
      b.addEventListener('click', function () { activate(b.getAttribute('data-winter-tab')); });
    });

    function showPanelHash() {
      var h = (location.hash || '').replace(/^#/, '');
      if (h.indexOf('city=') === 0) {
        var c; try { c = decodeURIComponent(h.slice(5)); } catch (_) { return; }
        var sel = $('wc-gen-city', root);
        if (sel) {
          Array.prototype.slice.call(sel.options).forEach(function (o) { if (o.value === c) sel.value = c; });
        }
        activate('generation');
        return;
      }
      if (h === 'water' || h === 'heating' || h === 'generation') activate(h);
    }

    // ---- generation
    var gForm = $('wc-form-generation', root), gOut = $('wc-out-generation', root), gErr = $('wc-err-generation', root);
    if (gForm) {
      gForm.addEventListener('input', function () { hideErr(gErr, gOut); });
      gForm.addEventListener('submit', function (e) {
        e.preventDefault();
        if (typeof gForm.checkValidity === 'function' && !gForm.checkValidity()) {
          showErr(gErr, gOut, 'Check the highlighted fields: city, size, tilt and non-negative percentages.');
          return;
        }
        var c = val('wc-gen-city', root), k = numVal('wc-gen-kwp', root), tilt = val('wc-gen-tilt', root);
        var soil = numVal('wc-gen-soil', root);
        var tariff = numVal('wc-gen-tariff', root);
        var days = numVal('wc-gen-days', root);
        if (k === null || k < 0.1 || k > 1000 || soil === null || soil < 0 || soil > 100 ||
            (tariff !== null && tariff < 0) || (days !== null && days < 0)) {
          showErr(gErr, gOut, 'Enter a size from 0.1 to 1000 kWp and non-negative assumptions.');
          return;
        }
        var gen = W.generation(data, c, tilt, k, W.WINTER_MONTHS);
        var rec = W.recovery(data, c, k, soil);
        if (!gen.found || !rec) { showErr(gErr, gOut, 'That city is not one of the seven modeled cities.'); return; }
        if (gErr) gErr.hidden = true;
        var rows = gen.months.map(function (m) {
          var loss = m.kwh * soil / 100;
          return [W.MONTH_NAMES[m.month], fmt(m.kwhDay, 1), fmt(m.kwh, 0), fmt(loss,1), tariff === null ? 'Not entered' : fmt(loss*tariff,0), fmt(m.kwhDay*soil/100,1)];
        });
        rows.push(['Nov\u2013Jan total', '—', fmt(gen.totalKwh, 0),fmt(gen.totalKwh*soil/100,1),tariff===null?'Not entered':fmt(gen.totalKwh*soil/100*tariff,0),'—']);
        clear(gOut);
        addLine(gOut, c + ': ' + fmt(k, 1) + ' kWp, ' + (tilt === 'winter' ? 'winter' : 'standard') + ' tilt', 'winter-result-title');
        addTable(gOut, 'Modeled PVGIS output and additional soiling scenario', ['Month', 'Average kWh/day', 'kWh/month','Soiling loss (kWh)','Assumed PKR loss','Cleaning recovery (kWh/day)'], rows);
        var dirty = W.soilLoss(gen.totalKwh, soil);
        addLine(gOut, 'Additional soiling of ' + fmt(soil, 0) + '% (an assumption, not a city average): ' +
          fmt(dirty.kwh, 1) + ' kWh over Nov\u2013Jan.');
        addLine(gOut, 'Cleaning-only recovery at your selected tilt: ' + fmt(dirty.kwh, 1) + ' kWh. ' +
          'Tilt-only difference: ' + fmt(rec.tiltOnly, 1) + ' kWh. ' +
          'Cleaning + winter tilt against your selected dirty array: ' + fmt(rec.winterClean-gen.totalKwh+dirty.kwh, 1) + ' kWh. ' +
          'A negative tilt difference is shown as negative.');
        if (days !== null && days >= 0) {
          addLine(gOut, 'Days since last wash: ' + fmt(days, 0) + '. Shown as context only; it does not set a loss percentage.');
        }
        if (tariff !== null && tariff >= 0) {
          addLine(gOut, 'At a marginal tariff of PKR ' + fmt(tariff, 2) + '/kWh, the soiling energy is worth about PKR ' +
            fmt(dirty.kwh * tariff, 0) + ', assuming all recovered energy replaces grid imports. Exported energy has a different value.');
        } else {
          addLine(gOut, 'No tariff entered, so no PKR value is shown. Enter your marginal import tariff for money figures.');
        }
        var q = W.money(gen.totalKwh, tariff);
        addLine(gOut, 'Modeled Nov\u2013Jan generation at your tariff: ' +
          (q === null ? 'unavailable without a tariff.' : 'PKR ' + fmt(q, 0) + ' (identifies the modeled units only).'), 'winter-note');
        addLine(gOut, 'PVGIS is a long-term model, not a winter forecast or a smog measurement. Source: stored JRC PVGIS 5.3 ERA5 responses.', 'winter-source');
        if (wa) addWhatsApp(gOut, wa, 'Assalam o Alaikum, winter generation result. City: ' + c + '. Size: ' +
          fmt(k, 1) + ' kWp. Tilt: ' + tilt + '. Soiling assumption: ' + fmt(soil, 0) +
          '%. Modeled Nov\u2013Jan: ' + fmt(gen.totalKwh, 0) + ' kWh. Is any qualified panel-cleaning or tilt-assessment provider available?');
        gOut.hidden = false;
      });
    }

    // ---- heating
    var hForm = $('wc-form-heating', root), hOut = $('wc-out-heating', root), hErr = $('wc-err-heating', root);
    if (hForm) {
      hForm.addEventListener('input', function () { hideErr(hErr, hOut); });
      hForm.addEventListener('submit', function (e) {
        e.preventDefault();
        if (typeof hForm.checkValidity === 'function' && !hForm.checkValidity()) {
          showErr(hErr, hOut, 'Check the highlighted fields. Watts and hours must be 0 or more, and hours cannot exceed 5.');
          return;
        }
        var apps = [
          { name: 'Air conditioner', watts: numVal('wc-h-ac-w', root), hours: numVal('wc-h-ac-h', root) },
          { name: 'Storage geyser', watts: numVal('wc-h-geyser-w', root), hours: numVal('wc-h-geyser-h', root) },
          { name: 'Induction cooker', watts: numVal('wc-h-induction-w', root), hours: numVal('wc-h-induction-h', root) },
          { name: 'Room heater', watts: numVal('wc-h-heater-w', root), hours: numVal('wc-h-heater-h', root) }
        ];
        var bg = numVal('wc-h-bg', root), inv = numVal('wc-h-inv', root);
        var heating = W.dailyHeatingKwh(apps);
        var bgWatts=numVal('wc-h-bg-w',root);
        if(bgWatts===null||bgWatts<0){showErr(hErr,hOut,'Enter non-negative background watts.');return;}
        if(bg!==null) bg += bgWatts*5/1000;
        if (heating === null || inv === null || inv <= 0 || bg === null || bg < 0) {
          showErr(hErr, hOut, 'Enter non-negative watts and hours, a background energy of 0 or more, and an inverter limit above 0.');
          return;
        }
        // Additional energy has no hourly profile. Allocate it evenly over
        // the five-hour window for the inverter check, and label that choice.
        var extraKwh = numVal('wc-h-bg', root);
        var scheduleBgWatts = bgWatts + extraKwh * 1000 / 5;
        if (!Number.isFinite(bg) || !Number.isFinite(scheduleBgWatts)) {
          showErr(hErr, hOut, 'Background load is too large to calculate.'); return;
        }
        var sch = W.buildSchedule(apps, inv, scheduleBgWatts);
        if (hErr) hErr.hidden = true;
        clear(hOut);
        addLine(hOut, 'Requested heating: ' + fmt(heating, 2) + ' kWh/day, plus ' + fmt(bg, 1) +
          ' kWh background = ' + fmt(heating + bg, 2) + ' kWh/day.', 'winter-result-title');
        var rows = sch.slots.map(function (s) {
          var items = s.items.map(function (it) { return it.name; }).join(', ') || '\u2014';
          return [s.label, fmt(s.load, 2), items];
        });
        addTable(hOut, 'Sample half-hour allocation across 10:00\u201315:00, including continuous watts and additional energy spread evenly over five hours', ['Slot', 'Concurrent load (kW)', 'Appliances'], rows);
        if (sch.feasible) {
          addLine(hOut, 'These hours fit within the inverter limit if additional background energy is spread evenly over five hours. This is a sample allocation, not a promise of hourly PV power.');
        } else {
          sch.reasons.forEach(function (r) {
            addLine(hOut, r.reason === 'hours'
              ? r.name + ': more than five hours cannot fit in the 10:00\u201315:00 window.'
              : r.name + ': the sample allocation could not place all requested hours within the inverter limit. Review the watts, hours and background load.',
              'winter-warn');
          });
        }
        var mode = val('wc-h-genmode', root);
        var modeled = W.generation(data, val('wc-gen-city', root), 'winter',
          numVal('wc-gen-kwp', root), W.WINTER_MONTHS);
        var modeledDaily = modeled.found ? (modeled.totalKwh / 92) : null;
        var winKwh = W.windowGeneration({
          mode: mode,
          measuredKwh: numVal('wc-h-measured', root),
          fraction: numVal('wc-h-fraction', root),
          modeledKwh: modeledDaily
        });
        addLine(hOut, 'Generation in the 10:00\u201315:00 window: ' +
          (winKwh === null ? 'unavailable. Enter your measured energy, or an explicit fraction with a modeled daily value.'
            : fmt(winKwh, 2) + ' kWh/day'));
        if(winKwh!==null) addLine(hOut, winKwh>=heating+bg
          ? 'This assumed window energy covers your daily energy, with '+fmt(winKwh-heating-bg,2)+' kWh surplus. '+(sch.feasible?'Hourly solar power can still be insufficient.':'The sample inverter schedule does not fit all loads.')
          : 'Daily energy shortfall: '+fmt(heating+bg-winKwh,2)+' kWh. Grid or previously charged storage would be required.');
        var bat = W.batteryNominal({
          eveningWatts: numVal('wc-h-evening-w', root),
          hours: numVal('wc-h-evening-h', root),
          dod: numVal('wc-h-dod', root),
          efficiency: numVal('wc-h-eff', root)
        });
        if (bat.valid) {
          addLine(hOut, 'Evening usable energy: ' + fmt(bat.usableKwh, 2) + ' kWh. ' +
            'Nominal battery needed at your entered depth of discharge and efficiency: ' + fmt(bat.nominalKwh, 2) +
            ' kWh. A battery shifts energy; it does not create it.');
        } else {
          addLine(hOut, 'Battery sizing unavailable: enter evening watts, hours, and a depth of discharge and efficiency above 0 and not more than 1.');
        }
        var saving = W.netMonthlySaving({
          avoidedLpg: numVal('wc-h-lpg', root),
          incrementalGridCost: numVal('wc-h-grid', root),
          selfConsumedKwh: numVal('wc-h-self', root),
          exportCredit: numVal('wc-h-credit', root)
        });
        addLine(hOut, 'Net monthly saving (entered avoided LPG minus incremental grid cost and the export credit given up): ' +
          (saving === null ? 'unavailable until all four money fields are entered.' : 'PKR ' + fmt(saving, 0) +
            '. This is a comparison of your own scenario, not a categorical optimum.'));
        addLine(hOut, val('wc-h-type',root)==='hybrid' ? 'Hybrid backup requires a compatible inverter, charged battery and sufficient discharge power; capacity alone is not a guarantee.' : 'Your grid-tied inverter stops during an outage; daytime sunshine does not provide outage backup.', 'winter-note');
        addLine(hOut, 'NEPRA rules differ by agreement and date. Check the official legal page.', 'winter-source');
        if (wa) addWhatsApp(hOut, wa, 'Assalam o Alaikum, is a winter heating or battery specialist available? City: '+val('wc-gen-city',root)+'. Solar: '+val('wc-gen-kwp',root)+' kWp. Daily heating: ' +
          fmt(heating, 2) + ' kWh plus ' + fmt(bg, 1) + ' kWh background. Inverter limit: ' + fmt(inv, 1) +
          ' kW. Sample schedule fits: ' + (sch.feasible ? 'yes' : 'no') + '. Window energy: '+fmt(winKwh,2)+' kWh/day. Nominal battery: '+fmt(bat.nominalKwh,2)+' kWh.');
        hOut.hidden = false;
      });
    }

    // ---- water
    var wForm = $('wc-form-water', root), wOut = $('wc-out-water', root), wErr = $('wc-err-water', root);
    if (wForm) {
      wForm.addEventListener('input', function () { hideErr(wErr, wOut); });
      wForm.addEventListener('submit', function (e) {
        e.preventDefault();
        if (typeof wForm.checkValidity === 'function' && !wForm.checkValidity()) {
          showErr(wErr, wOut, 'Check the highlighted fields: people, litres, temperature rise and contribution must be in range.');
          return;
        }
        var people = numVal('wc-w-people', root), liters = numVal('wc-w-liters', root);
        var rise = numVal('wc-w-rise', root), frac = numVal('wc-w-frac', root);
        var tariff = numVal('wc-w-tariff', root), lpg = numVal('wc-w-lpg', root);
        var demand = W.hotWaterDemand(people, liters);
        var heat = W.heatKwhPerDay(demand, rise);
        if (demand === null || heat === null || (frac !== null && (frac < 0 || frac > 100))) {
          showErr(wErr, wOut, 'Enter people and litres above 0, a temperature rise of 0 or more, and a contribution between 0 and 100%.');
          return;
        }
        if (wErr) wErr.hidden = true;
        var cap = W.etcCapacity(demand);
        clear(wOut);
        addLine(wOut, 'Daily hot-water demand: ' + fmt(demand, 0) + ' litres/day', 'winter-result-title');
        addLine(wOut, 'Tank: ' + (cap.custom
          ? 'above 300 litres \u2014 ask for a custom design rather than a larger standard tank.'
          : 'the ' + cap.liters + ' litre standard model fits this demand.'));
        addLine(wOut, 'Heat needed: ' + fmt(heat, 2) + ' kWh/day at a ' + fmt(rise, 0) + '\u00b0C temperature rise.');
        var bath = numVal('wc-w-baths', root);
        if (bath !== null && bath > 1) {
          addLine(wOut, bath + ' bathrooms can create simultaneous demand that one collector and tank cannot serve at temperature.');
        }
        var freeze = $('wc-w-freeze', root);
        addLine(wOut, freeze && freeze.checked
          ? 'You confirmed freeze protection and backup have been checked.'
          : 'Check freeze protection and a backup element for your area; solar thermal cannot be relied on through every cloudy or freezing spell.', 'winter-warn');
        var elec = W.annualElectricSaving(heat, frac, tariff);
        var lpgSave = W.annualLpgSaving(lpg, frac);
        addLine(wOut, 'Annual electricity saving: ' + (elec === null ? 'enter a tariff to calculate.' : 'PKR ' + fmt(elec, 0) + '.'));
        addLine(wOut, 'Annual LPG avoided expense: ' + (lpgSave === null ? 'enter annual LPG spend to calculate.' : 'PKR ' + fmt(lpgSave, 0) + '.'));
        var fuel=val('wc-w-fuel',root), saving=fuel==='lpg'?lpgSave:elec;
        var low=numVal('wc-w-costlo',root), high=numVal('wc-w-costhi',root);
        if(high!==null&&(low===null||high<low||high<=0)){showErr(wErr,wOut,'High quote must be positive and at least the low quote.');return;}
        var pr = W.paybackRange(low, high, saving, numVal('wc-w-maint', root));
        if (pr.valid) {
          addLine(wOut, 'Payback range from your quotes: ' + fmt(pr.low, 1) + ' to ' + fmt(pr.high, 1) +
            ' years, using your '+fuel+' saving and maintenance figure.');
        } else {
          var single = high===null ? W.payback(low, saving, numVal('wc-w-maint', root)) : null;
          addLine(wOut, single === null
            ? 'Payback unavailable: it needs a valid installed cost and an annual saving that is more than annual maintenance.'
            : 'Payback from the single entered cost: ' + fmt(single, 1) + ' years.');
        }
        addLine(wOut, 'Never base a year-round payback on winter radiation alone; the annual contribution figure is yours to enter and check.', 'winter-note');
        if (wa) addWhatsApp(wOut, wa, 'Assalam o Alaikum, is a solar water-heater supplier available for sizing or a quote? City: '+val('wc-gen-city',root)+'. Solar: '+val('wc-gen-kwp',root)+' kWp. Fuel: '+fuel+'. People: ' + fmt(people, 0) +
          '. Demand: ' + fmt(demand, 0) + ' L/day. Heat: ' + fmt(heat, 2) + ' kWh/day. Tank: ' +
          (cap.custom ? 'custom above 300 L' : cap.liters + ' L') + '. Annual solar contribution assumption: ' + fmt(frac, 0) + '%. Payback range: '+(pr.valid?fmt(pr.low,1)+'–'+fmt(pr.high,1)+' years':'not available as a range')+'.');
        wOut.hidden = false;
      });
    }

    activate('generation');
    ['wc-gen-city','wc-gen-kwp'].forEach(function(id){var el=$(id,root);if(el) ['input','change'].forEach(function(type){el.addEventListener(type,function(){[gOut,hOut,wOut].forEach(function(o){if(o)o.hidden=true;});});});});
    [gForm,hForm,wForm].forEach(function(f){if(f) f.addEventListener('change',function(){[gOut,hOut,wOut].forEach(function(o){if(o)o.hidden=true;});});});
    showPanelHash();
    window.addEventListener('hashchange', showPanelHash);
  }

  // ---------------------------------------------------------- enquiry forms

  function initEnquiry() {
    qsa('[data-winter-enquiry]').forEach(function (root) {
      var wa = root.getAttribute('data-wa') || '';
      var err = $('we-err', root);
      if(location.hash.indexOf('#city=')===0){try{$('we-city',root).value=decodeURIComponent(location.hash.slice(6));}catch(_){}}
      root.addEventListener('submit',function(e){e.preventDefault();});
      var section = root.closest ? root.closest('section') : null;
      function open(request) {
        var city = val('we-city', root).trim();
        var size = W.toNumber(val('we-size', root));
        var sizeRaw = val('we-size', root);
        if (sizeRaw.trim() !== '' && (size === null || size < 0)) {
          if (err) { err.textContent = 'Enter a system size of 0 or more, or leave it blank.'; err.hidden = false; }
          return;
        }
        if (err) err.hidden = true;
        var msg = 'Assalam o Alaikum, I used ProChuno. Request: ' + request + '. ' +
          'City: ' + (city || 'not provided, please ask') + '. ' +
          'System size: ' + (sizeRaw.trim() !== '' ? fmt(size, 1) + ' kW' : 'not provided, please ask') + '.';
        window.open('https://wa.me/' + wa + '?text=' + encodeURIComponent(msg), '_blank', 'noopener');
      }
      qsa('[data-winter-ask]', section || document).forEach(function (b) {
        b.addEventListener('click', function () { open(b.getAttribute('data-winter-message') || b.getAttribute('data-winter-ask') || 'Winter solar'); });
      });
      var go = $('we-go', root);
      if (go) go.addEventListener('click', function () { open(root.getAttribute('data-request') || 'Winter solar'); });
    });
  }

  function init() {
    initCalc();
    initEnquiry();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
