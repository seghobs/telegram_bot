// Transfer page JavaScript - Real-time transfer operations

let socket;
let currentOperationId = null;
let isTransferring = false;

// Initialize SocketIO
function initSocket() {
    socket = io();

    socket.on('connect', () => {
        console.log('Connected to server');
        showToast('Connected to server', 'success', 1000);
    });

    socket.on('disconnect', () => {
        console.log('Disconnected from server');
        if (isTransferring) {
            showToast('Connection lost!', 'error');
        }
    });

    socket.on('transfer_log', (data) => {
        addLog(data.message, data.type || 'info');
    });

    socket.on('transfer_update', (data) => {
        updateProgress(data);
    });

    socket.on('transfer_complete', (data) => {
        onTransferComplete(data);
    });

    socket.on('transfer_error', (data) => {
        onTransferError(data.error);
    });
}

// Start transfer
function startTransfer() {
    const source = document.getElementById('source_group').value.trim();
    const target = document.getElementById('target_group').value.trim();
    const waitTime = document.getElementById('wait_time').value;

    if (!source || !target) {
        showToast('Please fill in both source and target groups', 'error');
        return;
    }

    if (parseInt(waitTime) < 1) {
        showToast('Wait time must be at least 1 second', 'error');
        return;
    }

    // Clear logs
    document.getElementById('logs').innerHTML = '';
    document.getElementById('stats').classList.remove('hidden');
    document.getElementById('progress-container').classList.remove('hidden');

    // Update UI
    document.getElementById('start-btn').classList.add('hidden');
    document.getElementById('stop-btn').classList.remove('hidden');
    document.getElementById('status').innerHTML = '<div class="spinner"></div><p class="mt-2">Initializing...</p>';

    isTransferring = true;

    // Send request
    fetch('/api/start-transfer', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            source: source,
            target: target,
            wait_time: waitTime
        })
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                currentOperationId = data.operation_id;
                addLog('Transfer started successfully!', 'success');
            } else {
                showToast(data.error || 'Failed to start transfer', 'error');
                resetUI();
            }
        })
        .catch(err => {
            console.error('Start transfer error:', err);
            showToast('Network error', 'error');
            resetUI();
        });
}

// Stop transfer
function stopTransfer() {
    if (confirm('Are you sure you want to stop the transfer?')) {
        // TODO: Implement stop API
        showToast('Transfer stopped', 'warning');
        resetUI();
    }
}

// Update progress
function updateProgress(data) {
    // Update stats
    document.getElementById('stat-total').textContent = data.total || 0;
    document.getElementById('stat-processed').textContent = data.processed || 0;
    document.getElementById('stat-success').textContent = data.successful || 0;
    document.getElementById('stat-failed').textContent = data.failed || 0;

    // Update progress bar
    const percentage = data.total > 0 ? Math.round((data.processed / data.total) * 100) : 0;
    document.getElementById('progress-bar').style.width = percentage + '%';
    document.getElementById('progress-percent').textContent = percentage + '%';

    // Update status
    document.getElementById('status').innerHTML = `
        <div class="text-lg font-semibold text-cyan-300">
            Processing... ${data.processed} / ${data.total}
        </div>
    `;
}

// Add log entry
function addLog(message, type = 'info') {
    const logsContainer = document.getElementById('logs');
    const logEntry = document.createElement('div');
    logEntry.className = `log-entry ${type}`;

    const time = new Date().toLocaleTimeString('tr-TR');
    logEntry.innerHTML = `<span class="text-gray-500">[${time}]</span> ${message}`;

    logsContainer.appendChild(logEntry);
    logsContainer.scrollTop = logsContainer.scrollHeight;
}

// Transfer complete
function onTransferComplete(data) {
    showToast('Transfer completed!', 'success');

    document.getElementById('status').innerHTML = `
        <div class="text-center space-y-3">
            <div class="text-6xl">✅</div>
            <div class="text-2xl font-bold text-green-400">Transfer Complete!</div>
            <div class="text-sm text-gray-400">
                Successfully transferred ${data.successful} out of ${data.total} members
            </div>
        </div>
    `;

    addLog(`✓ Transfer completed! Success: ${data.successful}, Failed: ${data.failed}, Skipped: ${data.skipped}`, 'success');

    resetUI();
}

// Transfer error
function onTransferError(error) {
    showToast(error, 'error');

    document.getElementById('status').innerHTML = `
        <div class="text-center space-y-3">
            <div class="text-6xl">❌</div>
            <div class="text-2xl font-bold text-red-400">Transfer Failed</div>
            <div class="text-sm text-gray-400">${error}</div>
        </div>
    `;

    addLog(`✗ Error: ${error}`, 'error');

    resetUI();
}

// Reset UI
function resetUI() {
    isTransferring = false;
    document.getElementById('start-btn').classList.remove('hidden');
    document.getElementById('stop-btn').classList.add('hidden');
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    console.log('Transfer page initialized');
    initSocket();
});
