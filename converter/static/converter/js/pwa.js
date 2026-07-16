// 📱 HimigTube PWA (Progressive Web App) Functionality
// Install prompt and service worker registration

let deferredPrompt;
let installButton;

// Check if PWA is already installed
function isPWAInstalled() {
    return window.matchMedia('(display-mode: standalone)').matches || 
           window.navigator.standalone === true;
}

// Check if device is mobile
function isMobileDevice() {
    return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent) ||
           window.innerWidth <= 768;
}

// Add permanent install button to header (mobile only)
function addInstallButton() {
    if (isPWAInstalled() || !isMobileDevice()) return;
    
    const header = document.querySelector('.header');
    if (!header || document.getElementById('pwa-install-header-btn')) return;
    
    const installBtn = document.createElement('button');
    installBtn.id = 'pwa-install-header-btn';
    installBtn.className = 'pwa-header-install-btn';
    installBtn.innerHTML = '📲 Install App';
    installBtn.title = 'Install HimigTube as an app';
    
    installBtn.addEventListener('click', () => {
        // Only trigger native browser prompt
        if (deferredPrompt) {
            installPWA();
        }
        // If no prompt available, browser will show install option in menu/address bar automatically
    });
    
    header.appendChild(installBtn);
}

// Show install banner (mobile only)
function showInstallBanner() {
    if (isPWAInstalled() || !isMobileDevice()) return;
    
    const banner = document.createElement('div');
    banner.id = 'pwa-install-banner';
    banner.className = 'pwa-banner animate-slide-down';
    banner.innerHTML = `
        <div class="pwa-banner-content">
            <div class="pwa-icon">📱</div>
            <div class="pwa-text">
                <h4>Install HimigTube App</h4>
                <p>Get faster access! Install HimigTube as an app on your device.</p>
            </div>
            <div class="pwa-buttons">
                <button id="pwa-install-btn" class="pwa-install-btn">📲 Install</button>
                <button id="pwa-close-btn" class="pwa-close-btn">✕</button>
            </div>
        </div>
    `;
    
    document.body.appendChild(banner);
    
    // Add event listeners
    document.getElementById('pwa-install-btn').addEventListener('click', installPWA);
    document.getElementById('pwa-close-btn').addEventListener('click', () => {
        banner.remove();
        localStorage.setItem('pwa-banner-dismissed', Date.now());
    });
}

async function installPWA() {
    if (!deferredPrompt) {
        // No native prompt available - browser will show it when criteria are met
        return;
    }
    
    // Show the install prompt
    deferredPrompt.prompt();
    
    // Wait for the user to respond to the prompt
    const { outcome } = await deferredPrompt.userChoice;
    
    if (outcome === 'accepted') {
        console.log('🎉 HimigTube PWA installed successfully!');
        // Remove banner and button
        const banner = document.getElementById('pwa-install-banner');
        const headerBtn = document.getElementById('pwa-install-header-btn');
        if (banner) banner.remove();
        if (headerBtn) headerBtn.remove();
    }
    
    // Clear the deferredPrompt
    deferredPrompt = null;
}

// Listen for beforeinstallprompt event
window.addEventListener('beforeinstallprompt', (e) => {
    // Prevent the mini-infobar from appearing on mobile
    e.preventDefault();
    
    // Save the event so it can be triggered later
    deferredPrompt = e;
    
    // Check if this is a first-time user
    const isFirstTime = !localStorage.getItem('pwa-banner-dismissed') && !localStorage.getItem('pwa-first-visit');
    
    // Check if banner was recently dismissed
    const dismissed = localStorage.getItem('pwa-banner-dismissed');
    const daysSinceDismissed = dismissed ? (Date.now() - parseInt(dismissed)) / (1000 * 60 * 60 * 24) : 999;
    
    if (isFirstTime) {
        // For first-time users, show immediately with a more prominent prompt
        localStorage.setItem('pwa-first-visit', Date.now());
        setTimeout(showFirstTimeInstallPrompt, 1000); // Show after 1 second for first-timers
    } else if (daysSinceDismissed > 3) {
        // For returning users, show banner if not dismissed recently (wait 3 days)
        setTimeout(showInstallBanner, 3000); // Show after 3 seconds
    }
});

