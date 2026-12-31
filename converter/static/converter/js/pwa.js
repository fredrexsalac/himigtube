/**
 * HimigTube New Year 2027 — PWA Registration & Install Prompt
 */
(function () {
    'use strict';

    let deferredPrompt = null;
    const banner = document.getElementById('pwaInstallBanner');
    const installBtn = document.getElementById('pwaInstallBtn');
    const dismissBtn = document.getElementById('pwaDismissBtn');
    const offlinePill = document.getElementById('pwaOfflinePill');

    if ('serviceWorker' in navigator) {
        window.addEventListener('load', function () {
            navigator.serviceWorker.register('/static/converter/js/sw.js').catch(function () {});
        });
    }

    window.addEventListener('beforeinstallprompt', function (event) {
        event.preventDefault();
        deferredPrompt = event;
        if (banner && !localStorage.getItem('himigtube_pwa_dismissed')) {
            banner.classList.add('is-visible');
        }
    });

    if (installBtn) {
        installBtn.addEventListener('click', function () {
            if (!deferredPrompt) return;
            deferredPrompt.prompt();
            deferredPrompt.userChoice.finally(function () {
                deferredPrompt = null;
                if (banner) banner.classList.remove('is-visible');
            });
        });
    }

    if (dismissBtn && banner) {
        dismissBtn.addEventListener('click', function () {
            banner.classList.remove('is-visible');
            try {
                localStorage.setItem('himigtube_pwa_dismissed', '1');
            } catch (e) {}
        });
    }

    function updateOnlineState() {
        if (!offlinePill) return;
        offlinePill.classList.toggle('is-visible', !navigator.onLine);
    }

    window.addEventListener('online', updateOnlineState);
    window.addEventListener('offline', updateOnlineState);
    updateOnlineState();
})();
