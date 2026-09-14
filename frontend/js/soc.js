// Cybersecurity SOC & Honeytoken Defense Controller
class SocManager {
    constructor() {
        this.honeytokenHits = [];
    }

    init() {
        this.bindEvents();
        this.refreshSocData();
    }

    bindEvents() {
        const btnTrap = document.getElementById('btnTriggerHoneytokenTrap');
        if (btnTrap) {
            btnTrap.addEventListener('click', () => this.simulateHoneytokenAttack());
        }
    }

    async refreshSocData() {
        try {
            const status = await ApiService.getSecurityStatus();
            const hits = await ApiService.getHoneytokens();

            this.honeytokenHits = hits || [];

            const elSecScore = document.getElementById('socRiskScoreVal');
            const elHitsCount = document.getElementById('socHoneyHitsCount');
            const elFlaggedIps = document.getElementById('socFlaggedIpsCount');

            if (elSecScore) elSecScore.textContent = `${Math.round(status.security_risk_score || 0)}/100`;
            if (elHitsCount) elHitsCount.textContent = status.honeytoken_hits_count || 0;
            if (elFlaggedIps) elFlaggedIps.textContent = (status.blacklisted_ips || []).length;

            this.renderHoneytokenTable();
        } catch (err) {
            console.error('Failed to refresh SOC data:', err);
        }
    }

    renderHoneytokenTable() {
        const tbody = document.getElementById('honeytokenTableBody');
        if (!tbody) return;

        if (this.honeytokenHits.length === 0) {
            tbody.innerHTML = `<tr><td colspan="4" style="text-align:center; color:var(--text-muted); padding:16px;">No decoy triggers logged. Decoys armed.</td></tr>`;
            return;
        }

        let html = '';
        this.honeytokenHits.slice(-8).reverse().forEach(h => {
            html += `
                <tr>
                    <td class="mono" style="color:var(--critical); font-weight:600;">${h.endpoint}</td>
                    <td class="mono">${h.client_ip}</td>
                    <td><span class="chip-btn" style="background:rgba(239,68,68,0.2); color:var(--critical);">${h.action_taken}</span></td>
                    <td class="mono" style="color:var(--text-muted); font-size:0.75rem;">${new Date(h.timestamp).toLocaleTimeString()}</td>
                </tr>
            `;
        });

        tbody.innerHTML = html;
    }

    async simulateHoneytokenAttack() {
        try {
            const res = await ApiService.triggerHoneytokenTrap();
            alert(`🚨 HONEYTOKEN TRAP ENGAGED!\n\nEndpoint: /security/internal-debug-keys\nAction: ${res.action_taken}\nDecoy Secret Leaked to Attacker.`);
            await this.refreshSocData();
        } catch (err) {
            console.error('Honeytoken trap failed:', err);
        }
    }
}

window.socManager = new SocManager();
