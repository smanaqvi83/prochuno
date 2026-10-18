/* ProChuno solar quote comparison worksheet.
   This script makes no network calls and uses no storage, cookies or analytics
   events. Quote inputs stay in this browser tab. */
(function () {
  'use strict';

  var form = document.getElementById('quote-form');
  if (!form) return;

  var result = document.getElementById('q-result');
  var status = document.getElementById('q-status');
  var error = document.getElementById('q-error');
  var like = document.getElementById('q-likeforlike');
  var headRow = document.getElementById('q-head-row');
  var tableBody = document.getElementById('q-rows');
  var compareButton = document.getElementById('q-compare');
  var printButton = document.getElementById('q-print');
  var clearButton = document.getElementById('q-clear');

  var SCOPE = [
    ['panels', 'Solar panels'],
    ['inverter', 'Inverter'],
    ['battery', 'Battery, or a stated no-battery design'],
    ['mounting', 'Mounting structure'],
    ['wiring', 'Wiring and cabling'],
    ['protection', 'Protection (breakers, earthing, surge)'],
    ['labor', 'Installation labor']
  ];
  var PAPERWORK = {
    '': 'Not stated',
    included: 'Included in the quote',
    extra: 'Listed as extra cost',
    customer: 'Customer handles it'
  };
  var TAXES = {
    '': 'Not stated',
    included: 'Included in the quote',
    extra: 'Listed as extra cost'
  };
  var money = new Intl.NumberFormat('en-PK', { maximumFractionDigits: 0 });
  var decimal = new Intl.NumberFormat('en-PK', { maximumFractionDigits: 2 });

  function text(q, name) {
    var el = q.querySelector('[data-field="' + name + '"]');
    return el ? String(el.value || '').trim() : '';
  }

  function parseNumber(raw) {
    if (raw === '') return null;
    var n = Number(String(raw).replace(/,/g, ''));
    return isFinite(n) ? n : null;
  }

  function positive(raw) {
    var n = parseNumber(raw);
    return n !== null && n > 0 ? n : null;
  }

  function nonNegative(raw) {
    var n = parseNumber(raw);
    return n !== null && n >= 0 ? n : null;
  }

  function readQuote(element, index) {
    var scopes = {};
    var boxes = element.querySelectorAll('[data-scope]');
    for (var i = 0; i < boxes.length; i++) {
      scopes[boxes[i].getAttribute('data-scope')] = boxes[i].checked;
    }
    var batteryRaw = text(element, 'battery');
    return {
      index: index,
      label: text(element, 'label'),
      totalRaw: text(element, 'total'),
      kwpRaw: text(element, 'kwp'),
      total: positive(text(element, 'total')),
      kwp: positive(text(element, 'kwp')),
      panelModel: text(element, 'panelModel'),
      inverter: text(element, 'inverter'),
      batteryRaw: batteryRaw,
      battery: nonNegative(batteryRaw),
      panelWarrantyRaw: text(element, 'panelWarranty'),
      inverterWarrantyRaw: text(element, 'inverterWarranty'),
      batteryWarrantyRaw: text(element, 'batteryWarranty'),
      workmanshipWarrantyRaw: text(element, 'workmanshipWarranty'),
      panelWarranty: nonNegative(text(element, 'panelWarranty')),
      inverterWarranty: nonNegative(text(element, 'inverterWarranty')),
      batteryWarranty: nonNegative(text(element, 'batteryWarranty')),
      workmanshipWarranty: nonNegative(text(element, 'workmanshipWarranty')),
      warrantyTerms: text(element, 'warrantyTerms'),
      paperwork: text(element, 'paperwork'),
      taxes: text(element, 'taxes'),
      exclusions: text(element, 'exclusions'),
      scopes: scopes
    };
  }

  function hasAny(element) {
    var i;
    var fields = element.querySelectorAll('[data-field]');
    for (i = 0; i < fields.length; i++) {
      if (String(fields[i].value || '').trim() !== '') return true;
    }
    var boxes = element.querySelectorAll('[data-scope]');
    for (i = 0; i < boxes.length; i++) {
      if (boxes[i].checked) return true;
    }
    return false;
  }

  function enteredQuotes() {
    var elements = form.querySelectorAll('.q-quote');
    var quotes = [];
    for (var i = 0; i < elements.length; i++) {
      if (hasAny(elements[i])) quotes.push(readQuote(elements[i], i));
    }
    return quotes;
  }

  function totalText(q) {
    if (q.total !== null) return 'PKR ' + money.format(q.total);
    return q.totalRaw === '' ? 'Not stated' : 'Not a positive number';
  }

  function kwpText(q) {
    if (q.kwp !== null) return decimal.format(q.kwp) + ' kWp';
    return q.kwpRaw === '' ? 'Not stated' : 'Not a positive number';
  }

  function batteryText(q) {
    if (q.battery === null) return q.batteryRaw === '' ? 'Not stated' : 'Not a valid number';
    if (q.battery === 0) {
      return q.scopes.battery
        ? '0 kWh (stated no battery)'
        : '0 kWh entered (no-battery design not recorded)';
    }
    return decimal.format(q.battery) + ' kWh usable';
  }

  function warrantyText(raw, value) {
    if (value === null) return raw === '' ? 'Not stated' : 'Not a valid number';
    return decimal.format(value) + (value === 1 ? ' year' : ' years');
  }

  function costPerKwp(q) {
    if (q.total === null || q.kwp === null) return null;
    var cost = q.total / q.kwp;
    return isFinite(cost) ? cost : null;
  }

  function gaps(q) {
    var out = [];
    var i;
    if (q.scopes.panels && !q.panelModel) out.push('Panel brand and model not stated');
    if (q.scopes.inverter && !q.inverter) out.push('Inverter brand and model not stated');
    if (q.battery === null && q.scopes.battery) out.push('Battery usable capacity not stated');
    for (i = 0; i < SCOPE.length; i++) {
      var key = SCOPE[i][0];
      var label = SCOPE[i][1];
      if (q.scopes[key]) continue;
      out.push(label + ' not recorded as included');
    }
    if (q.panelWarranty === null) out.push('Panel warranty not stated');
    else if (q.panelWarranty === 0) out.push('Panel warranty entered as 0 years - confirm');
    if (q.inverterWarranty === null) out.push('Inverter warranty not stated');
    else if (q.inverterWarranty === 0) out.push('Inverter warranty entered as 0 years - confirm');
    if (q.battery !== null && q.battery > 0) {
      if (q.batteryWarranty === null) out.push('Battery warranty not stated');
      else if (q.batteryWarranty === 0) out.push('Battery warranty entered as 0 years - confirm');
    }
    if (q.workmanshipWarranty === null) out.push('Workmanship warranty not stated');
    else if (q.workmanshipWarranty === 0) out.push('Workmanship warranty entered as 0 years - confirm');
    if (!q.warrantyTerms) out.push('Warranty terms not stated');
    if (q.paperwork === '') out.push('Paperwork not stated');
    else if (q.paperwork === 'extra') out.push('Paperwork listed as extra cost - confirm the amount');
    else if (q.paperwork === 'customer') out.push('Paperwork left to the customer - confirm who submits it');
    if (q.taxes === '') out.push('Taxes not stated');
    else if (q.taxes === 'extra') out.push('Taxes listed as extra cost - confirm the amount');
    if (!q.exclusions) out.push('Exclusions not stated');
    return out.filter(function (item, index) { return out.indexOf(item) === index; });
  }

  function sameValue(values) {
    if (values.length < 2) return false;
    for (var i = 0; i < values.length; i++) {
      if (values[i] === null || values[i] !== values[0]) return false;
    }
    return true;
  }

  function likeText(quotes) {
    var sizes = quotes.map(function (q) { return q.kwp; });
    var batteries = quotes.map(function (q) { return q.battery; });
    var sizeSame = sameValue(sizes);
    var batterySame = sameValue(batteries);
    var parts = [];
    parts.push(sizeSame
      ? 'the entered system size matches across these quotes (' + decimal.format(sizes[0]) + ' kWp)'
      : 'system size is not the same or not stated for every quote');
    parts.push(batterySame
      ? 'the entered battery usable capacity matches (' + decimal.format(batteries[0]) + ' kWh)'
      : 'battery usable capacity is not the same or not stated for every quote');
    var message = 'Like-for-like check: ' + parts.join('; ') + '.';
    if (sizeSame && batterySame) {
      message += ' Only the entered size and battery capacity match. This does not verify backup loads, inverter configuration or other scope, and it does not confirm that a quote total is present. Check each written quote.';
    } else {
      message += ' Quotes with different entered sizes or battery capacity are not directly comparable.';
    }
    return message;
  }

  function clearNode(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function makeCell(tag, content, scope) {
    var cell = document.createElement(tag);
    if (scope) cell.setAttribute('scope', scope);
    if (content && content.nodeType === 1) cell.appendChild(content);
    else cell.textContent = content;
    return cell;
  }

  function listNode(items) {
    if (!items.length) {
      var empty = document.createElement('span');
      empty.textContent = 'None recorded';
      return empty;
    }
    var list = document.createElement('ul');
    for (var i = 0; i < items.length; i++) {
      var li = document.createElement('li');
      li.textContent = items[i];
      list.appendChild(li);
    }
    return list;
  }

  function addRow(label, values) {
    var row = document.createElement('tr');
    row.appendChild(makeCell('th', label, 'row'));
    for (var i = 0; i < values.length; i++) row.appendChild(makeCell('td', values[i]));
    tableBody.appendChild(row);
  }

  function render(quotes) {
    clearNode(headRow);
    headRow.appendChild(makeCell('th', 'What the quote says', 'col'));
    for (var i = 0; i < quotes.length; i++) {
      var q = quotes[i];
      var header = document.createElement('th');
      header.setAttribute('scope', 'col');
      var name = document.createElement('b');
      name.textContent = 'Quote ' + (q.index + 1);
      header.appendChild(name);
      if (q.label) {
        header.appendChild(document.createElement('br'));
        var label = document.createElement('span');
        label.className = 'q-col-label';
        label.textContent = q.label;
        header.appendChild(label);
      }
      headRow.appendChild(header);
    }

    clearNode(tableBody);
    addRow('Total quote', quotes.map(totalText));
    addRow('System size', quotes.map(kwpText));

    var anyCalculated = quotes.some(function (q) { return costPerKwp(q) !== null; });
    if (anyCalculated) {
      addRow('Cost per kWp (arithmetic only)', quotes.map(function (q) {
        var cost = costPerKwp(q);
        return cost === null
          ? 'Not shown - add a positive total and system size'
          : 'PKR ' + money.format(Math.round(cost)) + ' per kWp';
      }));
      addRow('Gaps to confirm', quotes.map(function (q) {
        if (q.total === null || q.kwp === null) {
          return 'Not shown - add a positive total and system size';
        }
        return listNode(gaps(q));
      }));
    }

    addRow('Panel brand and model', quotes.map(function (q) { return q.panelModel || 'Not stated'; }));
    addRow('Inverter brand and model', quotes.map(function (q) { return q.inverter || 'Not stated'; }));
    addRow('Battery usable capacity', quotes.map(batteryText));
    addRow('Panel warranty', quotes.map(function (q) { return warrantyText(q.panelWarrantyRaw, q.panelWarranty); }));
    addRow('Inverter warranty', quotes.map(function (q) { return warrantyText(q.inverterWarrantyRaw, q.inverterWarranty); }));
    addRow('Battery warranty', quotes.map(function (q) {
      if (q.battery === 0 && q.scopes.battery) return 'Not applicable (stated no battery)';
      return warrantyText(q.batteryWarrantyRaw, q.batteryWarranty);
    }));
    addRow('Workmanship warranty', quotes.map(function (q) { return warrantyText(q.workmanshipWarrantyRaw, q.workmanshipWarranty); }));
    addRow('Warranty terms', quotes.map(function (q) { return q.warrantyTerms || 'Not stated'; }));
    addRow('Scope recorded as included', quotes.map(function (q) {
      var included = [];
      for (var s = 0; s < SCOPE.length; s++) {
        if (q.scopes[SCOPE[s][0]]) included.push(SCOPE[s][1]);
      }
      return listNode(included);
    }));
    addRow('Paperwork', quotes.map(function (q) { return PAPERWORK[q.paperwork] || 'Not stated'; }));
    addRow('Taxes', quotes.map(function (q) { return TAXES[q.taxes] || 'Not stated'; }));
    addRow('Exclusions', quotes.map(function (q) { return q.exclusions || 'Not stated'; }));

    var caption = document.getElementById('q-table-h');
    if (caption) caption.textContent = 'Quote comparison for ' + quotes.length + ' quotes';

    like.textContent = likeText(quotes);
    error.hidden = true;
    result.hidden = false;
    document.body.classList.add('q-has-results');
    var message = 'Comparison updated for ' + quotes.length + ' quotes.';
    if (!anyCalculated) message += ' Add a positive total and system size to a quote to show cost per kWp and gaps to confirm.';
    status.textContent = message;
    result.focus();
  }

  function showError(message) {
    error.hidden = false;
    error.textContent = message;
    result.hidden = true;
    document.body.classList.remove('q-has-results');
    status.textContent = '';
    like.textContent = '';
    error.focus();
  }

  function compare() {
    var quotes = enteredQuotes();
    if (quotes.length < 2) {
      showError('Enter at least two quotes to compare. A quote counts when at least one field or scope box is filled in.');
      return;
    }
    render(quotes);
  }

  compareButton.addEventListener('click', compare);

  form.addEventListener('input', function () {
    if (!result.hidden) status.textContent = 'Inputs changed. Select Compare quotes or Print / save as PDF to update this comparison.';
  });
  form.addEventListener('change', function () {
    if (!result.hidden) status.textContent = 'Inputs changed. Select Compare quotes or Print / save as PDF to update this comparison.';
  });

  form.addEventListener('keydown', function (event) {
    if (event.key !== 'Enter') return;
    var tag = String(event.target.tagName || '').toLowerCase();
    if (tag === 'textarea' || tag === 'button' || tag === 'select') return;
    event.preventDefault();
    compare();
  });

  printButton.addEventListener('click', function () {
    var quotes = enteredQuotes();
    if (quotes.length < 2) {
      showError('Enter at least two quotes before printing a comparison.');
      return;
    }
    render(quotes);
    window.print();
  });

  clearButton.addEventListener('click', function () {
    var fields = form.querySelectorAll('input, select, textarea');
    for (var i = 0; i < fields.length; i++) {
      var field = fields[i];
      if (field.type === 'checkbox' || field.type === 'radio') field.checked = false;
      else if (field.tagName === 'SELECT') field.selectedIndex = 0;
      else field.value = '';
    }
    clearNode(headRow);
    clearNode(tableBody);
    result.hidden = true;
    document.body.classList.remove('q-has-results');
    error.hidden = true;
    error.textContent = '';
    status.textContent = '';
    like.textContent = '';
    var first = form.querySelector('input, select, textarea');
    if (first) first.focus();
  });
})();
