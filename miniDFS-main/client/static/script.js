// miniDFS Web Interface JavaScript

class MiniDFSClient {
    constructor() {
        this.currentFilename = '';
        this.currentLock = null;
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.checkServerStatus();
        this.log('System initialized', 'info');
    }

    setupEventListeners() {
        // Lock management buttons
        document.getElementById('acquireSharedLock').addEventListener('click', () => {
            this.acquireLock('shared');
        });

        document.getElementById('acquireExclusiveLock').addEventListener('click', () => {
            this.acquireLock('exclusive');
        });

        document.getElementById('releaseLock').addEventListener('click', () => {
            this.releaseLock();
        });

        // File operations
        document.getElementById('readFile').addEventListener('click', () => {
            this.readFile();
        });

        document.getElementById('writeFile').addEventListener('click', () => {
            this.writeFile();
        });

        // Quick actions
        document.getElementById('testConnection').addEventListener('click', () => {
            this.checkServerStatus();
        });

        document.getElementById('demoWorkflow').addEventListener('click', () => {
            this.runDemoWorkflow();
        });

        document.getElementById('clearLog').addEventListener('click', () => {
            this.clearLog();
        });

        // Filename input
        document.getElementById('filename').addEventListener('input', (e) => {
            this.currentFilename = e.target.value.trim();
        });
    }

    async makeRequest(url, options = {}) {
        try {
            this.showLoading();
            const response = await fetch(url, {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            });
            
            const data = await response.json();
            this.hideLoading();
            
            if (!response.ok) {
                throw new Error(data.message || 'Request failed');
            }
            
            return data;
        } catch (error) {
            this.hideLoading();
            throw error;
        }
    }

    async acquireLock(lockType) {
        if (!this.currentFilename) {
            this.showToast('Please enter a filename first', 'warning');
            return;
        }

        try {
            const result = await this.makeRequest('/api/lock', {
                method: 'POST',
                body: JSON.stringify({
                    filename: this.currentFilename,
                    lock_type: lockType
                })
            });

            if (result.status === 'ok') {
                this.currentLock = { type: lockType, filename: this.currentFilename };
                this.updateLockStatus();
                this.log(`Acquired ${lockType} lock for ${this.currentFilename}`, 'success');
                this.showToast(`${lockType} lock acquired successfully`, 'success');
            } else {
                this.log(`Failed to acquire ${lockType} lock: ${result.message}`, 'error');
                this.showToast(`Failed to acquire lock: ${result.message}`, 'error');
            }
        } catch (error) {
            this.log(`Error acquiring lock: ${error.message}`, 'error');
            this.showToast(`Error: ${error.message}`, 'error');
        }
    }

    async releaseLock() {
        if (!this.currentLock) {
            this.showToast('No lock to release', 'warning');
            return;
        }

        try {
            const result = await this.makeRequest('/api/lock', {
                method: 'DELETE',
                body: JSON.stringify({
                    filename: this.currentLock.filename
                })
            });

            if (result.status === 'ok') {
                this.log(`Released ${this.currentLock.type} lock for ${this.currentLock.filename}`, 'success');
                this.showToast('Lock released successfully', 'success');
                this.currentLock = null;
                this.updateLockStatus();
            } else {
                this.log(`Failed to release lock: ${result.message}`, 'error');
                this.showToast(`Failed to release lock: ${result.message}`, 'error');
            }
        } catch (error) {
            this.log(`Error releasing lock: ${error.message}`, 'error');
            this.showToast(`Error: ${error.message}`, 'error');
        }
    }

    async readFile() {
        if (!this.currentFilename) {
            this.showToast('Please enter a filename first', 'warning');
            return;
        }

        try {
            const result = await this.makeRequest(`/api/files/${this.currentFilename}`);

            if (result.status === 'ok') {
                document.getElementById('fileContent').textContent = result.content;
                this.log(`Read file ${this.currentFilename} (v${result.version})`, 'success');
                this.showToast('File read successfully', 'success');
            } else {
                this.log(`Failed to read file: ${result.message}`, 'error');
                this.showToast(`Failed to read file: ${result.message}`, 'error');
            }
        } catch (error) {
            this.log(`Error reading file: ${error.message}`, 'error');
            this.showToast(`Error: ${error.message}`, 'error');
        }
    }

    async writeFile() {
        if (!this.currentFilename) {
            this.showToast('Please enter a filename first', 'warning');
            return;
        }

        const content = document.getElementById('fileContentInput').value;

        try {
            const result = await this.makeRequest(`/api/files/${this.currentFilename}`, {
                method: 'POST',
                body: JSON.stringify({ content })
            });

            if (result.status === 'ok') {
                this.log(`Wrote to file ${this.currentFilename} (v${result.version})`, 'success');
                this.showToast('File written successfully', 'success');
                // Clear the input after successful write
                document.getElementById('fileContentInput').value = '';
            } else {
                this.log(`Failed to write file: ${result.message}`, 'error');
                this.showToast(`Failed to write file: ${result.message}`, 'error');
            }
        } catch (error) {
            this.log(`Error writing file: ${error.message}`, 'error');
            this.showToast(`Error: ${error.message}`, 'error');
        }
    }

