// admin_locks.js - Locks / Clients / Operations admin

class LocksAdmin {
    constructor() {
        this.init();
    }

    init() {
        this.setup();
        this.loadAll();
    }

    setup() {
        document.getElementById('refreshLocks').addEventListener('click', () => this.loadLocks());
        document.getElementById('clearLocks').addEventListener('click', () => this.clearLocks());
    }

    async fetchJson(path, options = {}) {
        try {
            const res = await fetch(path, {
                headers: {'Content-Type': 'application/json'},
                ...options
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.message || 'Request failed');
            return data;
        } catch (err) {
            this.showToast(err.message || 'Network error', 'error');
            console.error(err);
            throw err;
        }
    }

    async loadAll() {
        await Promise.allSettled([this.loadLocks(), this.loadClients(), this.loadOperations()]);
    }

    async loadLocks() {
        const list = document.getElementById('locksList');
        list.innerHTML = '<div class="loading">Loading locks...</div>';
        try {
            const data = await this.fetchJson('/api/locks');
            if (!data || !data.locks || data.count === 0) {
                list.innerHTML = '<div class="loading">No active locks</div>';
                return;
            }
            const html = Object.entries(data.locks).map(([filename, info]) => `
                <div class="lock-item">
                    <div class="item-info">
                        <div class="item-name">${filename}</div>
                        <div class="item-details">
                            <span>Type: ${info.type}</span>
                            <span>Holders: ${info.holders.length}</span>
                            <span>${info.holders.join(', ') || '—'}</span>
                            ${typeof info.remaining_seconds === 'number' ? `<span>Expires in: ${info.remaining_seconds}s</span>` : ''}
                        </div>
                    </div>
                    <div class="item-badge ${info.type === 'shared' ? 'badge-shared' : 'badge-exclusive'}">${info.type}</div>
                </div>
            `).join('');
            list.innerHTML = html;
            this.showToast('Locks refreshed', 'success');
        } catch (err) {
            list.innerHTML = '<div class="loading">Failed to load locks</div>';
        }
    }

    async loadClients() {
        const el = document.getElementById('clientsList');
        el.innerHTML = '<div class="loading">Loading clients...</div>';
        try {
            const data = await this.fetchJson('/api/clients');
            if (!data || data.active === 0) {
                el.innerHTML = '<div class="loading">No active clients</div>';
                return;
            }
            const html = data.active_clients.map(id => `
                <div class="client-item">
                    <div class="item-info">
                        <div class="item-name">${id}</div>
                        <div class="item-details">
                            <span>Connected</span>
                            <span>Total connections: ${data.total_connections}</span>
                        </div>
                    </div>
                    <div class="item-badge badge-shared">Active</div>
                </div>
            `).join('');
            el.innerHTML = html;
        } catch (err) {
            el.innerHTML = '<div class="loading">Failed to load clients</div>';
        }
    }

    async loadOperations() {
        const el = document.getElementById('operationsLog');
        el.innerHTML = '<div class="loading">Loading operations...</div>';
        try {
            const data = await this.fetchJson('/api/operations');
            if (!data || !data.recent || data.recent.length === 0) {
                el.innerHTML = '<div class="loading">No recent operations</div>';
                return;
            }
            const entries = data.recent.slice().reverse().map(op => `
                <div class="operation-entry">
                    <div class="operation-timestamp">${new Date(op.timestamp).toLocaleString()}</div>
                    <div class="operation-client">${op.client_id || 'N/A'}</div>
                    <div class="operation-action">${op.action || 'N/A'}</div>
                    <div class="operation-file">${op.filename || 'N/A'}</div>
                    <div class="operation-status ${op.status === 'ok' ? 'status-ok' : 'status-error'}">${op.status || 'N/A'}</div>
                </div>
            `).join('');
            el.innerHTML = entries;
        } catch (err) {
            el.innerHTML = '<div class="loading">Failed to load operations</div>';
        }
    }

    async clearLocks() {
        if (!confirm('Clear all locks? This may affect active clients.')) return;
        try {
            this.showLoading();
            const res = await this.fetchJson('/api/clear-locks', { method: 'POST' });
            this.hideLoading();
            this.showToast(res.message || 'Locks cleared', 'success');
            this.loadAll();
        } catch (err) {
            this.hideLoading();
            this.showToast('Failed to clear locks', 'error');
        }
    }

    showToast(message, type='info') {
        const container = document.getElementById('toastContainer');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.innerHTML = `<i class="fas fa-info-circle"></i><span>${message}</span>`;
        container.appendChild(toast);
        setTimeout(()=> toast.classList.add('show'), 50);
        setTimeout(()=> { toast.classList.remove('show'); setTimeout(()=>toast.remove(),300); }, 3500);
    }

    showLoading() { document.getElementById('loadingOverlay').classList.add('show'); }
    hideLoading() { document.getElementById('loadingOverlay').classList.remove('show'); }

}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    window.locksAdmin = new LocksAdmin();
});
