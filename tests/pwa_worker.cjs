const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../apps/static/shared/pwa/sw.js'), 'utf8');
const handlers = {};
let offline = false, calls = 0, installed = false, claimed = false;
const privateResponse = new Response('private test fixture');
vm.runInNewContext(source, {
  self: {addEventListener: (name, handler) => {handlers[name] = handler;},
    skipWaiting: async () => {installed = true;}, clients: {claim: async () => {claimed = true;}}},
  Response,
  fetch: async (request, options) => {
    calls++;
    assert.equal(options.cache, 'no-store');
    if (offline) throw new TypeError('offline');
    return privateResponse;
  }
});
async function dispatch(name, request) {
  let response;
  handlers[name]({request, waitUntil: p => {response = p;}, respondWith: p => {response = p;}});
  return response;
}
(async () => {
  await dispatch('install'); await dispatch('activate');
  assert.ok(installed && claimed);
  const nav = {mode:'navigate', method:'GET'};
  assert.equal(await dispatch('fetch', nav), privateResponse);
  offline = true;
  const response = await dispatch('fetch', nav);
  assert.equal(response.status, 503);
  assert.equal(response.headers.get('cache-control'), 'no-store');
  assert.match(response.headers.get('content-security-policy'), /default-src 'none'/);
  const body = await response.text();
  assert.match(body, /Connection unavailable/);
  assert.doesNotMatch(body, /private test fixture/);
  assert.equal(await dispatch('fetch', {mode:'cors', method:'GET'}), undefined);
  assert.equal(await dispatch('fetch', {mode:'navigate', method:'POST'}), undefined);
  assert.equal(calls, 2);
  console.log('PWA worker smoke checks passed');
})().catch(error => {console.error(error); process.exitCode = 1;});