    async checkServerStatus() {
        try {
            const result = await this.makeRequest('/api/status');
            
            if (result.status === 'ok') {
                this.updateConnectionStatus(true);
                this.log('Server connection successful', 'success');
            } else {
                this.updateConnectionStatus(false);
                this.log('Server connection failed', 'error');
            }
        } catch (error) {
            this.updateConnectionStatus(false);
            this.log(`Server connection error: ${error.message}`, 'error');
        }
    }

    updateConnectionStatus(connected) {
        const statusDot = document.getElementById('statusDot');
        const statusText = document.getElementById('statusText');
        
        if (connected) {
            statusDot.classList.add('connected');
            statusText.textContent = 'Connected to server';
        } else {
            statusDot.classList.remove('connected');
            statusText.textContent = 'Disconnected from server';
        }
    }

    updateLockStatus() {
        const lockStatus = document.getElementById('lockStatus');
        
        if (this.currentLock) {
            lockStatus.innerHTML = `
                <strong>Current Lock:</strong><br>
                File: ${this.currentLock.filename}<br>
                Type: ${this.currentLock.type}<br>
                <small>Acquired: ${new Date().toLocaleTimeString()}</small>
            `;
        } else {
            lockStatus.innerHTML = '<span>No active locks</span>';
        }
    }

    async runDemoWorkflow() {
        this.log('Starting demo workflow...', 'info');
        
        // Set a demo filename
        document.getElementById('filename').value = 'demo.txt';
        this.currentFilename = 'demo.txt';
        
        try {
            // Step 1: Acquire exclusive lock
            this.log('Step 1: Acquiring exclusive lock...', 'info');
            await this.acquireLock('exclusive');
            await this.sleep(1000);
            
            // Step 2: Write content
            this.log('Step 2: Writing demo content...', 'info');
            document.getElementById('fileContentInput').value = 'Hello from miniDFS Web Interface!\nThis is a demo file created at ' + new Date().toISOString();
            await this.writeFile();
            await this.sleep(1000);
            
            // Step 3: Release exclusive lock
            this.log('Step 3: Releasing exclusive lock...', 'info');
            await this.releaseLock();
            await this.sleep(1000);
            
            // Step 4: Acquire shared lock
            this.log('Step 4: Acquiring shared lock...', 'info');
            await this.acquireLock('shared');
            await this.sleep(1000);
            
            // Step 5: Read file
            this.log('Step 5: Reading file content...', 'info');
            await this.readFile();
            await this.sleep(1000);
            
            // Step 6: Release shared lock
            this.log('Step 6: Releasing shared lock...', 'info');
            await this.releaseLock();
            
            this.log('Demo workflow completed successfully!', 'success');
            this.showToast('Demo workflow completed!', 'success');
            
        } catch (error) {
            this.log(`Demo workflow failed: ${error.message}`, 'error');
            this.showToast('Demo workflow failed', 'error');
        }
    }

    log(message, type = 'info') {
        const logContainer = document.getElementById('logContainer');
        const timestamp = new Date().toLocaleTimeString();
        
        const logEntry = document.createElement('div');
        logEntry.className = `log-entry ${type}`;
        logEntry.innerHTML = `
            <span class="timestamp">[${timestamp}]</span>
            <span class="message">${message}</span>
        `;
        
        logContainer.appendChild(logEntry);
        logContainer.scrollTop = logContainer.scrollHeight;
    }

    clearLog() {
        const logContainer = document.getElementById('logContainer');
        logContainer.innerHTML = `
            <div class="log-entry info">
                <span class="timestamp">[System]</span>
                <span class="message">Log cleared</span>
            </div>
        `;
    }

    showToast(message, type = 'info') {
        const toastContainer = document.getElementById('toastContainer');
        
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        const icon = type === 'success' ? 'check-circle' : 
                    type === 'error' ? 'exclamation-circle' : 
                    type === 'warning' ? 'exclamation-triangle' : 'info-circle';
        
        toast.innerHTML = `
            <i class="fas fa-${icon}"></i>
            <span>${message}</span>
        `;
        
        toastContainer.appendChild(toast);
        
        // Trigger animation
        setTimeout(() => toast.classList.add('show'), 100);
        
        // Remove toast after 4 seconds
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 4000);
    }

    showLoading() {
        document.getElementById('loadingOverlay').classList.add('show');
    }

    hideLoading() {
        document.getElementById('loadingOverlay').classList.remove('show');
    }

    sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

// Initialize the application when the page loads
document.addEventListener('DOMContentLoaded', () => {
    new MiniDFSClient();
});

// Add some keyboard shortcuts
document.addEventListener('keydown', (e) => {
    // Ctrl+Enter to write file
    if (e.ctrlKey && e.key === 'Enter') {
        const writeBtn = document.getElementById('writeFile');
        if (writeBtn) writeBtn.click();
    }
    
    // Ctrl+R to read file
    if (e.ctrlKey && e.key === 'r') {
        e.preventDefault();
        const readBtn = document.getElementById('readFile');
        if (readBtn) readBtn.click();
    }
    
    // Ctrl+L to acquire shared lock
    if (e.ctrlKey && e.key === 'l') {
        e.preventDefault();
        const sharedLockBtn = document.getElementById('acquireSharedLock');
        if (sharedLockBtn) sharedLockBtn.click();
    }
});
