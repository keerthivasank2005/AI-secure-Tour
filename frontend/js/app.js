// AI-SecureTour Master Application Controller
class App {
    constructor() {
        this.ws = null;
        this.reconnectTimeout = null;
    }

    init() {
        console.log('🚀 Initializing AI-SecureTour Master Application...');
        
        this.initNavigation();
        this.initWebSocket();

        // Initialize Sub-Managers
        if (window.mapManager) window.mapManager.init();
        if (window.companionManager) window.companionManager.init();
        if (window.operatorManager) window.operatorManager.init();
        if (window.socManager) window.socManager.init();
        if (window.simulatorManager) window.simulatorManager.init();
        if (window.assistantManager) window.assistantManager.init();

        // Initial Data Fetch
        this.loadInitialSafetyStatus();
        this.startBackgroundSync();
    }

    initNavigation() {
        const tabs = document.querySelectorAll('.mode-tab-btn');
        tabs.forEach(tab => {
            tab.addEventListener('click', (e) => {
                const targetViewId = e.currentTarget.getAttribute('data-target');
                if (!targetViewId) return;

                // Update active tab button
                tabs.forEach(t => t.classList.remove('active'));
                e.currentTarget.classList.add('active');

                // Update active view section
                document.querySelectorAll('.view-section').forEach(sec => sec.classList.remove('active'));
                const targetSec = document.getElementById(targetViewId);
                if (targetSec) targetSec.classList.add('active');

                // Map invalidateSize if switching to tourist or simulator
                if (window.mapManager && window.mapManager.map) {
                    setTimeout(() => window.mapManager.map.invalidateSize(), 200);
                }

                // Refresh mode-specific data
                if (targetViewId === 'operatorView' && window.operatorManager) {
                    window.operatorManager.refreshQueue();
                } else if (targetViewId === 'socView' && window.socManager) {
                    window.socManager.refreshSocData();
                }
            });
        });
    }

    initWebSocket() {
        try {
            this.ws = new WebSocket(CONFIG.WS_URL);

            this.ws.onopen = () => {
                console.log('🟢 Realtime WebSocket connected to AI-SecureTour Emergency Hub');
                this.updateWSBadge(true);
            };

            this.ws.onmessage = (event) => {
                try {
                    const msg = JSON.parse(event.data);
                    this.handleRealtimeEvent(msg);
                } catch (e) {
                    console.log('WS text message:', event.data);
                }
            };

            this.ws.onclose = () => {
                console.warn('🔴 WebSocket disconnected. Attempting reconnect in 3s...');
                this.updateWSBadge(false);
                clearTimeout(this.reconnectTimeout);
                this.reconnectTimeout = setTimeout(() => this.initWebSocket(), 3000);
            };

            this.ws.onerror = (err) => {
                console.error('WebSocket encountered error:', err);
                this.updateWSBadge(false);
            };
        } catch (err) {
            console.error('Failed to init WebSocket:', err);
            this.updateWSBadge(false);
        }
    }

    updateWSBadge(isConnected) {
        const badge = document.getElementById('wsStatusBadge');
        if (!badge) return;

        if (isConnected) {
            badge.className = 'ws-status-badge';
            badge.innerHTML = `<span class="pulse-dot"></span> LIVE ENGINE ACTIVE`;
        } else {
            badge.className = 'ws-status-badge disconnected';
            badge.innerHTML = `<span class="pulse-dot"></span> CONNECTING...`;
        }
    }

    handleRealtimeEvent(data) {
        console.log('⚡ Realtime Hub Event:', data);

        if (data.type === 'EMERGENCY_SOS' || data.type === 'EMERGENCY_STATUS_CHANGE') {
            if (window.operatorManager) window.operatorManager.refreshQueue();
            if (window.companionManager) {
                window.companionManager.showToast(`🚨 Incident Update: #${data.emergency_id || data.id} status is now ${data.status}`, 'critical');
            }
        } else if (data.type === 'RISK_ALERT') {
            if (window.visualizerManager) {
                window.visualizerManager.updateRiskGauge(data.safety_risk, data.level);
            }
            if (window.companionManager) {
                window.companionManager.showToast(`⚠️ Risk Alert: ${data.level} in ${data.zone_name}`, 'warning');
            }
        }
    }

    async loadInitialSafetyStatus() {
        try {
            const risk = await ApiService.getRiskScore();
            if (window.visualizerManager) {
                window.visualizerManager.updateRiskGauge(risk.safety_risk, risk.level);
                window.visualizerManager.renderSHAPFactors(risk.shap_factors);
            }

            const elSafeRisk = document.getElementById('metricSafetyRisk');
            const elSecRisk = document.getElementById('metricSecurityRisk');
            const elGPSInteg = document.getElementById('metricGPSIntegrity');
            const elCompTrust = document.getElementById('metricCompositeTrust');

            if (elSafeRisk) elSafeRisk.textContent = `${Math.round(risk.safety_risk)}/100`;
            if (elSecRisk) elSecRisk.textContent = `${Math.round(risk.security_risk)}/100`;
            if (elGPSInteg) elGPSInteg.textContent = `${Math.round(risk.gps_integrity_score)}%`;
            if (elCompTrust) elCompTrust.textContent = `${Math.round(risk.composite_trust_score)}%`;

        } catch (err) {
            console.error('Failed to load initial safety status:', err);
        }
    }

    startBackgroundSync() {
        setInterval(async () => {
            try {
                const activeTab = document.querySelector('.mode-tab-btn.active')?.getAttribute('data-target');
                if (activeTab === 'operatorView' && window.operatorManager) {
                    window.operatorManager.refreshQueue();
                } else if (activeTab === 'socView' && window.socManager) {
                    window.socManager.refreshSocData();
                }
            } catch (e) {}
        }, CONFIG.REFRESH_INTERVAL_MS);
    }
}

// Start application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.app = new App();
    window.app.init();
});
