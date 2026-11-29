const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const root = path.join(__dirname, '../apps/static/shared/js');
function load(name, extra = {}) {
  const context = vm.createContext({window: {isSecureContext: true}, navigator: {}, URL, DOMException, AbortController, performance, setTimeout, clearTimeout, ...extra});
  vm.runInContext(fs.readFileSync(path.join(root, name + '.js'), 'utf8'), context);
  return context.window;
}
(async () => {
  let calls = 0;
  const processing = load('processing').VisionScaleProcessing;
  const fallback = await processing.run({cpu: () => ++calls, gpu: () => {throw Error('unexpected GPU');}});
  assert.equal(fallback.backend, 'cpu');
  assert.equal(fallback.value, 1);
  const gpu = load('processing', {navigator: {gpu: {requestAdapter: async () => ({requestDevice: async () => ({destroy(){calls++;}})})}}}).VisionScaleProcessing;
  assert.equal((await gpu.run({cpu: () => {throw Error('unexpected CPU');}, gpu: () => 42})).value, 42);
  assert.equal(calls, 2);
  const workload = load('workload').VisionScaleWorkload;
  assert.equal(JSON.stringify(await workload.processItems([1,2,3], n => n*2)), '[2,4,6]');
  const controller = new AbortController();
  controller.abort();
  await assert.rejects(workload.processItems([1], () => {throw Error('unexpected');}, {signal:controller.signal}), {name:'AbortError'});
  const network = load('network', {location:{href:'https://vision.test/',origin:'https://vision.test'},fetch:async () => ({status:200})}).VisionScaleNetwork;
  await assert.rejects(network.read('https://external.test/'), {name:'TypeError'});
  await assert.rejects(network.read('/healthz',{signal:controller.signal}), {name:'AbortError'});
  assert.equal((await network.read('/healthz')).status,200);
  let attempts = 0, discarded = 0;
  const retry = load('network', {location:{href:'https://vision.test/',origin:'https://vision.test'},
    setTimeout: (fn) => setTimeout(fn, 0),
    fetch:async (url, options) => {
      assert.equal(options.method, 'GET');
      assert.equal(options.cache, 'no-store');
      assert.equal(options.redirect, 'error');
      attempts++;
      return attempts < 3 ? {status:503,body:{cancel:async()=>{discarded++;}}} : {status:200};
    }}).VisionScaleNetwork;
  assert.equal((await retry.read('/healthz')).status, 200);
  assert.equal(attempts, 3);
  assert.equal(discarded, 2);
  attempts = 0;
  const interrupted = load('network', {location:{href:'https://vision.test/',origin:'https://vision.test'},
    setTimeout: (fn) => setTimeout(fn, 0),
    fetch:async () => {if (++attempts < 3) throw new TypeError('connection interrupted'); return {status:200};}}).VisionScaleNetwork;
  assert.equal((await interrupted.read('/healthz')).status, 200);
  assert.equal(attempts, 3);
  attempts = 0;
  const stop = new AbortController();
  const cancelled = load('network', {location:{href:'https://vision.test/',origin:'https://vision.test'},
    fetch:async () => {attempts++; queueMicrotask(()=>stop.abort()); return {status:503};}}).VisionScaleNetwork;
  await assert.rejects(cancelled.read('/healthz',{signal:stop.signal}), {name:'AbortError'});
  assert.equal(attempts, 1);
  attempts = 0;
  const denied = load('network', {location:{href:'https://vision.test/',origin:'https://vision.test'},
    fetch:async () => {attempts++; return {status:401};}}).VisionScaleNetwork;
  assert.equal((await denied.read('/healthz')).status, 401);
  assert.equal(attempts, 1);
  const low = load('workload', {navigator:{hardwareConcurrency:2,deviceMemory:2}}).VisionScaleWorkload;
  assert.equal(low.profile().constrained, true);
  assert.equal(low.profile().concurrency, 1);
  const high = load('workload', {navigator:{hardwareConcurrency:8,deviceMemory:16}}).VisionScaleWorkload;
  assert.equal(high.profile().constrained, false);
  assert.equal(high.profile().concurrency, 2);
  const failedGPU = load('processing', {navigator:{gpu:{requestAdapter:async()=>{throw Error('unavailable');}}}}).VisionScaleProcessing;
  const recovered = await failedGPU.run({cpu:()=>7,gpu:()=>{throw Error('unexpected');}});
  assert.equal(recovered.value, 7);
  assert.equal(recovered.fallback, 'gpu-initialization-failed');
  let destroyed = false, cpuCalled = false;
  const brokenGPU = load('processing', {navigator:{gpu:{requestAdapter:async()=>({requestDevice:async()=>({destroy(){destroyed=true;}})})}}}).VisionScaleProcessing;
  await assert.rejects(brokenGPU.run({cpu:()=>{cpuCalled=true;},gpu:()=>{throw Error('processing failure');}}), /processing failure/);
  assert.equal(destroyed,true);
  assert.equal(cpuCalled,false);
  console.log('Compatibility module smoke checks passed');
})().catch(error => {console.error(error);process.exitCode=1;});
