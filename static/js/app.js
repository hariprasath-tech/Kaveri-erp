/**
 * Kaveri Foods ERP - Core Application Script
 * - Theme management (Light / Dark / System)
 * - Motion preference & ?motion=off handling
 * - Service worker registration & update toast
 * - Network status monitoring (Online / Offline banner)
 * - Logout cache clearing coordination
 * - Global Escape key modal handler
 */

(function () {
  'use strict';

  // 1. Theme Management
  const ThemeManager = {
    init() {
      const stored = localStorage.getItem('kaveri-theme') || 'system';
      this.apply(stored);
    },
    apply(theme) {
      const root = document.documentElement;
      if (theme === 'dark' || (theme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
        root.classList.add('dark');
      } else {
        root.classList.remove('dark');
      }
      localStorage.setItem('kaveri-theme', theme);
    },
    set(theme) {
      this.apply(theme);
    },
    toggle() {
      const current = localStorage.getItem('kaveri-theme') || 'system';
      const next = current === 'dark' ? 'light' : 'dark';
      this.apply(next);
      return next;
    }
  };

  // 2. Motion Preference Management
  const MotionManager = {
    init() {
      const urlParams = new URLSearchParams(window.location.search);
      const forcedOff = urlParams.get('motion') === 'off';
      const stored = localStorage.getItem('kaveri-motion');
      const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

      if (forcedOff || stored === 'off' || prefersReduced) {
        document.documentElement.setAttribute('data-motion', 'off');
      } else {
        document.documentElement.removeAttribute('data-motion');
      }
    },
    isMotionEnabled() {
      return document.documentElement.getAttribute('data-motion') !== 'off';
    },
    set(mode) {
      if (mode === 'off') {
        document.documentElement.setAttribute('data-motion', 'off');
        localStorage.setItem('kaveri-motion', 'off');
      } else {
        document.documentElement.removeAttribute('data-motion');
        localStorage.setItem('kaveri-motion', 'on');
      }
      window.dispatchEvent(new CustomEvent('motion-preference-changed', { detail: { motion: mode } }));
      window.dispatchEvent(new CustomEvent('kaveri-motion-changed', { detail: { motion: mode } }));
    },
    toggle() {
      const isOff = document.documentElement.getAttribute('data-motion') === 'off';
      this.set(isOff ? 'on' : 'off');
    }
  };

  // 3. Service Worker & Update Toast
  const PWA = {
    registration: null,
    init() {
      if (!('serviceWorker' in navigator)) return;

      window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js', { credentials: 'same-origin' })
          .then((reg) => {
            this.registration = reg;
            console.log('[PWA] Service worker registered with scope:', reg.scope);

            // Listen for waiting service worker
            if (reg.waiting) {
              this.showUpdateToast(reg.waiting);
            }

            reg.addEventListener('updatefound', () => {
              const newWorker = reg.installing;
              if (!newWorker) return;

              newWorker.addEventListener('statechange', () => {
                if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                  this.showUpdateToast(newWorker);
                }
              });
            });
          })
          .catch((err) => {
            console.warn('[PWA] Service worker registration skipped:', err.message);
          });

        // Only reload if the update was explicitly triggered by user clicking the refresh button
        let refreshing = false;
        navigator.serviceWorker.addEventListener('controllerchange', () => {
          if (refreshing) return;
          if (window._pwaUserRequestedRefresh) {
            refreshing = true;
            window.location.reload();
          }
        });
      });
    },

    showUpdateToast(worker) {
      const toast = document.getElementById('pwa-update-toast');
      if (!toast) return;

      toast.classList.remove('hidden');
      const refreshBtn = toast.querySelector('[data-action="refresh"]');
      if (refreshBtn) {
        refreshBtn.onclick = () => {
          window._pwaUserRequestedRefresh = true;
          worker.postMessage({ type: 'SKIP_WAITING' });
        };
      }
    }
  };

  // 4. Offline / Online Banner & Topbar Sync
  const NetworkMonitor = {
    init() {
      const banner = document.getElementById('network-status-banner');
      const networkPill = document.getElementById('network-status-pill');
      const networkDot = document.getElementById('network-status-dot');
      const networkText = document.getElementById('network-status-text');

      const updateStatus = () => {
        const isOnline = navigator.onLine;
        if (!isOnline) {
          if (banner) {
            banner.classList.remove('hidden');
            banner.setAttribute('aria-hidden', 'false');
          }
          if (networkPill) {
            networkPill.className = 'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-mono border transition-all duration-300 bg-amber-50 dark:bg-amber-950/40 text-amber-800 dark:text-amber-300 border-amber-300 dark:border-amber-800';
            networkPill.title = 'Application is currently Offline. Local cached assets are active.';
          }
          if (networkDot) {
            networkDot.className = 'w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse';
          }
          if (networkText) {
            networkText.textContent = 'Offline';
          }
        } else {
          if (banner) {
            banner.classList.add('hidden');
            banner.setAttribute('aria-hidden', 'true');
          }
          if (networkPill) {
            networkPill.className = 'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-mono border transition-all duration-300 bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800';
            networkPill.title = 'Application Online. Plant network connected.';
          }
          if (networkDot) {
            networkDot.className = 'w-1.5 h-1.5 rounded-full bg-emerald-500';
          }
          if (networkText) {
            networkText.textContent = 'Online';
          }
        }
        window.dispatchEvent(new CustomEvent('kaveri-network-status', { detail: { online: isOnline } }));
      };

      window.addEventListener('online', updateStatus);
      window.addEventListener('offline', updateStatus);
      updateStatus();
    }
  };

  // 5. Logout Cache Purge
  const LogoutHandler = {
    init() {
      document.addEventListener('submit', (e) => {
        const form = e.target;
        if (form && form.matches('form[data-logout]')) {
          if (navigator.serviceWorker && navigator.serviceWorker.controller) {
            navigator.serviceWorker.controller.postMessage({ type: 'LOGOUT_PURGE' });
          }
        }
      });
    }
  };

  // 6. Global Escape handler for modals and dialogs
  const DialogDismiss = {
    init() {
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          // Look for open dialogs or sheets
          const openDialogs = document.querySelectorAll('[data-dialog-open="true"]');
          openDialogs.forEach((dialog) => {
            // Support Alpine.js binding
            if (window.Alpine && window.Alpine.$data) {
              try {
                window.Alpine.$data(dialog).open = false;
              } catch (_) {}
            }
            dialog.setAttribute('data-dialog-open', 'false');
          });
        }
      });
    }
  };

  // Expose global helpers
  window.Kaveri = {
    Theme: ThemeManager,
    Motion: MotionManager,
    PWA: PWA,
  };

  // Initialize all subsystems on DOMContentLoaded
  document.addEventListener('DOMContentLoaded', () => {
    ThemeManager.init();
    MotionManager.init();
    PWA.init();
    NetworkMonitor.init();
    LogoutHandler.init();
    DialogDismiss.init();
  });
})();
