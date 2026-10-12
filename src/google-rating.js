/* ProChuno: live Google rating badge on installer profile pages.
   1. In Google Cloud, enable "Maps JavaScript API" and "Places API (New)".
   2. Create an API key and restrict it: Application restriction = Websites -> prochuno.com/* and www.prochuno.com/*;
      API restriction = the two APIs above.
   3. Paste the key between the quotes below and re-upload the site.
   With no key, nothing is shown and nothing is requested from Google. */
const PROCHUNO_GOOGLE_KEY = '';

(function () {
  const box = document.getElementById('g-rating');
  if (!box || !PROCHUNO_GOOGLE_KEY) return;
  const stop = ['private', 'limited', 'pvt', 'ltd', 'smc', 'and', 'the', 'company', 'formerly'];
  const words = t => (t || '').toLowerCase().split(/[^a-z0-9]+/).filter(w => w.length > 1 && !stop.includes(w));
  function sameBusiness(googleName, ourName) {
    const g = new Set(words(googleName)), o = words(ourName);
    if (!o.length) return false;
    return o.filter(w => g.has(w)).length / o.length >= 0.5;
  }
  window.__prochunoGoogle = async function () {
    try {
      const { Place } = await google.maps.importLibrary('places');
      const { places } = await Place.searchByText({
        textQuery: box.dataset.q,
        fields: ['displayName', 'rating', 'userRatingCount', 'googleMapsURI'],
        maxResultCount: 1,
        region: 'pk'
      });
      const p = places && places[0];
      if (!p || !p.rating || !p.userRatingCount || !sameBusiness(p.displayName, box.dataset.name)) return;
      const a = document.createElement('a');
      a.href = p.googleMapsURI; a.target = '_blank'; a.rel = 'noopener';
      a.innerHTML = '<b>★ ' + p.rating.toFixed(1) + '</b><span>' + p.userRatingCount.toLocaleString('en') +
        ' reviews</span><span class="gattr">on Google Maps ↗</span>';
      box.append(a); box.hidden = false;
    } catch (e) { /* stay hidden on any error */ }
  };
  const s = document.createElement('script');
  s.src = 'https://maps.googleapis.com/maps/api/js?key=' + encodeURIComponent(PROCHUNO_GOOGLE_KEY) +
          '&v=weekly&loading=async&callback=__prochunoGoogle';
  s.async = true;
  document.head.append(s);
})();
