/**
 * notifications.js — Real-time alert polling for passenger and admin views.
 *
 * Polls /api/alerts?bus_id=X&active=1 every POLL_INTERVAL_MS.
 * On new alerts, calls the registered handler and shows a toast.
 */

const POLL_INTERVAL_MS = 8000;

let _pollTimer   = null;
let _busId       = null;
let _lastAlertId = 0;
let _onAlert     = null;

/**
 * Start polling alerts for a given bus.
 * @param {number}   busId     - bus to watch
 * @param {Function} onAlert   - called with each new alert object
 */
function startAlertPolling(busId, onAlert = null) {
    _busId    = busId;
    _onAlert  = onAlert;
    _fetchAlerts();
    _pollTimer = setInterval(_fetchAlerts, POLL_INTERVAL_MS);
}

/** Poll all active buses (admin view). */
function startAdminAlertPolling(onAlert = null) {
    _busId    = null;
    _onAlert  = onAlert;
    _fetchAlerts();
    _pollTimer = setInterval(_fetchAlerts, POLL_INTERVAL_MS);
}

function stopAlertPolling() {
    if (_pollTimer) { clearInterval(_pollTimer); _pollTimer = null; }
}

async function _fetchAlerts() {
    const url = _busId
        ? `/api/alerts?bus_id=${_busId}&active=1`
        : `/api/alerts?active=1`;
    try {
        const res  = await fetch(url);
        const data = await res.json();
        if (!data.success) return;

        const newAlerts = data.alerts.filter(a => a.id > _lastAlertId);
        if (newAlerts.length > 0) {
            _lastAlertId = Math.max(...newAlerts.map(a => a.id));
            newAlerts.forEach(alert => {
                if (_onAlert) _onAlert(alert);
                _showAlertToast(alert);
            });
        }
    } catch (_) {}
}

function _showAlertToast(alert) {
    const icons = {
        'Emergency':       '🚨',
        'Delay':           '⏰',
        'Weather':         '🌧️',
        'Route-Deviation': '⚠️',
    };
    const icon = icons[alert.alert_type] || '🔔';
    showToast(`${icon} ${alert.alert_type}: ${alert.message}`,
              alert.alert_type === 'Emergency' ? 'error' : 'warning', 6000);
}

// ── Toast system ──────────────────────────────────────────────────────────────
function showToast(message, type = 'info', duration = 3500) {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(20px)';
        toast.style.transition = '0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, duration);
}

window.startAlertPolling      = startAlertPolling;
window.startAdminAlertPolling = startAdminAlertPolling;
window.stopAlertPolling       = stopAlertPolling;
window.showToast              = showToast;
