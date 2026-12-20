// Runnable check for the /mcp endpoint in worker.js. Run after `python3 build.py`: node src/mcp.check.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import worker from '../worker.js';

const data = readFileSync(new URL('../prochuno-site/mcp-data.json', import.meta.url), 'utf8');
const env = { ASSETS: { fetch: async (u) => (String(u.url ?? u).endsWith('/mcp-data.json') ? new Response(data) : new Response('static')) } };
const post = (body) => worker.fetch(new Request('https://prochuno.com/mcp', { method: 'POST', body: typeof body === 'string' ? body : JSON.stringify(body) }), env);
const call = async (name, args) => {
  const r = await (await post({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name, arguments: args } })).json();
  return { isError: r.result.isError, text: r.result.content[0].text };
};

const init = await (await post({ jsonrpc: '2.0', id: 0, method: 'initialize', params: { protocolVersion: '2025-06-18' } })).json();
assert.equal(init.result.protocolVersion, '2025-06-18');
assert.equal((await post({ jsonrpc: '2.0', method: 'notifications/initialized' })).status, 202);
const tools = (await (await post({ jsonrpc: '2.0', id: 2, method: 'tools/list' })).json()).result.tools;
assert.deepEqual(tools.map((t) => t.name), ['search_installers', 'estimate_solar_size']);

const lahore = JSON.parse((await call('search_installers', { city: 'lahore', limit: 3 })).text);
assert.equal(lahore.installers.length, 3);
const real = new Map(JSON.parse(data).installers.map((r) => [r.slug, r]));
for (const i of lahore.installers) {
  assert.equal(i.city, 'Lahore');
  assert.equal(i.status, 'Valid');
  assert.ok(!('rating' in i), 'no ratings, ever');
  const src = real.get(i.profile_url.match(/installers\/(.+)\.html$/)[1]);
  assert.equal(i.certificate_no, src.cert); // every answer traces back to a PPIB record
}
assert.ok(lahore.more_results_url.includes('solar-installers-lahore'));
const lapsed = JSON.parse((await call('search_installers', { include_lapsed: true, limit: 10 })).text);
assert.ok(lapsed.total_matching > JSON.parse((await call('search_installers', {})).text).total_matching);
assert.equal((await call('search_installers', { city: 'Atlantis' })).isError, true);
assert.equal((await call('search_installers', { category: 'C-9' })).isError, true);

assert.deepEqual(JSON.parse((await call('estimate_solar_size', { monthly_units: 600 })).text).system_kw_low, 4);
assert.equal((await call('estimate_solar_size', { monthly_units: 'lots' })).isError, true);

assert.equal((await post('{not json')).status, 400);
assert.equal((await post('x'.repeat(20000))).status, 413);
assert.equal((await (await post({ jsonrpc: '2.0', id: 3, method: 'nope' })).json()).error.code, -32601);
assert.equal((await worker.fetch(new Request('https://prochuno.com/mcp'), env)).status, 405);
const prod = await worker.fetch(new Request('https://prochuno.com/about.html'), env);
assert.equal(await prod.text(), 'static');
assert.equal(prod.headers.get('x-robots-tag'), null);
const preview = await worker.fetch(new Request('https://preview-prochuno.smanaqvi83.workers.dev/about.html'), env);
assert.equal(await preview.text(), 'static');
assert.equal(preview.headers.get('x-robots-tag'), 'noindex, nofollow');
console.log('mcp ok');
