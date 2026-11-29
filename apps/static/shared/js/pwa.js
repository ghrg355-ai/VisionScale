(function () {
  'use strict';
  if (!window.isSecureContext || !('serviceWorker' in navigator)) return;
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('/vision-sw.js', {scope:'/'}).catch(function () {
      // The normal website remains usable when registration is unavailable.
    });
  });
})();
