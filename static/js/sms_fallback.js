/**
 * sms_fallback.js — Low-Bandwidth / Offline Mode Detection (Innovation #5)
 *
 * INNOVATION #5: SMS as a First-Class Channel.
 * This module continuously monitors connection quality using the
 * Navigator.connection API.  If the connection is "slow-2g", "2g",
 * or absent, the passenger UI automatically:
 *
 *   1. Hides the live map (Leaflet/tile loading is too heavy).
 *   2. Shows a text-only bus status table using the last fetched data.
 *   3. Displays the SMS query interface so passengers know how to get
 *      info via text message on a feature phone.
 *   4. Restores the map when connection improves.
 *
 * Graceful degradation instead of a broken map or a blank screen.
 */

const LOW_BANDWIDTH_TYPES = new Set(['slow-2g', '2g', 'none']);

let _lowBandwidthMode = false;
let _onLowBandwidth   = null;  // callback()
let _onNormalBandwidth = null; // callback()

/**
 * @param {Function} onLowBandwidth   - called when connection degrades
 * @param {Function} onNormalBandwidth - called when connection restores
 */
function initBandwidthMonitor(onLowBandwidth = null, onNormalBandwidth = null) {
    _onLowBandwidth    = onLowBandwidth;
    _onNormalBandwidth = onNormalBandwidth;

    _checkConnection();

    // Listen for changes
    if (navigator.connection) {
        navigator.connection.addEventListener('change', _checkConnection);
    }

    // Also check every 15 seconds as a fallback
    setInterval(_checkConnection, 15_000);

    window.addEventListener('online',  () => _setMode(false));
    window.addEventListener('offline', () => _setMode(true));
}

function _checkConnection() {
    const conn = navigator.connection;
    if (!navigator.onLine) { _setMode(true); return; }

    if (conn) {
        const type = conn.effectiveType || '';
        _setMode(LOW_BANDWIDTH_TYPES.has(type));
    } else {
        _setMode(false);   // Unknown connection — assume OK
    }
}

function _setMode(isLow) {
    if (isLow === _lowBandwidthMode) return;  // no change
    _lowBandwidthMode = isLow;

    const banner = document.getElementById('sms-mode-banner');
    const mapEl  = document.getElementById('map');
    const textEl = document.getElementById('text-only-view');

    if (isLow) {
        if (banner) banner.classList.add('visible');
        if (mapEl)  mapEl.style.display = 'none';
        if (textEl) textEl.style.display = 'block';
        if (_onLowBandwidth) _onLowBandwidth();
    } else {
        if (banner) banner.classList.remove('visible');
        if (mapEl)  mapEl.style.display = '';
        if (textEl) textEl.style.display = 'none';
        if (_onNormalBandwidth) _onNormalBandwidth();
    }
}

function isLowBandwidth() { return _lowBandwidthMode; }

/**
 * Submit an SMS-style query to the backend demo endpoint and return the reply.
 * Used by the web UI low-bandwidth text box.
 */
async function smsQuery(queryText) {
    try {
        const res  = await fetch('/api/sms/query', {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ query: queryText }),
        });
        const data = await res.json();
        return data.reply || 'No response.';
    } catch (e) {
        return 'Network error — please try again.';
    }
}

window.initBandwidthMonitor = initBandwidthMonitor;
window.isLowBandwidth       = isLowBandwidth;
window.smsQuery             = smsQuery;
