// dashboard.js – All JavaScript for IDS Dashboard

// ---- Chart.js instances ----
let trafficChart = null;
let pieChart = null;

// ---- Helper: format time ----
function formatTime(iso) {
    try {
        return new Date(iso).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch (e) {
        return iso;
    }
}

// ---- Update traffic chart ----
async function updateTrafficChart() {
    try {
        const res = await fetch('/dashboard/api/flow_rate');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        const labels = data.labels.map(d => formatTime(d));
        const values = data.values;

        const ctx = document.getElementById('trafficChart');
        if (!ctx) return;

        if (trafficChart) {
            trafficChart.data.labels = labels;
            trafficChart.data.datasets[0].data = values;
            trafficChart.update('none');
        } else {
            trafficChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Flows/sec',
                        data: values,
                        borderColor: '#00f5d4',
                        backgroundColor: 'rgba(0, 245, 212, 0.1)',
                        fill: true,
                        tension: 0.3,
                        pointRadius: 2,
                        pointBackgroundColor: '#00f5d4'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#8892b0', maxTicksLimit: 15 } },
                        y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#8892b0', beginAtZero: true } }
                    }
                }
            });
        }
    } catch (e) {
        console.error('Traffic chart error:', e);
        const ctx = document.getElementById('trafficChart');
        if (ctx) {
            const parent = ctx.parentNode;
            parent.innerHTML = '<div class="text-muted text-center py-4">Traffic data unavailable</div>';
        }
    }
}

// ---- Update pie chart ----
async function updatePieChart() {
    try {
        const res = await fetch('/dashboard/api/alerts?limit=1000');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const alerts = await res.json();
        const counts = {};
        alerts.forEach(a => {
            const key = a.attack_type || 'Unknown';
            counts[key] = (counts[key] || 0) + 1;
        });
        const labels = Object.keys(counts);
        const values = Object.values(counts);
        const colors = ['#ff6b6b', '#f9d423', '#00f5d4', '#f7971e', '#00b4d8', '#ee0979'];

        const ctx = document.getElementById('pieChart');
        if (!ctx) return;

        if (pieChart) {
            pieChart.data.labels = labels;
            pieChart.data.datasets[0].data = values;
            pieChart.update('none');
        } else {
            pieChart = new Chart(ctx, {
                type: 'pie',
                data: {
                    labels: labels.length ? labels : ['No attacks'],
                    datasets: [{
                        data: labels.length ? values : [1],
                        backgroundColor: labels.length ? colors.slice(0, labels.length) : ['#555']
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { labels: { color: '#e0e6f0', boxWidth: 12 } } }
                }
            });
        }
    } catch (e) {
        console.error('Pie chart error:', e);
        const ctx = document.getElementById('pieChart');
        if (ctx) {
            const parent = ctx.parentNode;
            parent.innerHTML = '<div class="text-muted text-center py-4">No attack data</div>';
        }
    }
}

// ---- Update stats ----
async function updateStats() {
    try {
        const res = await fetch('/dashboard/api/stats');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const stats = await res.json();
        document.getElementById('totalFlows').textContent = stats.total_flows || 0;
        document.getElementById('totalAlerts').textContent = stats.total_alerts || 0;
        document.getElementById('recentAlerts').textContent = stats.recent_alerts_24h || 0;
        const rate = stats.recent_alerts_24h ? (stats.recent_alerts_24h / 1440).toFixed(1) : 0;
        document.getElementById('attackRate').textContent = rate;

        // Top attackers
        const container = document.getElementById('topAttackersList');
        if (stats.top_attackers && stats.top_attackers.length) {
            let html = '';
            stats.top_attackers.forEach(a => {
                html += `<div class="col-4 top-attacker-item">${a.ip} <span class="attack-count-badge">${a.count}</span></div>`;
            });
            container.innerHTML = html;
        } else {
            container.innerHTML = '<div class="col text-muted text-center">No attackers</div>';
        }
    } catch (e) {
        console.error('Stats error:', e);
    }
}

// ---- Update alerts table ----
async function updateAlerts() {
    try {
        const res = await fetch('/dashboard/api/alerts?limit=50');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const alerts = await res.json();
        document.getElementById('alertCount').textContent = alerts.length + ' alerts';
        const tbody = document.getElementById('alertsBody');
        if (!alerts.length) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">No alerts</td></tr>';
            return;
        }
        let html = '';
        alerts.forEach(a => {
            const severityClass = a.severity === 'high' ? 'danger' : (a.severity === 'medium' ? 'warning' : 'secondary');
            const icon = a.severity === 'high' ? 'fa-skull' : (a.severity === 'medium' ? 'fa-exclamation' : 'fa-info');
            html += `<tr>
                <td><small>${new Date(a.timestamp).toLocaleTimeString()}</small></td>
                <td><span class="badge bg-danger">${a.attack_type}</span></td>
                <td><span class="badge bg-${severityClass} badge-severity"><i class="fas ${icon} me-1"></i>${a.severity}</span></td>
                <td>${(a.confidence*100).toFixed(1)}%</td>
                <td><code>${a.src_ip}</code></td>
                <td><code>${a.dst_ip}</code></td>
                <td><small>${a.model_used}</small></td>
            </tr>`;
        });
        tbody.innerHTML = html;
    } catch (e) {
        console.error('Alerts error:', e);
        document.getElementById('alertsBody').innerHTML = '<tr><td colspan="7" class="text-center text-muted">Error loading alerts</td></tr>';
    }
}

// ---- Live capture controls ----
async function startCapture() {
    const duration = parseInt(document.getElementById('captureDuration').value) || 30;
    try {
        const res = await fetch('/live/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ interface: 'any', duration })
        });
        const data = await res.json();
        if (res.ok) {
            document.getElementById('liveStatus').textContent = 'Running...';
            document.getElementById('liveIndicator').className = 'live-indicator';
        } else {
            alert('Error: ' + (data.error || 'Unknown'));
        }
    } catch (e) {
        console.error('Start capture error:', e);
        alert('Failed to start capture. Is the server running?');
    }
}

async function stopCapture() {
    try {
        const res = await fetch('/live/stop', { method: 'POST' });
        if (res.ok) {
            document.getElementById('liveStatus').textContent = 'Stopping...';
        } else {
            alert('Error');
        }
    } catch (e) {
        console.error('Stop capture error:', e);
    }
}

async function updateStatus() {
    try {
        const res = await fetch('/live/status');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const status = await res.json();
        if (status.active) {
            document.getElementById('liveStatus').textContent = 'Running...';
            document.getElementById('liveIndicator').className = 'live-indicator';
        } else {
            document.getElementById('liveStatus').textContent = 'Stopped';
            document.getElementById('liveIndicator').className = 'live-indicator inactive';
        }
    } catch (e) {
        console.error('Status error:', e);
    }
}

// ---- Refresh all ----
function refreshAll() {
    updateStats();
    updateAlerts();
    updateTrafficChart();
    updatePieChart();
    updateStatus();
    document.getElementById('refreshTime').textContent = 'Updated: ' + new Date().toLocaleTimeString();
}

// ---- Event listeners ----
document.addEventListener('DOMContentLoaded', function() {
    const startBtn = document.getElementById('startCaptureBtn');
    const stopBtn = document.getElementById('stopCaptureBtn');
    if (startBtn) startBtn.addEventListener('click', startCapture);
    if (stopBtn) stopBtn.addEventListener('click', stopCapture);

    // Initial load & interval
    refreshAll();
    setInterval(refreshAll, 5000);
});