/**
 * map.js — Leaflet map initialization & markers (Passenger UI)
 *
 * Renders the Leaflet map, parses route polylines, plots buses,
 * and handles click events to fetch specific bus ETAs.
 */

let _map = null;
let _busMarkers = {};
let _routeLines = {};
let _selectedBusId = null;

const MAP_DEFAULT_CENTER = [10.3624, 77.9695]; // Dindigul District region
const MAP_DEFAULT_ZOOM   = 10;

function initMap(containerId = 'map') {
    if (_map) return;
    _map = L.map(containerId).setView(MAP_DEFAULT_CENTER, MAP_DEFAULT_ZOOM);

    // Free OpenStreetMap tiles (No API key needed)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors',
        maxZoom: 18,
    }).addTo(_map);
}

/**
 * Update the map with a list of bus positions.
 * Called continuously by the polling interval in passenger/index.html.
 */
function updateBusMarkers(buses) {
    if (!_map) return;

    const activeBusIds = new Set(buses.map(b => b.bus_id));

    // Remove stale markers
    for (const [id, marker] of Object.entries(_busMarkers)) {
        if (!activeBusIds.has(Number(id))) {
            _map.removeLayer(marker);
            delete _busMarkers[id];
        }
    }

    // Add or update markers
    buses.forEach(bus => {
        const lat = parseFloat(bus.latitude);
        const lng = parseFloat(bus.longitude);
        const iconHtml = `<div class="bus-marker-icon">🚌</div>`;
        const customIcon = L.divIcon({ html: iconHtml, className: '', iconSize: [32, 32], iconAnchor: [16, 16] });

        if (_busMarkers[bus.bus_id]) {
            _busMarkers[bus.bus_id].setLatLng([lat, lng]);
            _busMarkers[bus.bus_id].setPopupContent(window.buildPopupHtml(bus));
        } else {
            const marker = L.marker([lat, lng], { icon: customIcon }).addTo(_map);
            marker.bindPopup(window.buildPopupHtml(bus), { offset: [0, -10] });
            marker.on('click', () => { _onMarkerClick(bus.bus_id); });
            _busMarkers[bus.bus_id] = marker;
        }

        // If this is the currently selected bus, keep it centered
        if (bus.bus_id === _selectedBusId) {
             _map.panTo([lat, lng], { animate: true });
        }
    });
}

function _onMarkerClick(busId) {
    _selectedBusId = busId;
    if (window.onBusSelected) window.onBusSelected(busId);
}

function focusOnBus(busId) {
    _selectedBusId = busId;
    const m = _busMarkers[busId];
    if (m) {
        _map.panTo(m.getLatLng());
        m.openPopup();
    }
}

/**
 * Draw a route polyline on the map.
 * @param {Array} polyline - array of [lat, lng]
 * @param {string} routeId - ID to store the layer
 */
function drawRoute(polyline, routeId, color = '#38bdf8') {
    if (!_map || !polyline || !polyline.length) return;
    if (_routeLines[routeId]) _map.removeLayer(_routeLines[routeId]);

    const line = L.polyline(polyline, {
        color: color,
        weight: 4,
        opacity: 0.6,
        lineJoin: 'round',
    }).addTo(_map);

    _routeLines[routeId] = line;
}

window.initMap = initMap;
window.updateBusMarkers = updateBusMarkers;
window.focusOnBus = focusOnBus;
window.drawRoute = drawRoute;
