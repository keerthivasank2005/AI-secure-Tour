// AI & Geospatial Scenario Simulator Controller
class SimulatorManager {
    constructor() {
        this.activeSimulationInterval = null;
    }

    init() {
        this.bindEvents();
    }

    bindEvents() {
        const triggers = document.querySelectorAll('.scenario-btn-trigger');
        triggers.forEach(btn => {
            btn.addEventListener('click', (e) => {
                const scenario = e.currentTarget.getAttribute('data-scenario');
                if (scenario) this.runScenario(scenario);
            });
        });
    }

    async runScenario(scenarioType) {
        try {
            const res = await ApiService.runScenario(scenarioType);
            const data = res.result;

            // Update UI based on scenario result
            if (scenarioType === 'safe_walk') {
                if (window.mapManager) {
                    window.mapManager.setUserLocation(13.0600, 80.2500, true);
                }
                if (window.visualizerManager) {
                    window.visualizerManager.updateRiskGauge(data.safety_risk, data.level);
                    window.visualizerManager.renderSHAPFactors(data.shap_factors);
                }
                if (window.companionManager) {
                    window.companionManager.showToast('✅ Scenario: Safe Walk simulated. Risk level: SAFE.', 'safe');
                }
            } else if (scenarioType === 'night_dark_alley') {
                if (window.mapManager) {
                    window.mapManager.setUserLocation(13.0900, 80.2900, true);
                }
                if (window.visualizerManager) {
                    window.visualizerManager.updateRiskGauge(data.safety_risk, data.level);
                    window.visualizerManager.renderSHAPFactors(data.shap_factors);
                }
                if (window.companionManager) {
                    window.companionManager.showToast('⚠️ Scenario: Night Walk into High Risk Zone! Risk elevated.', 'warning');
                }
            } else if (scenarioType === 'inactivity_timeout') {
                if (window.companionManager) {
                    window.companionManager.showAdaptiveCheckin("Prolonged Inactivity Detected (120 mins). Please confirm safety.");
                    window.companionManager.showToast('⏳ Scenario: Stationary Inactivity triggered adaptive check-in.', 'warning');
                }
            } else if (scenarioType === 'gps_spoofing_teleport') {
                if (window.mapManager) {
                    window.mapManager.setUserLocation(13.5000, 80.8000, true);
                }
                if (window.companionManager) {
                    window.companionManager.showToast('🚨 GPS Teleportation Spoofing Detected! Integrity Score dropped.', 'critical');
                }
                if (window.socManager) {
                    window.socManager.refreshSocData();
                }
            } else if (scenarioType === 'sos_trigger') {
                if (window.companionManager) {
                    window.companionManager.showToast(`🚨 SOS Triggered! Emergency ID #${data.id}`, 'critical');
                    window.companionManager.showGlobalSOSBanner(data);
                }
                if (window.operatorManager) {
                    window.operatorManager.refreshQueue();
                }
            }

            // Update metric elements if present
            const elSafeRisk = document.getElementById('metricSafetyRisk');
            const elSecRisk = document.getElementById('metricSecurityRisk');
            const elGPSInteg = document.getElementById('metricGPSIntegrity');
            const elCompTrust = document.getElementById('metricCompositeTrust');

            if (elSafeRisk && data.safety_risk !== undefined) elSafeRisk.textContent = `${Math.round(data.safety_risk)}/100`;
            if (elSecRisk && data.security_risk !== undefined) elSecRisk.textContent = `${Math.round(data.security_risk)}/100`;
            if (elGPSInteg && data.gps_integrity_score !== undefined) elGPSInteg.textContent = `${Math.round(data.gps_integrity_score)}%`;
            if (elCompTrust && data.composite_trust_score !== undefined) elCompTrust.textContent = `${Math.round(data.composite_trust_score)}%`;

        } catch (err) {
            console.error(`Simulation ${scenarioType} failed:`, err);
        }
    }
}

window.simulatorManager = new SimulatorManager();
