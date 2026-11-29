/* Read-only retries; never replay writes or automatically upload files. */
(function () {
  'use strict';
  async function read(path, options) {
    options = options || {};
    var url = new URL(path, location.href);
    if (url.origin !== location.origin || url.username || url.password) throw new TypeError('Same-origin reads only');
    var signal = options.signal;
    for (var attempt = 0; attempt < 3; attempt++) {
      if (signal && signal.aborted) throw new DOMException('Cancelled', 'AbortError');
      var response;
      try {
        response = await fetch(url.href, {method:'GET', credentials:'same-origin', redirect:'error',
          cache:'no-store', headers:options.headers, signal:signal});
      } catch (error) {
        if (attempt === 2 || (signal && signal.aborted) || error.name !== 'TypeError') throw error;
      }
      if (response && (![502,503,504].includes(response.status) || attempt === 2)) return response;
      if (response && response.body) await response.body.cancel();
      await new Promise(function(resolve, reject) {
        function abort() { clearTimeout(timer); reject(new DOMException('Cancelled','AbortError')); }
        var timer = setTimeout(function() {
          if (signal) signal.removeEventListener('abort', abort);
          resolve();
        }, 500 * Math.pow(2, attempt));
        if (signal) {
          signal.addEventListener('abort', abort, {once:true});
          if (signal.aborted) { signal.removeEventListener('abort', abort); abort(); }
        }
      });
    }
  }
  Object.defineProperty(window,'VisionScaleNetwork',{value:Object.freeze({read:read}),writable:false,configurable:false});
})();
