// First Responder & Operator Command Center Controller
class OperatorManager {
    constructor() {
        this.activeEmergencies = [];
        this.selectedEmergency = null;
    }

    init() {
        this.bindEvents();
        this.refreshQueue();
    }

    bindEvents() {
        const btnAck = document.getElementById('btnOpAcknowledge');
        if (btnAck) {
            btnAck.addEventListener('click', () => this.updateStatus('ACKNOWLEDGED'));
        }

        const btnDispatch = document.getElementById('btnOpDispatch');
        if (btnDispatch) {
            btnDispatch.addEventListener('click', () => this.updateStatus('RESPONDING'));
        }

        const btnResolve = document.getElementById('btnOpResolve');
        if (btnResolve) {
            btnResolve.addEventListener('click', () => this.updateStatus('RESOLVED'));
        }
    }

    async refreshQueue() {
        try {
            const list = await ApiService.getActiveEmergencies();
            this.activeEmergencies = list || [];
            this.renderQueueList();
            this.updateStats();

            if (this.activeEmergencies.length > 0 && !this.selectedEmergency) {
                this.selectEmergency(this.activeEmergencies[0].id);
            }
        } catch (err) {
            console.error('Failed to fetch active emergencies:', err);
        }
    }

    updateStats() {
        const total = this.activeEmergencies.length;
        const newCount = this.activeEmergencies.filter(e => e.status === 'NEW').length;
        const respondingCount = this.activeEmergencies.filter(e => e.status === 'RESPONDING').length;
        const resolvedCount = this.activeEmergencies.filter(e => e.status === 'RESOLVED').length;

        const elTotal = document.getElementById('opStatTotal');
        const elNew = document.getElementById('opStatNew');
        const elResp = document.getElementById('opStatResponding');
        const elResolved = document.getElementById('opStatResolved');

        if (elTotal) elTotal.textContent = total;
        if (elNew) elNew.textContent = newCount;
        if (elResp) elResp.textContent = respondingCount;
        if (elResolved) elResolved.textContent = resolvedCount;
    }

    renderQueueList() {
        const container = document.getElementById('emergencyQueueContainer');
        if (!container) return;

        if (this.activeEmergencies.length === 0) {
            container.innerHTML = `<div style="color:var(--text-muted); padding:20px; text-align:center;">No active emergency incidents. Normal standby.</div>`;
            return;
        }

        let html = '';
        this.activeEmergencies.forEach(emg => {
            const isSelected = this.selectedEmergency && this.selectedEmergency.id === emg.id;
            const trustClass = emg.trust_level === 'HIGH_CONFIDENCE' ? 'badge-trust-high' : 'badge-trust-verify';

            html += `
                <div class="emergency-queue-card status-${emg.status} ${isSelected ? 'selected' : ''}" onclick="window.operatorManager.selectEmergency(${emg.id})">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                        <span style="font-weight:700; font-size:0.9rem; color:#FFFFFF;">🚨 #${emg.id} - ${emg.emergency_type.toUpperCase()}</span>
                        <span class="badge-trust ${trustClass}">${emg.trust_level} (${Math.round(emg.emergency_trust_score)}%)</span>
                    </div>
                    <div style="font-size:0.78rem; color:var(--text-secondary); margin-bottom:4px;">
                        Tourist: <b style="color:var(--text-primary);">${emg.tourist_name || 'Keerthi'}</b> (${emg.tourist_id})
                    </div>
                    <div style="display:flex; justify-content:space-between; font-size:0.72rem; color:var(--text-muted);">
                        <span>Status: <b style="color:var(--primary-light);">${emg.status}</b></span>
                        <span class="mono">${new Date(emg.created_at || Date.now()).toLocaleTimeString()}</span>
                    </div>
                </div>
            `;
        });

        container.innerHTML = html;
    }

    async selectEmergency(id) {
        try {
            const emg = await ApiService.getEmergencyDetail(id);
            this.selectedEmergency = emg;
            this.renderQueueList();
            this.renderInspector();

            // Pan map
            if (window.mapManager && emg.latitude && emg.longitude) {
                window.mapManager.setUserLocation(emg.latitude, emg.longitude, true);
            }
        } catch (err) {
            console.error(`Failed to select emergency ${id}:`, err);
        }
    }

    renderInspector() {
        const e = this.selectedEmergency;
        if (!e) return;

        const setT = (id, txt) => {
            const el = document.getElementById(id);
            if (el) el.textContent = txt;
        };

        setT('inspId', `#${e.id} (${e.emergency_type.toUpperCase()})`);
        setT('inspStatus', e.status);
        setT('inspTouristName', e.tourist_name || 'Keerthi');
        setT('inspCoords', `${e.latitude.toFixed(4)}, ${e.longitude.toFixed(4)}`);
        setT('inspSafetyRisk', `${Math.round(e.safety_risk || 0)}/100`);
        setT('inspTrustScore', `${Math.round(e.emergency_trust_score || 0)}%`);
        setT('inspOperator', e.assigned_operator_id || 'Unit Alpha (Officer Rajesh)');
        setT('inspNotes', e.operator_notes || 'Initial triage in progress.');

        // Consent Badges
        const consentBox = document.getElementById('inspConsentBox');
        if (consentBox && e.consent) {
            consentBox.innerHTML = `
                <span class="chip-btn" style="background:${e.consent.share_exact_location ? 'rgba(16,185,129,0.2)' : 'rgba(239,68,68,0.2)'};">
                    📍 GPS Exact: ${e.consent.share_exact_location ? 'Granted' : 'Revoked'}
                </span>
                <span class="chip-btn" style="background:${e.consent.share_medical_info ? 'rgba(16,185,129,0.2)' : 'rgba(239,68,68,0.2)'};">
                    🩺 Medical: ${e.consent.share_medical_info ? 'Granted' : 'Revoked'}
                </span>
                <span class="chip-btn" style="background:${e.consent.share_last_known_route ? 'rgba(16,185,129,0.2)' : 'rgba(239,68,68,0.2)'};">
                    🗺️ Route: ${e.consent.share_last_known_route ? 'Granted' : 'Revoked'}
                </span>
            `;
        }
    }

    async updateStatus(newStatus) {
        if (!this.selectedEmergency) {
            alert('Please select an incident first');
            return;
        }

        const operatorNotes = prompt(`Enter notes for transitioning status to ${newStatus}:`, `Unit dispatched. Standard triage protocol followed.`);
        if (operatorNotes === null) return;

        try {
            const res = await ApiService.updateEmergencyStatus(this.selectedEmergency.id, {
                status: newStatus,
                operator_id: 'Officer Rajesh Kumar (Unit Alpha)',
                operator_notes: operatorNotes
            });

            this.selectedEmergency = res;
            await this.refreshQueue();
            this.renderInspector();
            alert(`Incident #${res.id} updated to ${res.status}`);
        } catch (err) {
            console.error('Failed to update emergency status:', err);
            alert('Failed to update emergency status');
        }
    }
}

window.operatorManager = new OperatorManager();
