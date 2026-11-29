/* Cooperative local workload scheduling; no device telemetry or automatic uploads. */
(function () {
  'use strict';
  function profile() {
    var cores = navigator.hardwareConcurrency;
    var memory = navigator.deviceMemory;
    var constrained = (typeof cores === 'number' && cores <= 4) ||
      (typeof memory === 'number' && memory <= 4);
    return Object.freeze({constrained: constrained, concurrency: constrained ? 1 : 2,
      sliceMs: constrained ? 6 : 10});
  }
  async function processItems(items, operation, options) {
    if (!Array.isArray(items) || typeof operation !== 'function') throw new TypeError('Invalid workload');
    options = options || {};
    var signal = options.signal;
    var result = [];
    var budget = profile().sliceMs;
    var start = performance.now();
    for (var i = 0; i < items.length; i++) {
      if (signal && signal.aborted) throw new DOMException('Cancelled', 'AbortError');
      result.push(await operation(items[i], i));
      if (performance.now() - start >= budget) {
        await new Promise(function (resolve) { setTimeout(resolve, 0); });
        start = performance.now();
      }
    }
    if (signal && signal.aborted) throw new DOMException('Cancelled', 'AbortError');
    return result;
  }
  Object.defineProperty(window, 'VisionScaleWorkload', {
    value: Object.freeze({profile: profile, processItems: processItems}),
    writable: false, configurable: false
  });
})();
