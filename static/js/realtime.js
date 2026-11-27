/**
 * Kaveri Foods Order-to-Audit ERP — Enterprise Real-Time Synchronization Client (Phase F2.3)
 * Features:
 * - Unified Multiplexed WebSocket connection (/ws/erp/) with role-based channel subscriptions
 * - Backward compatibility with /ws/masters/products/
 * - Resilient connection manager with exponential backoff & jitter
 * - PWA app-resume & network recovery listeners (visibilitychange, online)
 * - Conflict detection banner on active edit forms without destructive overwrites
 * - Multi-module DOM updaters (Dashboard KPIs, Products, Customers, Suppliers, Imports)
 * - Deduplication & out-of-order event protection (event_id & record_version)
 * - Connection status indicator (Live Sync, Reconnecting, Offline)
 * - Zero external CDN dependencies
 */

(function () {
  'use strict';

  class RealtimeSyncManager {
    constructor() {
      this.ws = null;
      this.reconnectAttempts = 0;
      this.maxReconnectAttempts = 20;
      this.baseDelayMs = 1000;
      this.maxDelayMs = 30000;
      this.reconnectTimer = null;
      this.heartbeatTimer = null;
      this.processedEventIds = new Set();
      this.recordVersions = new Map();
      this.maxHistorySize = 500;
      this.isManuallyClosed = false;

      // Status DOM elements
      this.pillEl = null;
      this.dotEl = null;
      this.textEl = null;

      document.addEventListener('DOMContentLoaded', () => {
        this.initDOMRefs();
        this.initFormConflictGuard();
        this.initPWAResumeListeners();
        this.connect();
      });
    }

    initDOMRefs() {
      this.pillEl = document.getElementById('realtime-status-pill');
      this.dotEl = document.getElementById('realtime-status-dot');
      this.textEl = document.getElementById('realtime-status-text');
    }

    initPWAResumeListeners() {
      // Reconnect immediately when user brings PWA / tab back to foreground
      document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') {
          if (!this.ws || this.ws.readyState === WebSocket.CLOSED || this.ws.readyState === WebSocket.CLOSING) {
            this.reconnectAttempts = 0;
            this.connect();
          }
        }
      });

      // Reconnect when mobile network reconnects
      window.addEventListener('online', () => {
        this.reconnectAttempts = 0;
        this.connect();
      });

      // Update UI if network drops
      window.addEventListener('offline', () => {
        this.setStatus('offline', 'Network Offline');
      });
    }

    initFormConflictGuard() {
      // Track input changes to detect dirty state
      document.addEventListener('input', (e) => {
        const form = e.target.closest('form[data-record-id]');
        if (form) {
          form.setAttribute('data-is-dirty', 'true');
        }
      });
    }

    setStatus(state, detail = '') {
      if (!this.pillEl || !this.dotEl || !this.textEl) {
        this.initDOMRefs();
      }
      if (!this.pillEl) return;

      this.pillEl.className = 'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-mono border transition-all duration-300 ';

      if (state === 'connected') {
        this.pillEl.className += 'bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 border-emerald-500/20';
        this.dotEl.className = 'w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse';
        this.textEl.textContent = 'Live Sync';
        this.pillEl.title = 'Real-time WebSocket connected and receiving plant updates';
      } else if (state === 'reconnecting') {
        this.pillEl.className += 'bg-amber-500/10 text-amber-800 dark:text-amber-300 border-amber-500/20';
        this.dotEl.className = 'w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse';
        this.textEl.textContent = detail ? `Sync: ${detail}` : 'Reconnecting...';
        this.pillEl.title = 'Reconnecting to real-time sync service...';
      } else if (state === 'connecting') {
        this.pillEl.className += 'bg-surface-2 text-ink-muted border-line';
        this.dotEl.className = 'w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse';
        this.textEl.textContent = 'Connecting...';
      } else {
        // Offline / Disconnected
        this.pillEl.className += 'bg-surface-2 text-ink-muted border-line';
        this.dotEl.className = 'w-1.5 h-1.5 rounded-full bg-slate-400';
        this.textEl.textContent = detail || 'Offline';
        this.pillEl.title = 'Real-time sync offline. Changes will update on manual refresh.';
      }
    }

    getWebSocketUrl() {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const host = window.location.host;
      return `${protocol}//${host}/ws/erp/`;
    }

    connect() {
      if (this.isManuallyClosed) return;
      if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
        return;
      }

      const url = this.getWebSocketUrl();
      this.setStatus('connecting');

      try {
        this.ws = new WebSocket(url);
      } catch (err) {
        console.warn('[RealtimeSync] WebSocket init error:', err);
        this.scheduleReconnect();
        return;
      }

      this.ws.onopen = () => {
        this.reconnectAttempts = 0;
        this.setStatus('connected');
        this.startHeartbeat();
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          this.handleIncomingMessage(data);
        } catch (e) {
          console.warn('[RealtimeSync] Invalid JSON payload:', event.data);
        }
      };

      this.ws.onclose = (event) => {
        this.stopHeartbeat();
        if (event.code === 4001 || event.code === 4003) {
          // Authentication failure or permission denied
          this.setStatus('offline', 'Auth Required');
          return;
        }
        if (!this.isManuallyClosed) {
          this.scheduleReconnect();
        } else {
          this.setStatus('offline');
        }
      };

      this.ws.onerror = () => {
        // Onclose handles reconnection
      };
    }

    startHeartbeat() {
      this.stopHeartbeat();
      this.heartbeatTimer = setInterval(() => {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
          this.ws.send(JSON.stringify({ action: 'ping' }));
        }
      }, 30000);
    }

    stopHeartbeat() {
      if (this.heartbeatTimer) {
        clearInterval(this.heartbeatTimer);
        this.heartbeatTimer = null;
      }
    }

    scheduleReconnect() {
      if (this.reconnectTimer) return;
      this.reconnectAttempts++;

      if (this.reconnectAttempts > this.maxReconnectAttempts) {
        this.setStatus('offline');
        return;
      }

      const exponential = this.baseDelayMs * Math.pow(1.5, this.reconnectAttempts - 1);
      const jitter = Math.floor(Math.random() * 500);
      const delay = Math.min(exponential + jitter, this.maxDelayMs);

      this.setStatus('reconnecting', `${Math.round(delay / 1000)}s`);

      this.reconnectTimer = setTimeout(() => {
        this.reconnectTimer = null;
        this.connect();
      }, delay);
    }

    handleIncomingMessage(payload) {
      if (payload.type === 'pong' || payload.type === 'connection_established') {
        return;
      }

      // 1. Deduplication check
      const eventId = payload.event_id;
      if (eventId) {
        if (this.processedEventIds.has(eventId)) {
          return;
        }
        this.processedEventIds.add(eventId);
        if (this.processedEventIds.size > this.maxHistorySize) {
          const firstKey = this.processedEventIds.values().next().value;
          this.processedEventIds.delete(firstKey);
        }
      }

      // 2. Out-of-order check
      const recordId = payload.record_id;
      const recordVersion = payload.record_version;
      if (recordId && recordVersion) {
        const lastVersion = this.recordVersions.get(recordId);
        if (lastVersion && lastVersion > recordVersion) {
          return;
        }
        this.recordVersions.set(recordId, recordVersion);
      }

      // 3. Broadcast custom event for decoupled components
      window.dispatchEvent(new CustomEvent('kaveri:realtime', { detail: payload }));

      // 4. Form Conflict Guard Check
      this.checkFormConflict(payload);

      // 5. Targeted Module Dispatchers
      const mod = payload.module;
      if (mod === 'dashboard') {
        this.updateDashboardKPIs(payload);
      } else if (mod === 'product') {
        this.updateProductUI(payload);
      } else if (mod === 'customer') {
        this.updateCustomerUI(payload);
      } else if (mod === 'supplier') {
        this.updateSupplierUI(payload);
      } else if (mod === 'import') {
        this.updateImportUI(payload);
      } else if (mod === 'notification') {
        this.updateNotificationUI(payload);
      } else if (mod === 'user') {
        this.updateUserUI(payload);
      } else if (['category', 'uom', 'pricing', 'gst'].includes(mod)) {
        this.updateGenericMasterUI(payload);
      }
    }

    checkFormConflict(payload) {
      const recordId = payload.record_id;
      const module = payload.module;
      if (!recordId) return;

      const activeForm = document.querySelector(`form[data-record-id="${recordId}"]`);
      if (!activeForm) return;

      // Ensure module matches if specified on the form
      const formModule = activeForm.getAttribute('data-module');
      if (formModule && formModule !== module) return;

      // Existing conflict banner?
      if (document.getElementById('form-conflict-banner')) return;

      const isDirty = activeForm.getAttribute('data-is-dirty') === 'true';
      const warningText = isDirty
        ? `<strong>Concurrent Edit Warning:</strong> Another user just updated this ${module} record. Your unsaved modifications have been preserved. Please review changes before submitting.`
        : `<strong>Record Updated:</strong> This ${module} record was updated in another session. Please reload or review current values before modifying.`;

      const banner = document.createElement('div');
      banner.id = 'form-conflict-banner';
      banner.className = 'mb-4 p-3 bg-amber-500/10 border border-amber-500/30 text-amber-900 dark:text-amber-200 rounded-lg text-xs flex items-center justify-between shadow-sm animate-pulse';
      banner.innerHTML = `
        <div class="flex items-center gap-2">
          <svg class="w-4 h-4 text-amber-600 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <span>${warningText}</span>
        </div>
        <div class="flex items-center gap-2">
          <button type="button" onclick="this.closest('#form-conflict-banner').remove()" class="px-2.5 py-1 text-[11px] font-semibold rounded bg-surface hover:bg-surface-2 text-ink border border-line">
            Dismiss
          </button>
        </div>
      `;

      activeForm.insertBefore(banner, activeForm.firstChild);
    }

    async updateDashboardKPIs(payload) {
      const kpiContainer = document.getElementById('kpi-products');
      if (!kpiContainer) return;

      try {
        const res = await fetch('/api/v1/masters/dashboard/metrics/', {
          headers: { 'Accept': 'application/json' },
        });
        if (!res.ok) return;
        const metrics = await res.json();

        const updateEl = (id, val) => {
          const el = document.getElementById(id);
          if (el && el.textContent !== String(val)) {
            el.textContent = val;
            el.classList.add('text-emerald-600', 'transition-colors');
            setTimeout(() => el.classList.remove('text-emerald-600'), 1500);
          }
        };

        updateEl('kpi-products', metrics.products);
        updateEl('kpi-active-products', `${metrics.active_products} active SKUs`);
        updateEl('kpi-customers', metrics.customers);
        updateEl('kpi-suppliers', metrics.suppliers);
        updateEl('kpi-pricing', metrics.pricing_rules);
        updateEl('kpi-tax', `${metrics.tax_rules} active GST HSNs`);
      } catch (err) {
        console.warn('[RealtimeSync] KPI update failed:', err);
      }
    }

    updateProductUI(payload) {
      const recordId = payload.record_id;
      const action = payload.action;

      if (action === 'batch_update') {
        this.showToast('Product catalog updated via bulk batch import.');
        return;
      }

      // Product Detail View
      const detailContainer = document.getElementById('product-detail-view');
      if (detailContainer) {
        const currentId = detailContainer.getAttribute('data-product-id');
        if (currentId === String(recordId)) {
          this.showToast(`Product #${recordId} was modified. Updating details...`);
          this.fetchAndApplyProductDetail(recordId);
          return;
        }
      }

      // Product List View
      const tableBody = document.getElementById('product-table-body');
      if (tableBody) {
        const existingRow = document.getElementById(`product-row-${recordId}`);
        if (existingRow) {
          this.fetchAndApplyProductRow(recordId, existingRow, action);
        } else if (action === 'create') {
          this.fetchAndInsertProductRow(recordId, tableBody);
        }
      }
    }

    async fetchAndApplyProductRow(recordId, rowEl, action) {
      try {
        const res = await fetch(`/api/v1/masters/products/${recordId}/`, {
          headers: { 'Accept': 'application/json' },
        });
        if (!res.ok) return;
        const prod = await res.json();

        const nameEl = rowEl.querySelector('.product-row-name');
        if (nameEl) nameEl.textContent = prod.name;

        const priceEl = rowEl.querySelector('.product-row-price');
        if (priceEl) priceEl.textContent = `₹${prod.standard_price}`;

        const statusEl = rowEl.querySelector('.product-row-status');
        if (statusEl) {
          if (prod.is_active) {
            statusEl.className = 'product-row-status px-2.5 py-0.5 rounded-full text-[10px] font-medium bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800';
            statusEl.textContent = 'Active';
          } else {
            statusEl.className = 'product-row-status px-2.5 py-0.5 rounded-full text-[10px] font-medium bg-surface-2 text-ink-muted border border-line';
            statusEl.textContent = 'Inactive';
          }
        }

        rowEl.classList.remove('bg-emerald-50', 'dark:bg-emerald-950/30', 'ring-1', 'ring-emerald-500');
        void rowEl.offsetWidth;
        rowEl.classList.add('bg-emerald-50', 'dark:bg-emerald-950/30', 'ring-1', 'ring-emerald-500', 'transition-all', 'duration-700');
        setTimeout(() => {
          rowEl.classList.remove('bg-emerald-50', 'dark:bg-emerald-950/30', 'ring-1', 'ring-emerald-500');
        }, 2200);
      } catch (err) {
        console.warn('[RealtimeSync] Could not update product row:', err);
      }
    }

    async fetchAndInsertProductRow(recordId, tableBody) {
      try {
        const res = await fetch(`/api/v1/masters/products/${recordId}/`, {
          headers: { 'Accept': 'application/json' },
        });
        if (!res.ok) return;
        const prod = await res.json();

        const tr = document.createElement('tr');
        tr.id = `product-row-${prod.id}`;
        tr.className = 'hover:bg-surface-2/60 transition-colors bg-emerald-50 dark:bg-emerald-950/30 ring-1 ring-emerald-500';

        const statusHtml = prod.is_active
          ? `<span class="product-row-status px-2.5 py-0.5 rounded-full text-[10px] font-medium bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">Active</span>`
          : `<span class="product-row-status px-2.5 py-0.5 rounded-full text-[10px] font-medium bg-surface-2 text-ink-muted border border-line">Inactive</span>`;

        tr.innerHTML = `
          <td class="py-3 px-4 font-mono font-bold text-[#164e3b] dark:text-emerald-400">
            <a href="/masters/products/${prod.id}/" class="hover:underline">${prod.code}</a>
          </td>
          <td class="py-3 px-4 font-medium text-ink product-row-name">${prod.name}</td>
          <td class="py-3 px-4 text-ink-muted">${prod.category ? prod.category.name : '-'}</td>
          <td class="py-3 px-4 font-mono text-ink-muted">${prod.product_type_display || prod.product_type}</td>
          <td class="py-3 px-4 font-mono">${prod.base_uom ? prod.base_uom.symbol : '-'}</td>
          <td class="py-3 px-4 font-mono text-ink-muted">${prod.hsn_code || '-'}</td>
          <td class="py-3 px-4 text-right font-mono font-semibold text-ink product-row-price">₹${prod.standard_price}</td>
          <td class="py-3 px-4 text-center">${statusHtml}</td>
          <td class="py-3 px-4 text-right">
            <a href="/masters/products/${prod.id}/" class="px-2.5 py-1 text-[11px] font-semibold rounded bg-surface hover:bg-surface-2 text-ink border border-line">View</a>
          </td>
        `;

        if (tableBody.firstChild) {
          tableBody.insertBefore(tr, tableBody.firstChild);
        } else {
          tableBody.appendChild(tr);
        }

        setTimeout(() => {
          tr.classList.remove('bg-emerald-50', 'dark:bg-emerald-950/30', 'ring-1', 'ring-emerald-500');
        }, 2500);

        this.showToast(`New Product SKU '${prod.code}' added.`);
      } catch (err) {
        console.warn('[RealtimeSync] Could not insert new product row:', err);
      }
    }

    async fetchAndApplyProductDetail(recordId) {
      try {
        const res = await fetch(`/api/v1/masters/products/${recordId}/`, {
          headers: { 'Accept': 'application/json' },
        });
        if (!res.ok) return;
        const prod = await res.json();

        const titleEl = document.getElementById('product-detail-name');
        if (titleEl) titleEl.textContent = prod.name;

        const priceEl = document.getElementById('product-detail-standard-price');
        if (priceEl) priceEl.textContent = `₹${prod.standard_price}`;

        const costEl = document.getElementById('product-detail-standard-cost');
        if (costEl) costEl.textContent = `₹${prod.standard_cost}`;

        const statusEl = document.getElementById('product-detail-status');
        if (statusEl) {
          if (prod.is_active) {
            statusEl.className = 'px-2.5 py-0.5 rounded-full text-[11px] font-medium bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800';
            statusEl.textContent = 'Active';
          } else {
            statusEl.className = 'px-2.5 py-0.5 rounded-full text-[11px] font-medium bg-surface-2 text-ink-muted border border-line';
            statusEl.textContent = 'Inactive';
          }
        }
      } catch (err) {
        console.warn('[RealtimeSync] Product detail update error:', err);
      }
    }

    updateCustomerUI(payload) {
      const recordId = payload.record_id;
      const row = document.getElementById(`customer-row-${recordId}`);
      if (row) {
        row.classList.add('bg-blue-50/50', 'dark:bg-blue-950/20', 'transition-all');
        setTimeout(() => row.classList.remove('bg-blue-50/50', 'dark:bg-blue-950/20'), 2000);
      }
      this.showToast(`Customer record #${recordId} ${payload.action}d.`);
    }

    updateSupplierUI(payload) {
      const recordId = payload.record_id;
      const row = document.getElementById(`supplier-row-${recordId}`);
      if (row) {
        row.classList.add('bg-amber-50/50', 'dark:bg-amber-950/20', 'transition-all');
        setTimeout(() => row.classList.remove('bg-amber-50/50', 'dark:bg-amber-950/20'), 2000);
      }
      this.showToast(`Supplier record #${recordId} ${payload.action}d.`);
    }

    updateImportUI(payload) {
      if (payload.action === 'import_complete') {
        const extra = payload.data || {};
        this.showToast(`Bulk Import finished: ${extra.successful_rows || 0} rows imported in ${extra.category || 'master'}.`);
      } else if (payload.action === 'rollback') {
        this.showToast(`Import batch #${payload.record_id} was rolled back.`);
      }
    }

    updateNotificationUI(payload) {
      const badge = document.getElementById('notification-badge');
      if (badge) {
        badge.classList.remove('hidden');
        badge.classList.add('animate-pulse');
      }
      if (payload.data && payload.data.message) {
        this.showToast(payload.data.message);
      }
    }

    updateUserUI(payload) {
      this.showToast(`User account #${payload.record_id} was updated.`);
    }

    updateGenericMasterUI(payload) {
      const name = payload.extra && payload.extra.name ? payload.extra.name : `#${payload.record_id}`;
      this.showToast(`${payload.module.toUpperCase()} ${payload.action}: ${name}`);
    }

    showToast(message) {
      const container = document.getElementById('toast-container');
      if (!container) return;

      const toast = document.createElement('div');
      toast.className = 'p-3 bg-surface border border-line rounded-lg shadow-warm-lg text-xs flex items-center gap-2.5 pointer-events-auto transform transition-all duration-300 opacity-0 translate-y-2';
      toast.innerHTML = `
        <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse flex-shrink-0"></span>
        <span class="font-medium text-ink">${message}</span>
      `;

      container.appendChild(toast);
      requestAnimationFrame(() => {
        toast.classList.remove('opacity-0', 'translate-y-2');
      });

      setTimeout(() => {
        toast.classList.add('opacity-0', 'translate-y-2');
        setTimeout(() => toast.remove(), 350);
      }, 4000);
    }
  }

  // Instantiate singleton
  window.ERPRealtimeSync = new RealtimeSyncManager();
})();
