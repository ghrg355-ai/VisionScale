/* CP08: opt-in, local processing adapter. No automatic upload or server execution. */
(function () {
  'use strict';
  async function run(options) {
    if (!options || typeof options.cpu !== 'function') {
      throw new TypeError('A CPU implementation is required');
    }
    var fallback = 'gpu-not-requested';
    if (typeof options.gpu === 'function' && options.preferGPU !== false) {
      fallback = 'gpu-unavailable';
      var device = null;
      try {
        var gpu = window.isSecureContext && navigator.gpu;
        if (gpu && typeof gpu.requestAdapter === 'function') {
          var adapter = await gpu.requestAdapter();
          if (adapter) device = await adapter.requestDevice();
        }
      } catch (error) {
        fallback = 'gpu-initialization-failed';
      }
      if (device) {
        try {
          // The GPU callback must be side-effect-free until it returns.
          // Ordinary processing errors are not retried or hidden.
          return {backend: 'webgpu', value: await options.gpu(device)};
        } finally {
          if (typeof device.destroy === 'function') device.destroy();
        }
      }
    }
    return {backend: 'cpu', fallback: fallback, value: await options.cpu()};
  }
  Object.defineProperty(window, 'VisionScaleProcessing', {
    value: Object.freeze({run: run}), writable: false, configurable: false
  });
})();
