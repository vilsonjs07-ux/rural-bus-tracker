/**
 * confidence_ui.js — Render confidence score badges in the passenger sidebar.
 *
 * Displays: colour-coded percentage bar + label text.
 * Called by map.js whenever bus positions are refreshed.
 */

/**
 * Render a confidence score into a given DOM element.
 * @param {HTMLElement} el      - container element
 * @param {number}      score   - integer 0-100
 * @param {string}      label   - e.g. "High confidence"
 */
function renderConfidence(el, score, label) {
    // Determine fill color: red(0) → amber(50) → green(85+)
    let color;
    if (score >= 80) color = '#22c55e';
    else if (score >= 55) color = '#f59e0b';
    else if (score >= 30) color = '#f97316';
    else color = '#ef4444';

    // Determine background color for the percentage text
    let textClass;
    if (score >= 80) textClass = 'text-success';
    else if (score >= 55) textClass = 'text-amber';
    else textClass = 'text-danger';

    el.innerHTML = `
        <div class="confidence-row">
            <span class="confidence-pct ${textClass}">${score}%</span>
            <div class="confidence-bar-wrap" style="flex:1">
                <div class="confidence-bar-fill"
                     style="width:${score}%; background:${color};">
                </div>
            </div>
        </div>
        <div class="confidence-text text-xs text-muted">${label}</div>
    `;
}

/**
 * Generate the HTML for a Leaflet map popup showing bus details
 * with confidence score, occupancy, and ETA.
 */
function buildPopupHtml(bus) {
    const occ = bus.occupancy_status || 'Unknown';
    const occClass = { Empty: 'empty', Moderate: 'moderate', Full: 'full' }[occ] || '';
    const occEmoji = { Empty: '🟢', Moderate: '🟡', Full: '🔴' }[occ] || '⚪';

    const conf  = bus.confidence  || 0;
    const label = bus.confidence_label || '';
    const age   = bus.age_seconds || 0;

    let confColor = '#ef4444';
    if (conf >= 80) confColor = '#22c55e';
    else if (conf >= 55) confColor = '#f59e0b';

    return `
        <div style="font-family:'Inter',sans-serif; min-width:200px; color:#e2e8f0;">
            <div style="font-family:'Outfit',sans-serif; font-weight:700; font-size:1rem; margin-bottom:8px; color:#f1f5f9;">
                🚌 ${bus.bus_number || 'Bus'}
            </div>
            <div style="font-size:0.78rem; color:#94a3b8; margin-bottom:10px;">
                ${bus.route_name || ''}<br>
                ${bus.start_place || ''} → ${bus.destination || ''}
            </div>

            <!-- Confidence score -->
            <div style="margin-bottom:10px;">
                <div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">
                    <span style="font-size:0.75rem; font-weight:700; color:${confColor};">${conf}%</span>
                    <div style="flex:1; height:5px; background:rgba(255,255,255,0.1); border-radius:9999px; overflow:hidden;">
                        <div style="width:${conf}%; height:100%; background:${confColor}; border-radius:9999px;"></div>
                    </div>
                </div>
                <div style="font-size:0.72rem; color:#64748b;">${label}</div>
            </div>

            <!-- Occupancy -->
            <div style="display:flex; justify-content:space-between; align-items:center; padding:6px 0; border-top:1px solid rgba(255,255,255,0.06);">
                <span style="font-size:0.75rem; color:#94a3b8;">Occupancy</span>
                <span style="font-size:0.8rem; font-weight:600;">${occEmoji} ${occ}</span>
            </div>

            <!-- Last update -->
            <div style="display:flex; justify-content:space-between; padding:6px 0; border-top:1px solid rgba(255,255,255,0.06);">
                <span style="font-size:0.75rem; color:#94a3b8;">Last ping</span>
                <span style="font-size:0.75rem; color:#94a3b8;">${age}s ago
                    · ${bus.total_pings || 0} source${(bus.total_pings||0)!==1?'s':''}
                </span>
            </div>
        </div>
    `;
}

window.renderConfidence = renderConfidence;
window.buildPopupHtml   = buildPopupHtml;
