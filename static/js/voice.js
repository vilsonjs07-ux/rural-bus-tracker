/**
 * voice.js — Web Speech API text-to-speech for bus arrival announcements.
 *
 * Supporting Feature: Voice Announcement
 * Reads ETAs aloud for elderly / visually impaired passengers.
 * Activated by the 🔊 toggle button in the passenger UI.
 *
 * Uses the standard browser Web Speech API (SpeechSynthesis).
 * No external library or API key required.
 */

let _voiceEnabled = false;
let _synth        = null;

function initVoice() {
    if (!('speechSynthesis' in window)) {
        console.warn('[Voice] Web Speech API not supported.');
        return false;
    }
    _synth = window.speechSynthesis;
    return true;
}

/**
 * Toggle voice announcements on / off.
 * Returns the new state (true = enabled).
 */
function toggleVoice() {
    _voiceEnabled = !_voiceEnabled;
    if (_voiceEnabled) {
        speak('Voice announcements enabled.');
    }
    return _voiceEnabled;
}

function isVoiceEnabled() { return _voiceEnabled; }

/**
 * Speak a message if voice is enabled (or forced with force=true).
 * @param {string}  text   - text to read aloud
 * @param {boolean} force  - read even if voice is toggled off
 */
function speak(text, force = false) {
    if (!_synth) initVoice();
    if (!_synth) return;
    if (!_voiceEnabled && !force) return;

    // Cancel any ongoing speech
    _synth.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang  = 'en-IN';   // Indian English
    utterance.rate  = 0.9;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;

    // Prefer an Indian English voice if available
    const voices = _synth.getVoices();
    const preferred = voices.find(v => v.lang === 'en-IN') ||
                      voices.find(v => v.lang.startsWith('en'));
    if (preferred) utterance.voice = preferred;

    _synth.speak(utterance);
}

/**
 * Announce ETA for a specific bus/stop.
 * Called automatically when the passenger selects a bus.
 *
 * @param {string} busNumber   - e.g. "TN57 N 1234"
 * @param {string} stopName    - e.g. "Dindigul Central Bus Stand"
 * @param {number|null} etaMin - minutes; null = no live data
 */
function announceEta(busNumber, stopName, etaMin) {
    if (!_voiceEnabled) return;
    let text;
    if (etaMin === null || etaMin === undefined) {
        text = `Bus ${busNumber} — no live data available. Please check scheduled timetable.`;
    } else if (etaMin <= 1) {
        text = `Bus ${busNumber} is arriving now at ${stopName}.`;
    } else {
        text = `Bus ${busNumber} is arriving in approximately ${etaMin} minutes at ${stopName}.`;
    }
    speak(text, true);
}

window.initVoice     = initVoice;
window.toggleVoice   = toggleVoice;
window.isVoiceEnabled = isVoiceEnabled;
window.speak         = speak;
window.announceEta   = announceEta;
