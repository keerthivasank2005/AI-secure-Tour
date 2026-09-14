// Dynamic Visualizer for SHAP Explanations & Risk Metrics
class VisualizerManager {
    static updateRiskGauge(score, level) {
        const scoreElem = document.getElementById('gaugeScore');
        const levelElem = document.getElementById('riskLevelPill');
        const progressCircle = document.getElementById('gaugeProgress');

        if (!scoreElem || !levelElem || !progressCircle) return;

        scoreElem.textContent = Math.round(score);

        // Circular stroke math (perimeter is 2 * PI * 70 = 440)
        const circumference = 440;
        const offset = circumference - (score / 100) * circumference;
        progressCircle.style.strokeDashoffset = offset;

        // Colors & Level styling
        levelElem.className = 'risk-level-pill';
        if (level === 'SAFE') {
            levelElem.classList.add('level-safe');
            levelElem.innerHTML = '🛡️ SAFE ZONE';
            progressCircle.style.stroke = '#10B981';
        } else if (level === 'WARNING') {
            levelElem.classList.add('level-warning');
            levelElem.innerHTML = '⚠️ ELEVATED RISK';
            progressCircle.style.stroke = '#F59E0B';
        } else if (level === 'HIGH') {
            levelElem.classList.add('level-high');
            levelElem.innerHTML = '🚨 HIGH DANGER';
            progressCircle.style.stroke = '#F97316';
        } else {
            levelElem.classList.add('level-critical');
            levelElem.innerHTML = '🔥 CRITICAL THREAT';
            progressCircle.style.stroke = '#EF4444';
        }
    }

    static renderSHAPFactors(factors = [], containerId = 'shapContainer') {
        const container = document.getElementById(containerId);
        if (!container) return;

        if (!factors || factors.length === 0) {
            container.innerHTML = `<div style="color:var(--text-muted); font-size:0.75rem; text-align:center; padding:10px;">No active anomaly contributors. Normal baseline.</div>`;
            return;
        }

        let html = '';
        factors.forEach(f => {
            const impactVal = Math.round(f.impact || 0);
            const isPos = impactVal >= 0;
            const pct = Math.min(100, Math.abs(impactVal) * 2.5);

            html += `
                <div class="shap-bar-item">
                    <div style="width:110px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; color:var(--text-secondary);">
                        ${f.display_name || f.feature_name}
                    </div>
                    <div class="shap-bar-track">
                        <div class="shap-bar-fill ${isPos ? 'shap-pos' : 'shap-neg'}" style="width: ${pct}%;"></div>
                    </div>
                    <div class="mono" style="width:45px; text-align:right; font-weight:700; color:${isPos ? 'var(--critical)' : 'var(--safe)'};">
                        ${isPos ? '+' : ''}${impactVal}
                    </div>
                </div>
            `;
        });

        container.innerHTML = html;
    }
}

window.visualizerManager = VisualizerManager;
