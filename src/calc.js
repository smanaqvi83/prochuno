// Rough rooftop solar size from monthly electricity units (kWh).
// A well-sited rooftop system in Pakistan typically makes about 120-135 units per kW of panels per month.
// ponytail: one flat yield range for the whole country; ceiling is +-15% by city/season/tilt. Upgrade path: per-city yield table.
function solarSize(units) {
  if (!(units >= 50 && units <= 20000)) return null;
  const lo = Math.max(1, Math.floor(units / 135 * 2) / 2);
  const hi = Math.max(lo, Math.ceil(units / 120 * 2) / 2);
  return { lo, hi, roofLo: Math.round(lo * 80), roofHi: Math.round(hi * 100) }; // roof: roughly 80-100 sq ft of clear roof per kW
}
if (typeof module !== 'undefined') module.exports = { solarSize };
