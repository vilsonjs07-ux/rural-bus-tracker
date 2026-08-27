/**
 * gps_share.js — Driver GPS Broadcasting (Innovation #1 contributor)
 *
 * Runs in the driver's mobile browser. At a set interval, it reads
 * the device's GPS via the HTML5 Geolocation API and POSTs the ping
 * to the backend location ingestion endpoint.
 *
 * Passengers on board can also share location using this same module
 * with source_type = 'passenger_ping'.
 */

const GPS_INTERVAL_MS  = 7000;   // Send a ping every 7 seconds
const API_LOCATION_URL = '/api/location';

let _watchId      = null;
let _timerId      = null;
let _activeGpsBusId = null;
let _sourceType   = 'driver_ping';
let _lastPos   = null;
let _pingCount = 0;
let _onPing    = null;   // callback(pingResult)
let _onError   = null;   // callback(errorMsg)

/**
 * Start sharing GPS for the given bus.
 * @param {number}   busId       - The bus whose position is being shared
 * @param {string}   sourceType  - 'driver_ping' | 'passenger_ping'
 * @param {Function} onPing      - called with each successful API response
 * @param {Function} onError     - called with error message string
 */
function startGpsShare(busId, sourceType = 'driver_ping', onPing = null, onError = null) {
    if (!navigator.geolocation) {
        if (onError) onError('Geolocation is not supported by this browser.');
        return false;
    }

    _activeGpsBusId = busId;
    _sourceType = sourceType;
    _onPing     = onPing;
    _onError    = onError;

    // Watch position for continuous updates
    _watchId = navigator.geolocation.watchPosition(
        _onPositionUpdate,
        _onPositionError,
        {
            enableHighAccuracy: true,
            timeout: 10000,
            maximumAge: 5000,
        }
    );

    // Also send at fixed interval even if watchPosition is slow
    _timerId = setInterval(_sendCurrentPosition, GPS_INTERVAL_MS);

    console.log('[GPS] Started sharing for bus', busId, '| source:', sourceType);
    return true;
}

/**
 * Stop GPS sharing and clear all watchers.
 */
function stopGpsShare() {
    if (_watchId !== null) {
        navigator.geolocation.clearWatch(_watchId);
        _watchId = null;
    }
    if (_timerId !== null) {
        clearInterval(_timerId);
        _timerId = null;
    }
    _lastPos = null;
    _pingCount = 0;
    console.log('[GPS] Stopped sharing.');
}

/** Called by watchPosition when a new position is available. */
function _onPositionUpdate(position) {
    const isFirst = _lastPos === null;
    _lastPos = position;
    if (isFirst && _activeGpsBusId) {
        _sendCurrentPosition();
    }
}

/** Called by watchPosition on error. */
function _onPositionError(err) {
    const msg = `GPS error (code ${err.code}): ${err.message}`;
    console.warn('[GPS]', msg);
    if (_onError) _onError(msg);
}

/** Send the most recent position to the backend. */
async function _sendCurrentPosition() {
    if (!_lastPos || !_activeGpsBusId) return;

    const coords = _lastPos.coords;
    const payload = {
        bus_id:          _activeGpsBusId,
        latitude:        coords.latitude,
        longitude:       coords.longitude,
        source_type:     _sourceType,
        accuracy_radius: coords.accuracy,
        speed_kmh:       coords.speed !== null ? coords.speed * 3.6 : null,
        heading:         coords.heading,
    };

    try {
        const res  = await fetch(API_LOCATION_URL, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify(payload),
        });
        const data = await res.json();
        _pingCount++;

        if (data.success && _onPing) {
            _onPing({
                pingCount:  _pingCount,
                confidence: data.confidence,
                deviation:  data.deviation,
                coords:     payload,
            });
        }
    } catch (err) {
        console.error('[GPS] Failed to send ping:', err);
        if (_onError) _onError('Network error — ping not sent.');
    }
}

/** Get current GPS state. */
function getGpsState() {
    return {
        active:     _watchId !== null,
        pingCount:  _pingCount,
        lastPos:    _lastPos ? {
            lat: _lastPos.coords.latitude,
            lng: _lastPos.coords.longitude,
            acc: _lastPos.coords.accuracy,
        } : null,
    };
}

// Export for module use; also attach to window for non-module scripts
if (typeof module !== 'undefined') {
    module.exports = { startGpsShare, stopGpsShare, getGpsState };
} else {
    window.startGpsShare = startGpsShare;
    window.stopGpsShare  = stopGpsShare;
    window.getGpsState   = getGpsState;
}
