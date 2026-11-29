/* CP07: local feature detection, without collecting device identifiers. */
(function () {
  'use strict';
  var nav = window.navigator;
  function matches(query) {
    return typeof window.matchMedia === 'function' && window.matchMedia(query).matches;
  }
  function capabilities() {
    return Object.freeze({
      secureContext: window.isSecureContext === true,
      touch: (nav.maxTouchPoints || 0) > 0 || matches('(any-pointer: coarse)'),
      finePointer: matches('(any-pointer: fine)'),
      hover: matches('(any-hover: hover)'),
      reducedMotion: matches('(prefers-reduced-motion: reduce)'),
      portrait: matches('(orientation: portrait)'),
      webAssembly: typeof window.WebAssembly === 'object',
      workers: typeof window.Worker === 'function',
      webGL2API: typeof window.WebGL2RenderingContext === 'function',
      webGPUAPI: !!nav.gpu,
      webCodecsAPI: typeof window.VideoDecoder === 'function' && typeof window.VideoEncoder === 'function',
      offscreenCanvas: typeof window.OffscreenCanvas === 'function',
      serviceWorkerAPI: window.isSecureContext === true && 'serviceWorker' in nav,
      fileAPI: typeof window.File === 'function' && typeof window.Blob === 'function',
      clipboardWrite: !!nav.clipboard && typeof nav.clipboard.writeText === 'function',
      onlineHint: nav.onLine !== false
    });
  }
  Object.defineProperty(window, 'VisionScaleCapabilities', {
    value: Object.freeze({ current: capabilities }), writable: false, configurable: false
  });
  function refresh() {
    var state = capabilities();
    var root = document.documentElement;
    root.setAttribute('data-touch', state.touch ? 'true' : 'false');
    root.setAttribute('data-reduced-motion', state.reducedMotion ? 'true' : 'false');
    root.setAttribute('data-online-hint', state.onlineHint ? 'true' : 'false');
  }
  refresh();
  window.addEventListener('online', refresh);
  window.addEventListener('offline', refresh);
  if (typeof window.matchMedia === 'function') {
    ['(any-pointer: coarse)', '(any-pointer: fine)', '(prefers-reduced-motion: reduce)'].forEach(function (query) {
      var media = window.matchMedia(query);
      if (media.addEventListener) media.addEventListener('change', refresh);
      else if (media.addListener) media.addListener(refresh);
    });
  }
})();
