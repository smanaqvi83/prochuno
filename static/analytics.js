/* ProChuno analytics. Paste your IDs between the quotes and re-upload the site.
   Google Analytics 4: Admin -> Data streams -> your web stream -> Measurement ID (looks like G-XXXXXXXXXX).
   Microsoft Clarity: clarity.microsoft.com -> your project -> Settings -> Overview -> Project ID (about 10 letters/numbers).
   Leave an ID empty to switch that tool off. Nothing loads on local copies or previews, only on prochuno.com. */
const PROCHUNO_GA4_ID = 'G-L2QNSP9KJ8';
const PROCHUNO_CLARITY_ID = 'ywgwkyo321';

(function () {
  if (!/(^|\.)prochuno\.com$/.test(location.hostname)) return;
  if (PROCHUNO_GA4_ID) {
    const s = document.createElement('script');
    s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(PROCHUNO_GA4_ID);
    document.head.appendChild(s);
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { dataLayer.push(arguments); };
    gtag('js', new Date()); gtag('config', PROCHUNO_GA4_ID);
    // Count the actions that matter: calls, WhatsApp chats, Google reviews clicks, profile views, compares.
    document.addEventListener('click', function (e) {
      const a = e.target.closest('a,button'); if (!a) return;
      const card = a.closest('[data-slug]'); let company = card ? card.dataset.slug : (document.querySelector('#g-rating') ? location.pathname.split('/').pop().replace('.html', '') : '');
      let ev = '';
      if (a.matches('a[href^="tel:"]')) ev = 'call_click';
      else if (a.matches('a[href*="wa.me"]')) ev = 'whatsapp_click';
      else if (a.matches('a[href*="google.com/maps"]')) ev = 'google_reviews_click';
      else if (a.id === 'cmpgo') ev = 'compare_open';
      else if (a.matches('a[href^="mailto:"]')) ev = 'email_click';
      // ProChuno's own call/WhatsApp links (header, footer, helper) are not contacts with an installer.
      if (ev && a.closest('nav,footer,.hlp')) { ev = 'site_contact_click'; company = ''; }
      if (ev) gtag('event', ev, { company: company, page_path: location.pathname });
    }, true);
  }
  if (PROCHUNO_CLARITY_ID) {
    (function (c, l, a, r, i, t, y) {
      c[a] = c[a] || function () { (c[a].q = c[a].q || []).push(arguments); };
      t = l.createElement(r); t.async = 1; t.src = 'https://www.clarity.ms/tag/' + i;
      y = l.getElementsByTagName(r)[0]; y.parentNode.insertBefore(t, y);
    })(window, document, 'clarity', 'script', PROCHUNO_CLARITY_ID);
  }
})();
