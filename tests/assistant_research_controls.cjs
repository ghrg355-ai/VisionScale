const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.join(__dirname, '../apps/static/assistant/js');
function load(name, ids, fetch) {
  const elements = Object.fromEntries(ids.map(id => [id, {
    value: '', disabled: false, handlers: {},
    addEventListener(event, handler) { this.handlers[event] = handler; }
  }]));
  vm.runInNewContext(fs.readFileSync(path.join(root, name + '.js'), 'utf8'), {
    document: {getElementById: id => elements[id] || null}, fetch,
    window: {confirm: () => false}
  });
  return elements;
}
(async () => {
  let calls = [];
  const fetch = async (url, options) => {
    calls.push({url, options});
    return {ok: true, json: async () => ({status: 'confirmation_required'})};
  };
  load('research', [], fetch);
  load('skill-review', [], fetch);
  assert.equal(calls.length, 0);
  const ids = ['research-message','research-preview','research-confirm','research-refresh','research-result'];
  const ui = load('research', ids, fetch);
  ui['research-message'].value = '/research example';
  await ui['research-preview'].handlers.click();
  assert.equal(ui['research-confirm'].disabled, false);
  assert.equal(JSON.parse(calls[0].options.body).confirm, undefined);
  ui['research-message'].value = '/research changed';
  ui['research-message'].handlers.input();
  await ui['research-confirm'].handlers.click();
  assert.equal(calls.length, 1);
  assert.equal(ui['research-confirm'].disabled, true);
  console.log('Assistant control guards and stale-confirmation checks passed');
})().catch(error => { console.error(error); process.exitCode = 1; });
