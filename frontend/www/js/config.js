// API & WebSocket Configuration for AI-SecureTour
const CONFIG = {
    API_BASE: window.location.origin.includes('localhost') || window.location.origin.includes('127.0.0.1') || window.location.protocol === 'file:' || window.location.protocol === 'capacitor:'
        ? 'http://10.0.2.2:8000' // Use 10.0.2.2 for Android emulator to host machine
        : 'http://10.0.2.2:8000',
    WS_URL: window.location.protocol === 'https:' ? 'wss://' + window.location.host + '/ws/realtime' : 'ws://10.0.2.2:8000/ws/realtime',
    DEFAULT_USER_ID: 'tourist-keerthi-01',
    DEFAULT_USER_NAME: 'Keerthi (Tourist)',
    DEFAULT_COORDS: [13.0600, 80.2500], // Chennai Marina Zone
    REFRESH_INTERVAL_MS: 4000
};

class ApiService {
    static async get(endpoint) {
        try {
            const res = await fetch(`${CONFIG.API_BASE}${endpoint}`);
            if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
            return await res.json();
        } catch (err) {
            console.error(`API GET error on ${endpoint}:`, err);
            throw err;
        }
    }

    static async post(endpoint, body = {}) {
        try {
            const res = await fetch(`${CONFIG.API_BASE}${endpoint}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body)
            });
            if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
            return await res.json();
        } catch (err) {
            console.error(`API POST error on ${endpoint}:`, err);
            throw err;
        }
    }

    static async patch(endpoint, body = {}) {
        try {
            const res = await fetch(`${CONFIG.API_BASE}${endpoint}`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body)
            });
            if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
            return await res.json();
        } catch (err) {
            console.error(`API PATCH error on ${endpoint}:`, err);
            throw err;
        }
    }

    // Safety & AI Engine
    static getRiskZones() { return this.get('/safety/risk-zones'); }
    static getSafetyHeatmap() { return this.get('/safety/heatmap'); }
    static sendTelemetry(data) { return this.post('/safety/telemetry', data); }
    static getRiskScore(userId = CONFIG.DEFAULT_USER_ID) { return this.get(`/safety/risk-score/${userId}`); }
    static respondCheckin(response, userId = CONFIG.DEFAULT_USER_ID) {
        return this.post('/safety/checkin/respond', { user_id: userId, response });
    }

    // Emergency Hub
    static triggerSOS(sosData) { return this.post('/emergency/sos', sosData); }
    static getActiveEmergencies() { return this.get('/emergency/active'); }
    static getEmergencyDetail(id) { return this.get(`/emergency/${id}`); }
    static updateEmergencyStatus(id, updateData) { return this.patch(`/emergency/${id}/status`, updateData); }

    // Cybersecurity SOC
    static getSecurityStatus() { return this.get('/security/status'); }
    static getHoneytokens() { return this.get('/security/honeytokens'); }
    static triggerHoneytokenTrap() { return this.get('/security/internal-debug-keys'); }

    // Trust & Integrity
    static evaluateGPS(gpsData) { return this.post('/trust/evaluate-gps', gpsData); }
    static evaluateTrust(trustData) { return this.post('/trust/evaluate-emergency-trust', trustData); }

    // Companion & Group Mesh
    static getCompanionStatus(userId = CONFIG.DEFAULT_USER_ID) { return this.get(`/companion/status/${userId}`); }
    static getTrustedContacts(userId = CONFIG.DEFAULT_USER_ID) { return this.get(`/companion/contacts/${userId}`); }
    static getGroupStatus(groupId = 1) { return this.get(`/group/${groupId}/status`); }

    // Multilingual AI Assistant
    static sendChatMessage(userId, message, language = 'en') {
        return this.post('/assistant/chat', { user_id: userId, message, language });
    }

    // Post-incident Debrief
    static submitDebrief(payload) { return this.post('/debrief/submit', payload); }
    static getDebriefRecords() { return this.get('/debrief/records'); }
    static approveDebriefTraining(id) { return this.patch(`/debrief/${id}/approve-training`); }

    // Scenarios
    static runScenario(scenarioType, userId = CONFIG.DEFAULT_USER_ID) {
        return this.post('/simulation/scenario', { scenario_type: scenarioType, user_id: userId });
    }
}
