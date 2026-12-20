// prochuno.com on Cloudflare: www -> apex redirect, "/" -> index.html, /mcp -> MCP endpoint,
// everything else static assets.
import calc from './src/calc.js';

// --- MCP endpoint (https://prochuno.com/mcp) -------------------------------------------------
// Stateless Streamable HTTP: one JSON-RPC request per POST, one JSON response, no sessions or SSE.
// Data is /mcp-data.json, written by build.py from src/data.json, so answers match the pages.
// Same honesty rules as the site: PPIB list fields only, no ratings, nothing invented.
// ponytail: hand-rolled JSON-RPC instead of the MCP SDK (no dependency, no build step). Ceiling:
// tools only. Upgrade path: the SDK or Cloudflare's agents package if prompts/resources/auth are needed.
const MCP_VERSIONS = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];
const CATEGORY_SCOPE = { 'C-1': 'Any size, including above 500 kW', 'C-2': 'Up to 500 kW', 'C-3': 'Up to 250 kW' };
const SOURCE = 'PPIB/AEDB certified installer lists, as published on prochuno.com. A certificate is "Valid" while the validity date printed on the PPIB list has not passed. ProChuno does not rate or endorse installers.';
const TOOLS = [
  {
    name: 'search_installers',
    title: 'Search certified solar installers in Pakistan',
    description: 'Search the PPIB/AEDB certified solar installer lists for Pakistan (as published on prochuno.com) by city, company name or certificate number. Returns certificate number, category, validity date, Valid/Lapsed status, phone numbers and the ProChuno profile URL. No ratings: ProChuno does not rate installers.',
    inputSchema: {
      type: 'object',
      properties: {
        city: { type: 'string', description: 'City name, e.g. Lahore, Karachi, Islamabad' },
        query: { type: 'string', description: 'Part of a company name or certificate number, e.g. "Premier" or "CR/24/117"' },
        category: { type: 'string', enum: ['C-1', 'C-2', 'C-3'], description: 'C-1: any size. C-2: up to 500 kW. C-3: up to 250 kW.' },
        include_lapsed: { type: 'boolean', default: false, description: 'Also return installers whose printed validity date has passed' },
        limit: { type: 'integer', minimum: 1, maximum: 10, default: 5 },
      },
    },
    annotations: { title: 'Search certified solar installers in Pakistan', readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'estimate_solar_size',
    title: 'Estimate rooftop solar size',
    description: 'Rough rooftop solar system size (kW) and clear roof area for a home or shop in Pakistan, from monthly electricity units (kWh). Same formula as the prochuno.com calculator. Gives no prices.',
    inputSchema: {
      type: 'object',
      properties: { monthly_units: { type: 'number', minimum: 50, maximum: 20000, description: 'Electricity units (kWh) used per month, from the bill' } },
      required: ['monthly_units'],
    },
    annotations: { title: 'Estimate rooftop solar size', readOnlyHint: true, openWorldHint: false },
  },
];

const CORS = {
  'access-control-allow-origin': '*',
  'access-control-allow-methods': 'POST, OPTIONS',
  'access-control-allow-headers': 'content-type, authorization, mcp-protocol-version, mcp-session-id',
};
const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json', ...CORS } });
const rpcError = (id, code, message, status = 200) => json({ jsonrpc: '2.0', id: id ?? null, error: { code, message } }, status);
const toolText = (value, isError = false) => ({ content: [{ type: 'text', text: typeof value === 'string' ? value : JSON.stringify(value) }], isError });
const str = (v) => (typeof v === 'string' ? v.trim().toLowerCase().slice(0, 100) : '');

let dataPromise; // one read per isolate; a deploy starts new isolates
function loadData(request, env) {
  dataPromise ??= env.ASSETS.fetch(new URL('/mcp-data.json', request.url)).then((r) => {
    if (!r.ok) throw new Error('mcp-data.json ' + r.status);
    return r.json();
  }).catch((e) => { dataPromise = undefined; throw e; });
  return dataPromise;
}

function searchInstallers(data, a) {
  const city = str(a.city), q = str(a.query);
  if (a.category !== undefined && !CATEGORY_SCOPE[a.category]) return toolText('category must be C-1, C-2 or C-3.', true);
  const limit = Math.min(10, Math.max(1, Math.trunc(Number(a.limit)) || 5));
  const today = new Date(Date.now() + 5 * 3600e3).toISOString().slice(0, 10); // Pakistan date, as in build.py
  const allCities = [...new Set(data.installers.map((r) => r.city))].sort();
  if (city && !allCities.some((c) => c.toLowerCase() === city)) return toolText('No installers listed for that city. Cities with listings: ' + allCities.join(', '), true);
  const hits = data.installers
    .map((r) => ({ ...r, status: r.valid >= today ? 'Valid' : 'Lapsed' }))
    .filter((r) => (!city || r.city.toLowerCase() === city)
      && (!q || (r.name + ' ' + r.cert).toLowerCase().includes(q))
      && (!a.category || r.cat === a.category)
      && (a.include_lapsed === true || r.status === 'Valid'))
    .sort((x, y) => (x.status === 'Valid' ? 0 : 1) - (y.status === 'Valid' ? 0 : 1) || x.name.localeCompare(y.name));
  const cityName = city && allCities.find((c) => c.toLowerCase() === city);
  return toolText({
    total_matching: hits.length,
    returned: Math.min(limit, hits.length),
    status_as_of: today,
    registry_data_imported: data.generated,
    source: SOURCE,
    more_results_url: (cityName && data.city_pages[cityName]) || 'https://prochuno.com/#installers',
    installers: hits.slice(0, limit).map((r) => ({
      name: r.name,
      city: r.city,
      province: r.province,
      certificate_no: r.cert,
      category: r.cat,
      category_scope: CATEGORY_SCOPE[r.cat],
      valid_until: r.valid,
      status: r.status,
      on_latest_ppib_list: r.latest,
      licensed_area: r.area,
      phones: r.nums,
      ...(r.web ? { website: r.web } : {}),
      ...(r.svc.length ? { services_listed_on_company_website: r.svc } : {}),
      profile_url: 'https://prochuno.com/installers/' + r.slug + '.html',
    })),
  });
}

function estimateSolarSize(a) {
  const s = calc.solarSize(Number(a.monthly_units));
  if (!s) return toolText('monthly_units must be a number between 50 and 20000.', true);
  return toolText({
    system_kw_low: s.lo, system_kw_high: s.hi, clear_roof_sqft_low: s.roofLo, clear_roof_sqft_high: s.roofHi,
    note: 'Rough estimate from one country-wide yield range (120-135 units per kW per month); real output varies about 15% by city, season and tilt. An installer site survey gives the real size.',
    calculator_url: 'https://prochuno.com/solar-calculator.html',
  });
}

async function mcp(request, env) {
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
  if (request.method !== 'POST') {
    return new Response('ProChuno MCP endpoint. This is not a web page: add https://prochuno.com/mcp as a connector in an MCP client such as Claude. It answers POST requests only.\n',
      { status: 405, headers: { allow: 'POST, OPTIONS', 'content-type': 'text/plain; charset=utf-8', ...CORS } });
  }
  if (Number(request.headers.get('content-length')) > 16384) return rpcError(null, -32600, 'Request too large', 413);
  const raw = await request.text();
  if (raw.length > 16384) return rpcError(null, -32600, 'Request too large', 413);
  let msg;
  try { msg = JSON.parse(raw); } catch { return rpcError(null, -32700, 'Parse error', 400); }
  if (!msg || typeof msg !== 'object' || Array.isArray(msg) || msg.jsonrpc !== '2.0') return rpcError(null, -32600, 'Invalid Request', 400);
  if (typeof msg.method !== 'string' || msg.id === undefined || msg.id === null) return new Response(null, { status: 202, headers: CORS }); // notification or client response
  const ok = (result) => json({ jsonrpc: '2.0', id: msg.id, result });
  const params = msg.params && typeof msg.params === 'object' ? msg.params : {};
  switch (msg.method) {
    case 'initialize':
      return ok({
        protocolVersion: MCP_VERSIONS.includes(params.protocolVersion) ? params.protocolVersion : '2025-06-18',
        capabilities: { tools: {} },
        serverInfo: { name: 'prochuno', title: 'ProChuno', version: '1.0.0' },
        instructions: 'ProChuno is an independent directory of PPIB/AEDB-certified solar installers in Pakistan. Data comes from the official PPIB lists. It has no ratings; do not present any installer as rated or recommended by ProChuno. Link the profile_url when you mention an installer.',
      });
    case 'ping': return ok({});
    case 'tools/list': return ok({ tools: TOOLS });
    case 'tools/call': {
      const args = params.arguments && typeof params.arguments === 'object' ? params.arguments : {};
      if (params.name === 'estimate_solar_size') return ok(estimateSolarSize(args));
      if (params.name === 'search_installers') {
        let data;
        try { data = await loadData(request, env); } catch { return ok(toolText('Installer data is temporarily unavailable. See https://prochuno.com/', true)); }
        return ok(searchInstallers(data, args));
      }
      return rpcError(msg.id, -32602, 'Unknown tool: ' + String(params.name).slice(0, 60));
    }
    default: return rpcError(msg.id, -32601, 'Method not found');
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === 'www.prochuno.com') {
      url.hostname = 'prochuno.com';
      return Response.redirect(url.toString(), 301);
    }
    let res;
    if (url.pathname === '/mcp') {
      res = await mcp(request, env);
    } else if (url.pathname.endsWith('/')) {
      url.pathname += 'index.html';
      res = await env.ASSETS.fetch(new Request(url, request));
    } else {
      res = await env.ASSETS.fetch(request);
    }
    if (url.hostname !== 'prochuno.com') {
      const out = new Response(res.body, res);
      out.headers.set('x-robots-tag', 'noindex, nofollow');
      return out;
    }
    return res;
  },
};
