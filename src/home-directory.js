/* ProChuno compact directory (home and city pages).
 *
 * Home server-renders the first 12 recommended cards; city pages render the
 * first 24 (or all of them when a city has 24 or fewer). This script filters
 * and sorts those cards immediately, and lazily fetches the content-hashed
 * payload named by data-src on #installers the first time the visitor filters,
 * sorts or clicks Show more. Cities with all cards already rendered set no
 * data-src and run completely in memory.
 *
 * The matching/sorting/selection helpers below are pure and mirror the
 * existing city-page semantics. They are exported for Node when this file is
 * required by src/home-directory.check.js, and attach to window.ProChunoHome
 * in the browser. No production dependency.
 */
(function (root) {
  'use strict';

  var SHOW_STEP = 12;
  var SEP = ', ';
  // Winter service keys are evidence-gated and stored separately from the
  // company-website service tags, so they must never be matched against svc.
  var WINTER_SERVICES = ['thermal', 'cleaning', 'lithium', 'tilt'];
  function isWinterService(key) { return WINTER_SERVICES.indexOf(key) !== -1; }

  // Same size rules as the existing script: category -> allowed.
  var SIZE_OK = {
    '': function () { return true; },
    '250': function () { return true; },
    '500': function (cat) { return cat !== 'C-3'; },
    'big': function (cat) { return cat === 'C-1'; }
  };

  function parseTerms(q) {
    return String(q == null ? '' : q).toLowerCase().trim().split(/\s+/).filter(Boolean);
  }

  function svcList(svc) {
    if (Array.isArray(svc)) return svc.filter(Boolean);
    return String(svc || '').split(' ').filter(Boolean);
  }

  // Existing rank: current records first, then records with confirmed services.
  function rank(rec) {
    return (rec.status === 'current' ? 0 : 2) + (svcList(rec.svc).length ? 0 : 1);
  }

  function byName(a, b) {
    return String(a.name || '').localeCompare(String(b.name || ''));
  }

  // Multiple words all have to appear anywhere in the record's haystack
  // (name, address, city, certificate, email, phone, coverage area).
  function matches(rec, state) {
    state = state || {};
    var terms = state.terms || parseTerms(state.q);
    if (state.city && rec.city !== state.city) return false;
    if (state.status && rec.status !== state.status) return false;
    if (!SIZE_OK[state.size || ''](rec.cat)) return false;
    if (state.svc && svcList(isWinterService(state.svc) ? rec.wsvc : rec.svc).indexOf(state.svc) === -1) return false;
    if (state.minRating && (rec.rating || 0) < state.minRating) return false;
    var hay = rec.hay || '';
    for (var i = 0; i < terms.length; i++) {
      if (hay.indexOf(terms[i]) === -1) return false;
    }
    return true;
  }

  function comparator(by) {
    if (by === 'az') return byName;
    if (by === 'valid') return function (a, b) {
      return String(b.valid || '').localeCompare(String(a.valid || '')) || byName(a, b);
    };
    if (by === 'rating') return function (a, b) {
      // Stable sort keeps the recommended order for equal ratings, as before.
      return ((b.rating || 0) - (a.rating || 0)) || ((b.reviews || 0) - (a.reviews || 0)) || (rank(a) - rank(b));
    };
    return function (a, b) { return (rank(a) - rank(b)) || byName(a, b); };
  }

  function filterRecords(records, state) {
    return records.filter(function (r) { return matches(r, state); });
  }

  // True when any record in the set carries at least one approved review. The
  // first 12 server-rendered cards may have none while a later record does, so
  // the generator also writes this as data-has-review on the home section.
  function hasReviews(records) {
    return (records || []).some(function (r) { return (r.reviews || 0) > 0; });
  }

  function sortRecords(records, by) {
    return records.slice().sort(comparator(by));
  }

  // Comparison selection, keyed by slug and capped at three.
  function selectSlug(selected, slug, checked) {
    var next = {};
    Object.keys(selected || {}).forEach(function (k) { next[k] = true; });
    if (checked) {
      if (!slug) return next;
      if (!next[slug] && Object.keys(next).length >= 3) return next;
      next[slug] = true;
    } else {
      delete next[slug];
    }
    return next;
  }

  function compareReady(selected) {
    var n = Object.keys(selected || {}).length;
    return n >= 2 && n <= 3;
  }

  function compareDisabled(selected, slug) {
    return !(selected && selected[slug]) && Object.keys(selected || {}).length >= 3;
  }

  // ---------------------------------------------------------------- DOM side

  function recordFromElement(el) {
    var h3 = el.querySelector('h3');
    return {
      slug: el.getAttribute('data-slug') || '',
      name: h3 ? h3.textContent.trim() : '',
      city: el.getAttribute('data-city') || '',
      status: el.getAttribute('data-status') || '',
      cat: el.getAttribute('data-cat') || '',
      valid: el.getAttribute('data-valid') || '',
      rating: parseFloat(el.getAttribute('data-rating') || '0') || 0,
      reviews: parseInt(el.getAttribute('data-reviews') || '0', 10) || 0,
      svc: svcList(el.getAttribute('data-svc') || ''),
      wsvc: svcList(el.getAttribute('data-wsvc') || ''),
      hay: el.getAttribute('data-hay') || '',
      html: el.outerHTML
    };
  }

  function recordFromData(r) {
    r = r || {};
    return {
      slug: r.slug || '',
      name: r.name || '',
      city: r.city || '',
      status: r.status || '',
      cat: r.cat || '',
      valid: r.valid || '',
      rating: typeof r.rating === 'number' ? r.rating : parseFloat(r.rating || '0') || 0,
      reviews: typeof r.reviews === 'number' ? r.reviews : parseInt(r.reviews || '0', 10) || 0,
      svc: svcList(r.svc),
      wsvc: svcList(r.wsvc),
      hay: r.hay || '',
      html: r.html || ''
    };
  }

  function fromHtml(html) {
    var t = document.createElement('template');
    if ('content' in t) {
      t.innerHTML = html;
      return t.content.firstElementChild;
    }
    var d = document.createElement('div');
    d.innerHTML = html;
    return d.firstElementChild;
  }

  function init() {
    var list = document.getElementById('list');
    if (!list) return;
    var section = document.getElementById('installers');
    var countEl = document.getElementById('count');
    var emptyEl = document.getElementById('empty');
    var statusEl = document.getElementById('dir-status');
    var moreBtn = document.getElementById('showmore');
    var q = document.getElementById('q');
    var city = document.getElementById('city');
    var size = document.getElementById('size');
    var svc = document.getElementById('svc');
    var minr = document.getElementById('minrating');
    var note = document.getElementById('svc-note');
    var winterNote = document.getElementById('svc-winter-note');
    var sortSel = document.getElementById('sort');
    var resetBtn = document.getElementById('reset');
    var stBtns = Array.prototype.slice.call(document.querySelectorAll('#status button'));
    var cmpbar = document.getElementById('cmpbar');
    var cmpn = document.getElementById('cmpn');
    var cmpgo = document.getElementById('cmpgo');
    var cmpclear = document.getElementById('cmpclear');
    var cmpclose = document.getElementById('cmpclose');
    var cmpd = document.getElementById('cmpdlg');
    var cmpdbody = document.getElementById('cmpbody');

    var step = parseInt(section && section.getAttribute('data-initial'), 10) || SHOW_STEP;
    var total = parseInt(section && section.getAttribute('data-total'), 10) || 0;
    var dataSrc = section ? section.getAttribute('data-src') || '' : '';
    var fixedCity = section ? section.getAttribute('data-city') || '' : '';
    // Generator-computed: an approved review exists somewhere in the whole set,
    // not only among the seeded cards.
    var sectionHasReview = !!(section && section.getAttribute('data-has-review') === '1');

    var records = [];
    var recordBySlug = {};
    var selected = {};
    var status = '';
    var loaded = false;
    var loading = false;
    var visible = step;
    var dataPromise = null;

    // Seed from the server-rendered recommended cards (usable before any fetch).
    Array.prototype.slice.call(list.querySelectorAll('.card')).forEach(function (el) {
      var rec = recordFromElement(el);
      if (!rec.slug) return;
      records.push(rec);
      recordBySlug[rec.slug] = rec;
    });
    records = sortRecords(records, 'recommended');
    if (!total) total = records.length;
    if (!dataSrc || records.length >= total) loaded = true;

    function selectedCount() { return Object.keys(selected).length; }

    function readState() {
      return {
        q: q ? q.value : '',
        terms: parseTerms(q ? q.value : ''),
        city: city ? city.value : '',
        status: status,
        size: size ? size.value : '',
        svc: svc ? svc.value : '',
        minRating: minr ? parseFloat(minr.value || '0') || 0 : 0,
        sort: sortSel ? sortSel.value : 'recommended'
      };
    }

    function setBusy(busy) {
      list.setAttribute('aria-busy', busy ? 'true' : 'false');
    }

    function setStatus(text) {
      if (statusEl) statusEl.textContent = text || '';
    }

    function countText(matchedCount) {
      var cv = (city ? city.value : '') || fixedCity;
      if (!loaded) {
        return 'Showing ' + matchedCount + ' of ' + total + ' installers' + (cv ? ' in ' + cv : '') + SEP + 'recommended first';
      }
      var s = matchedCount + ' installer' + (matchedCount === 1 ? '' : 's');
      if (cv) s += ' in ' + cv;
      if (matchedCount > visible) s += SEP + 'showing ' + Math.min(visible, matchedCount);
      return s;
    }

    function syncCompareUI() {
      var n = selectedCount();
      Array.prototype.slice.call(list.querySelectorAll('.cmpbox')).forEach(function (b) {
        b.checked = !!selected[b.value];
        b.disabled = compareDisabled(selected, b.value);
      });
      if (cmpbar) cmpbar.hidden = n === 0;
      if (cmpn) cmpn.textContent = n + ' of 3 selected';
      if (cmpgo) cmpgo.disabled = !compareReady(selected);
    }

    function render() {
      var state = readState();
      var matched = sortRecords(filterRecords(records, state), state.sort);
      var slice = matched.slice(0, visible);
      // Trusted, build-time-escaped card markup. Never user input.
      list.innerHTML = slice.map(function (r) { return r.html; }).join('');
      if (countEl) countEl.textContent = countText(matched.length);
      if (emptyEl) {
        if (loaded) {
          emptyEl.hidden = matched.length !== 0;
          emptyEl.textContent = 'No installers match. Try a shorter search, or reset the filters.';
        } else if (matched.length === 0) {
          emptyEl.hidden = false;
          emptyEl.textContent = 'No match in the ' + records.length + ' installers shown so far. Change a filter, search, or load the full list.';
        } else {
          emptyEl.hidden = true;
        }
      }
      if (moreBtn) {
        if (!loaded) {
          // The full list is not here yet, so the button doubles as the loader.
          moreBtn.hidden = false;
          moreBtn.textContent = 'Show more installers';
        } else {
          var remaining = matched.length - slice.length;
          moreBtn.hidden = remaining <= 0;
          if (remaining > 0) moreBtn.textContent = 'Show ' + Math.min(step, remaining) + ' more installers';
        }
      }
      if (note) note.hidden = !(svc && svc.value) || !!(svc && svc.value && isWinterService(svc.value));
      if (winterNote) winterNote.hidden = !(loaded && svc && svc.value && isWinterService(svc.value) &&
        !records.some(function (r) { return svcList(r.wsvc).indexOf(svc.value) !== -1; }));
      syncCompareUI();
    }

    function renderError() {
      if (!statusEl) return;
      statusEl.textContent = '';
      var box = document.createElement('div');
      box.className = 'dir-error';
      var msg = document.createElement('p');
      msg.textContent = 'Couldn\u2019t load the full installer list. Check your connection and try again, or browse by city.';
      box.appendChild(msg);
      var retry = document.createElement('button');
      retry.type = 'button';
      retry.className = 'btn ghost';
      retry.textContent = 'Try again';
      retry.addEventListener('click', function () { ensureFull(); });
      box.appendChild(retry);
      var links = document.querySelectorAll('#cities .citytiles a');
      if (links.length) {
        var p = document.createElement('p');
        p.className = 'dir-error-cities';
        p.appendChild(document.createTextNode('Browse by city: '));
        Array.prototype.slice.call(links).forEach(function (a, i) {
          if (i) p.appendChild(document.createTextNode(' \u00b7 '));
          p.appendChild(a.cloneNode(true));
        });
        box.appendChild(p);
      }
      statusEl.appendChild(box);
    }

    function refreshRatingControls() {
      var hasRating = sectionHasReview || hasReviews(records);
      if (minr && hasRating) {
        minr.disabled = false;
        var fld = minr.closest('.field');
        if (fld) fld.hidden = false;
      }
      if (sortSel) {
        var o = sortSel.querySelector('option[value="rating"]');
        if (!o && hasRating) sortSel.add(new Option('Highest rated', 'rating'));
      }
    }

    function ensureFull() {
      if (loaded || loading) return;
      if (!dataSrc) { renderError(); return; }
      loading = true;
      setStatus('Loading all ' + total + ' installers\u2026');
      var tpl = document.getElementById('sunload-tpl');
      if (tpl && statusEl) statusEl.insertBefore(tpl.content.cloneNode(true), statusEl.firstChild);
      setBusy(true);
      // Cache the promise; clear it on failure so "Try again" refetches.
      dataPromise = dataPromise || fetch(dataSrc).then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      }).catch(function (err) {
        dataPromise = null;
        throw err;
      });
      dataPromise.then(function (data) {
        loading = false;
        loaded = true;
        records = ((data && data.records) || []).map(recordFromData);
        recordBySlug = {};
        records.forEach(function (r) { if (r.slug) recordBySlug[r.slug] = r; });
        records = sortRecords(records, 'recommended');
        if (data && data.total) total = data.total;
        setStatus('');
        setBusy(false);
        refreshRatingControls();
        render();
      }).catch(function () {
        loading = false;
        setStatus('');
        setBusy(false);
        renderError();
        render();
      });
    }

    function changeFilters() {
      visible = step;        // changed filters reset the displayed page count
      ensureFull();
      render();
    }

    function syncFinder() {
      var fc = document.getElementById('fcity');
      if (fc && city) fc.value = city.value;
    }

    [q, size, svc, minr].forEach(function (el) {
      if (!el) return;
      el.addEventListener(el === q ? 'input' : 'change', changeFilters);
    });
    if (city) {
      city.addEventListener('change', function () {
        try { localStorage.setItem('city', city.value); } catch (e) {}
        syncFinder();
        changeFilters();
      });
    }
    stBtns.forEach(function (b) {
      b.addEventListener('click', function () {
        status = b.getAttribute('data-v') || '';
        stBtns.forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
        changeFilters();
      });
    });
    if (sortSel) sortSel.addEventListener('change', function () { ensureFull(); render(); });
    if (moreBtn) moreBtn.addEventListener('click', function () {
      visible += step;
      if (!loaded) ensureFull();
      render();
    });
    if (resetBtn) resetBtn.addEventListener('click', function () {
      if (q) q.value = '';
      if (city) city.value = '';
      if (size) size.value = '';
      if (svc) svc.value = '';
      if (minr) minr.value = '0';
      status = '';
      stBtns.forEach(function (x, i) { x.setAttribute('aria-pressed', String(i === 0)); });
      syncFinder();
      visible = step;                 // comparison selection is kept
      ensureFull();
      render();
    });

    // Restore a remembered city only into the hero finder (#fcity). The rail
    // #city deliberately stays at "All cities" and the 12 server-rendered
    // cards are shown unfiltered until the visitor acts: no passive filtering.
    // Find installers applies the hero city and loads the full set; explicit
    // rail changes keep both controls in sync through syncFinder().
    var savedCity = '';
    try { savedCity = localStorage.getItem('city') || ''; } catch (e) {}
    var fcityInit = document.getElementById('fcity');
    if (fcityInit && savedCity && Array.prototype.some.call(fcityInit.options, function (o) { return o.value === savedCity; })) {
      fcityInit.value = savedCity;
    }

    var fin = document.getElementById('finder');
    if (fin) {
      var fq = document.getElementById('fq');
      var fcity = document.getElementById('fcity');
      // One city choice: the hero city drives the rail city (and so the list) directly.
      if (fcity && city) fcity.addEventListener('change', function () {
        city.value = fcity.value;
        city.dispatchEvent(new Event('change'));
      });
      fin.addEventListener('submit', function (e) {
        e.preventDefault();
        if (fq && q) q.value = fq.value;
        if (fcity && city) city.value = fcity.value;
        try { if (city) localStorage.setItem('city', city.value); } catch (err) {}
        visible = step;
        ensureFull();
        render();
        var res = document.querySelector('#installers .results');
        if (res) res.scrollIntoView();
      });
    }

    // Compare: render from the already escaped trusted card markup.
    function openCompare() {
      var cards = Object.keys(selected).map(function (slug) {
        var rec = recordBySlug[slug];
        return rec && rec.html ? fromHtml(rec.html) : null;
      }).filter(Boolean);
      if (cards.length < 2 || !cmpdbody || !cmpd) return;
      var get = function (c, sel) { var el = c.querySelector(sel); return el ? el.innerHTML : '\u2014'; };
      var dd = function (c, label) {
        var d = Array.prototype.slice.call(c.querySelectorAll('.dl div')).filter(function (x) {
          var dt = x.querySelector('dt');
          return dt && dt.textContent.indexOf(label) === 0;
        })[0];
        return d ? d.querySelector('dd').innerHTML : '\u2014';
      };
      var chip = function (c, word) {
        var ch = Array.prototype.slice.call(c.querySelectorAll('.chip')).filter(function (x) {
          return x.textContent.indexOf(word) === 0;
        })[0];
        return ch && ch.querySelector('b') ? ch.querySelector('b').innerHTML : '\u2014';
      };
      var rows = [
        ['Status', function (c) { return get(c, '.status'); }],
        ['Category', function (c) { return c.querySelector('.chip').textContent; }],
        ['Certificate', function (c) { return chip(c, 'Certificate'); }],
        ['City', function (c) { return get(c, '.place'); }],
        ['Coverage area', function (c) { return dd(c, 'Listed coverage'); }],
        ['Services', function (c) {
          return c.querySelector('.svc')
            ? Array.prototype.slice.call(c.querySelectorAll('.svc span')).map(function (s) { return s.textContent; }).join(', ')
            : 'Not confirmed yet';
        }],
        ['Rating', function (c) { return c.querySelector('.rated') ? c.querySelector('.rated').innerHTML : 'No reviews yet'; }],
        ['Phone', function (c) { return dd(c, 'Phone'); }],
        ['Address', function (c) { return dd(c, 'Registered'); }],
        ['Source', function (c) { return dd(c, 'Source'); }],
        ['', function (c) { return c.querySelector('.actions').innerHTML; }]
      ];
      var head = '<tr><th></th>' + cards.map(function (c) {
        var h = c.querySelector('h3');
        return '<td>' + (h ? h.innerHTML : '') + '</td>';
      }).join('') + '</tr>';
      var body = rows.map(function (row) {
        return '<tr><th>' + row[0] + '</th>' + cards.map(function (c) { return '<td>' + row[1](c) + '</td>'; }).join('') + '</tr>';
      }).join('');
      cmpdbody.innerHTML = '<table class="cmpt"><thead>' + head + '</thead><tbody>' + body + '</tbody></table>';
      cmpd.showModal();
    }

    list.addEventListener('change', function (e) {
      var b = e.target;
      if (!b || !b.classList || !b.classList.contains('cmpbox')) return;
      selected = selectSlug(selected, b.value, b.checked);
      syncCompareUI();
    });
    // Evidence badges are rendered only when a real source exists. Clicking one
    // applies the precise winter service filter.
    list.addEventListener('click', function (e) {
      var b = e.target;
      if (!b || !b.classList || !b.classList.contains('wsvc-badge') || !svc) return;
      svc.value = b.getAttribute('data-wsvc') || '';
      changeFilters();
    });
    if (cmpgo) cmpgo.addEventListener('click', openCompare);
    if (cmpclear) cmpclear.addEventListener('click', function () { selected = {}; syncCompareUI(); });
    if (cmpclose && cmpd) cmpclose.addEventListener('click', function () { cmpd.close(); });

    // Latest news strip (same behaviour as the existing script).
    (function latestStrip() {
      var items = Array.prototype.slice.call(document.querySelectorAll('#news-list .news-item')).slice(0, 3);
      var out = document.getElementById('latest-list');
      if (!items.length || !out) return;
      var t0 = items[0].querySelector('time');
      var newest = t0 && t0.getAttribute('datetime');
      items.forEach(function (it) {
        var li = document.createElement('li');
        var t = it.querySelector('time');
        var a = it.querySelector('h3 a');
        var s = it.querySelector('.src');
        if (t && t.getAttribute('datetime') === newest) {
          var badge = document.createElement('span');
          badge.className = 'badge-new';
          badge.textContent = 'New';
          li.appendChild(badge);
        }
        if (t) li.appendChild(t.cloneNode(true));
        if (a) li.appendChild(a.cloneNode(true));
        if (s) { var p = document.createElement('p'); p.className = 'src'; p.textContent = s.textContent; li.appendChild(p); }
        out.appendChild(li);
      });
      var latest = document.getElementById('latest');
      if (latest) latest.hidden = false;
    })();

    refreshRatingControls();
    render();
  }

  var api = {
    SHOW_STEP: SHOW_STEP,
    SIZE_OK: SIZE_OK,
    parseTerms: parseTerms,
    svcList: svcList,
    rank: rank,
    matches: matches,
    hasReviews: hasReviews,
    comparator: comparator,
    filterRecords: filterRecords,
    sortRecords: sortRecords,
    selectSlug: selectSlug,
    compareReady: compareReady,
    compareDisabled: compareDisabled
  };

  root.ProChunoHome = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
  }
})(typeof window !== 'undefined' ? window : globalThis);