// Show prominent install prompt for first-time users (mobile only)
function showFirstTimeInstallPrompt() {
    if (isPWAInstalled() || !isMobileDevice()) return;
    
    const prompt = document.createElement('div');
    prompt.id = 'pwa-first-time-prompt';
    prompt.className = 'pwa-first-time-modal animate-fade-in';
    prompt.innerHTML = `
        <div class="pwa-first-time-content">
            <div class="pwa-first-time-header">
                <div class="pwa-welcome-icon">🎉</div>
                <h2>Welcome to HimigTube!</h2>
                <p>Install our app for the best experience</p>
            </div>
            <div class="pwa-benefits">
                <div class="benefit-item">
                    <span class="benefit-icon">⚡</span>
                    <span>Faster loading</span>
                </div>
                <div class="benefit-item">
                    <span class="benefit-icon">📱</span>
                    <span>Works offline</span>
                </div>
                <div class="benefit-item">
                    <span class="benefit-icon">🏠</span>
                    <span>Home screen access</span>
                </div>
            </div>
            <div class="pwa-first-time-buttons">
                <button id="pwa-first-install-btn" class="pwa-primary-btn">
                    📲 Install HimigTube
                </button>
                <button id="pwa-first-later-btn" class="pwa-secondary-btn">
                    Maybe Later
                </button>
            </div>
        </div>
    `;
    
    document.body.appendChild(prompt);
    
    // Add event listeners
    document.getElementById('pwa-first-install-btn').addEventListener('click', () => {
        installPWA();
        prompt.remove();
    });
    
    document.getElementById('pwa-first-later-btn').addEventListener('click', () => {
        prompt.remove();
        localStorage.setItem('pwa-banner-dismissed', Date.now());
    });
    
    // Close on backdrop click
    prompt.addEventListener('click', (e) => {
        if (e.target === prompt) {
            prompt.remove();
            localStorage.setItem('pwa-banner-dismissed', Date.now());
        }
    });
}

// Listen for app installed event
window.addEventListener('appinstalled', () => {
    console.log('🎉 HimigTube PWA was installed successfully!');
    
    // Remove banner and button if still visible
    const banner = document.getElementById('pwa-install-banner');
    const headerBtn = document.getElementById('pwa-install-header-btn');
    if (banner) banner.remove();
    if (headerBtn) headerBtn.remove();
    
    // Clear dismissed flag
    localStorage.removeItem('pwa-banner-dismissed');
    
    // Show success message
    showInstallSuccessMessage();
});

// Show success message after installation
function showInstallSuccessMessage() {
    const message = document.createElement('div');
    message.className = 'pwa-success-message animate-fade-in';
    message.innerHTML = `
        <div class="success-content">
            <div class="success-icon">🎉</div>
            <h4>HimigTube Installed!</h4>
            <p>You can now access HimigTube from your home screen!</p>
        </div>
    `;
    
    document.body.appendChild(message);
    
    // Remove after 5 seconds
    setTimeout(() => {
        message.classList.add('animate-fade-out');
        setTimeout(() => message.remove(), 300);
    }, 5000);
}

// Register service worker
if ('serviceWorker' in navigator) {
    window.addEventListener('load', async () => {
        try {
            // Use absolute path from root so it works in both dev and production
            const swPath = '/static/converter/js/sw.js';
            const registration = await navigator.serviceWorker.register(swPath, { scope: '/' });
            console.log('🔧 Service Worker registered:', registration.scope);
        } catch (error) {
            // SW failing is non-fatal — app still works without it
            console.log('ℹ️ Service Worker not registered (non-fatal):', error.message);
        }
    });
}

// Initialize PWA functionality when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    // Add permanent install button to header (mobile only)
    setTimeout(addInstallButton, 1000);
    
    // Load PWA styles asynchronously
    if (!document.getElementById('pwa-styles')) {
        const link = document.createElement('link');
        link.id = 'pwa-styles';
        link.rel = 'stylesheet';
        link.href = '/static/converter/css/pwa-styles.css';
        link.media = 'all';
        document.head.appendChild(link);
    }
});
