// Main Admin Dashboard JS (Server Overview + Files Only)

class MainAdmin {
    constructor() {
        this.interval = null;
        this.refreshTime = 5000;
        this.init();
    }

    init() {
        this.addListeners();
        this.loadStats();
        this.startAutoRefresh();
    }

    addListeners() {
        document.getElementById("refreshFiles").addEventListener("click", () => this.loadFiles());
        document.getElementById("clearFiles").addEventListener("click", () => this.clearFiles());

        document.getElementById("autoRefresh").addEventListener("change", e => {
            if (e.target.checked) this.startAutoRefresh();
            else this.stopAutoRefresh();
        });
    }

    async request(url, options = {}) {
        try {
            const res = await fetch(url, {
                headers: { "Content-Type": "application/json" },
                ...options
            });

            const data = await res.json();
            if (!res.ok) throw new Error(data.message || "Request Failed");
            return data;

        } catch (e) {
            this.toast("Request Failed", "error");
            throw e;
        }
    }

    async loadStats() {
        try {
            const stats = await this.request("/api/stats");

            document.getElementById("uptime").textContent = stats.server_info.uptime.split(".")[0];
            document.getElementById("totalOperations").textContent = stats.operations.total;
            document.getElementById("totalFiles").textContent = stats.files.count;

            this.updateFilesList(stats.files);

        } catch (e) {
            this.toast("Failed to load stats", "error");
        }
    }

    updateFilesList(filesData) {
        const el = document.getElementById("filesList");

        if (filesData.count === 0) {
            el.innerHTML = `<div class="loading">No Files</div>`;
            return;
        }

        el.innerHTML = Object.entries(filesData.files).map(([name, info]) => `
            <div class="file-item">
                <div class="item-info">
                    <div class="item-name">${name}</div>
                    <div class="item-details">
                        <span>Version: ${info.version}</span>
                        <span>${info.size} bytes</span>
                        <span>${new Date(info.timestamp).toLocaleString()}</span>
                    </div>
                </div>

                <div class="item-actions">
                    <a class="btn btn-secondary" href="/api/files/${encodeURIComponent(name)}/download">
                        <i class="fas fa-download"></i> Download
                    </a>
                </div>
            </div>
        `).join("");
    }

    async loadFiles() {
        try {
            const files = await this.request("/api/files");
            this.updateFilesList(files);
            this.toast("Files refreshed", "success");
        } catch (_) {
            this.toast("Could not load files", "error");
        }
    }

    async clearFiles() {
        if (!confirm("Delete ALL files?")) return;

        try {
            this.showLoader();
            const result = await this.request("/api/clear-files", { method: "POST" });
            this.hideLoader();
            this.toast(result.message, "success");
            this.loadStats();

        } catch (_) {
            this.hideLoader();
            this.toast("Failed to clear files", "error");
        }
    }

    startAutoRefresh() {
        this.stopAutoRefresh();
        this.interval = setInterval(() => this.loadStats(), this.refreshTime);
    }

    stopAutoRefresh() {
        if (this.interval) clearInterval(this.interval);
    }

    showLoader() {
        document.getElementById("loadingOverlay").classList.add("show");
    }

    hideLoader() {
        document.getElementById("loadingOverlay").classList.remove("show");
    }

    toast(msg, type = "info") {
        const box = document.getElementById("toastContainer");
        const t = document.createElement("div");
        t.className = `toast ${type}`;
        t.innerHTML = `<i class="fas fa-info-circle"></i><span>${msg}</span>`;
        box.appendChild(t);
        setTimeout(() => t.classList.add("show"), 100);
        setTimeout(() => { t.classList.remove("show"); setTimeout(() => t.remove(), 300) }, 3000);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    new MainAdmin();
});
