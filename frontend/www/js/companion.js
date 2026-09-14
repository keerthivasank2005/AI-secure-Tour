// Tourist Safety Companion Controller
class CompanionManager {
    constructor() {
        this.abortTimer = null;
        this.abortSecondsLeft = 3;
        this.activeCheckinTimer = null;
        this.checkinSecondsLeft = 60;
        this.currentSOSId = null;
    }

    init() {
        this.bindEvents();
        this.refreshCompanionStatus();
    }

    bindEvents() {
        const sosBtn = document.getElementById('btnTriggerSOS');
        if (sosBtn) {
            sosBtn.addEventListener('click', () => this.startSOSAbortSequence());
        }

        const abortBtn = document.getElementById('btnAbortSOS');
        if (abortBtn) {
            abortBtn.addEventListener('click', () => this.cancelSOSAbortSequence());
        }

        const btnCheckinSafe = document.getElementById('btnCheckinSafe');
        if (btnCheckinSafe) {
            btnCheckinSafe.addEventListener('click', () => this.respondCheckin('SAFE'));
        }

        const btnCheckinNeedHelp = document.getElementById('btnCheckinNeedHelp');
        if (btnCheckinNeedHelp) {
            btnCheckinNeedHelp.addEventListener('click', () => this.respondCheckin('SOS'));
        }
    }

    startSOSAbortSequence() {
        const modal = document.getElementById('abortModal');
        const numElem = document.getElementById('abortCountdownNum');
        if (!modal || !numElem) return;

        this.abortSecondsLeft = 3;
        numElem.textContent = this.abortSecondsLeft;
        modal.classList.add('active');

        // Play audio alert click if supported
        this.playBeep(880, 0.15);

        this.abortTimer = setInterval(() => {
            this.abortSecondsLeft--;
            numElem.textContent = this.abortSecondsLeft;
            this.playBeep(880, 0.15);

            if (this.abortSecondsLeft <= 0) {
                clearInterval(this.abortTimer);
                modal.classList.remove('active');
                this.executeSOSDispatch();
            }
        }, 1000);
    }

    cancelSOSAbortSequence() {
        if (this.abortTimer) {
            clearInterval(this.abortTimer);
        }
        const modal = document.getElementById('abortModal');
        if (modal) modal.classList.remove('active');
        this.showToast('SOS Aborted. Stay safe!', 'info');
    }

    async executeSOSDispatch() {
        const consentLocation = document.getElementById('consentLocation')?.checked ?? true;
        const consentMedical = document.getElementById('consentMedical')?.checked ?? true;
        const consentRoute = document.getElementById('consentRoute')?.checked ?? true;

        const [lat, lon] = window.mapManager ? window.mapManager.currentCoords : [13.0600, 80.2500];

        const payload = {
            tourist_id: CONFIG.DEFAULT_USER_ID,
            tourist_name: CONFIG.DEFAULT_USER_NAME,
            emergency_type: 'personal_safety',
            latitude: lat,
            longitude: lon,
            speed: 0.0,
            consent: {
                share_exact_location: consentLocation,
                share_medical_info: consentMedical,
                share_last_known_route: consentRoute
            }
        };

        try {
            const res = await ApiService.triggerSOS(payload);
            this.currentSOSId = res.id;

            // Highlight on map
            if (window.mapManager) {
                window.mapManager.addEmergencyMarker(lat, lon, CONFIG.DEFAULT_USER_NAME, res.id);
            }

            // Update UI
            this.showGlobalSOSBanner(res);
            this.showToast(`🚨 SOS #${res.id} DISPATCHED TO EMERGENCY HUB!`, 'critical');
            
            // Refresh operator queue if open
            if (window.operatorManager) {
                window.operatorManager.refreshQueue();
            }
        } catch (err) {
            console.error('Failed to trigger SOS:', err);
            this.showToast('Failed to dispatch SOS. Please call emergency services directly.', 'critical');
        }
    }

    showGlobalSOSBanner(sosData) {
        const banner = document.getElementById('globalSOSBanner');
        const textElem = document.getElementById('globalSOSText');
        if (banner && textElem) {
            textElem.textContent = `🚨 ACTIVE EMERGENCY #${sosData.id} (${sosData.emergency_type.toUpperCase()}) - Status: ${sosData.status} | Trust Score: ${Math.round(sosData.emergency_trust_score)}%`;
            banner.style.display = 'flex';
        }
    }

    showAdaptiveCheckin(promptMsg = "Stationary period detected in monitored zone. Please confirm you are safe.") {
        const card = document.getElementById('adaptiveCheckinCard');
        const promptElem = document.getElementById('checkinPromptText');
        const timerElem = document.getElementById('checkinTimerNum');

        if (!card || !promptElem || !timerElem) return;

        promptElem.textContent = promptMsg;
        card.classList.add('active');
        this.checkinSecondsLeft = 60;
        timerElem.textContent = `01:00`;

        if (this.activeCheckinTimer) clearInterval(this.activeCheckinTimer);

        this.activeCheckinTimer = setInterval(() => {
            this.checkinSecondsLeft--;
            const mins = String(Math.floor(this.checkinSecondsLeft / 60)).padStart(2, '0');
            const secs = String(this.checkinSecondsLeft % 60).padStart(2, '0');
            timerElem.textContent = `${mins}:${secs}`;

            if (this.checkinSecondsLeft <= 0) {
                clearInterval(this.activeCheckinTimer);
                this.respondCheckin('TIMEOUT');
            }
        }, 1000);
    }

    async respondCheckin(responseType) {
        const card = document.getElementById('adaptiveCheckinCard');
        if (card) card.classList.remove('active');
        if (this.activeCheckinTimer) clearInterval(this.activeCheckinTimer);

        try {
            if (responseType === 'SOS') {
                this.executeSOSDispatch();
                return;
            }

            const res = await ApiService.respondCheckin(responseType);
            this.showToast(res.message, responseType === 'SAFE' ? 'safe' : 'critical');

            if (responseType === 'TIMEOUT') {
                this.startSOSAbortSequence();
            }
        } catch (err) {
            console.error('Error responding to checkin:', err);
        }
    }

    async refreshCompanionStatus() {
        try {
            const status = await ApiService.getCompanionStatus();
            const compElem = document.getElementById('companionStatusText');
            if (compElem) {
                compElem.textContent = `${status.status_summary} (Trusted Contacts: ${status.trusted_contacts_count})`;
            }
        } catch (err) {
            console.error('Failed to get companion status:', err);
        }
    }

    playBeep(freq = 600, duration = 0.1) {
        try {
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.frequency.value = freq;
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start();
            gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + duration);
            osc.stop(ctx.currentTime + duration);
        } catch (e) {
            // Audio context not allowed without prior gesture
        }
    }

    showToast(msg, type = 'info') {
        const toast = document.createElement('div');
        toast.style.position = 'fixed';
        toast.style.bottom = '24px';
        toast.style.left = '50%';
        toast.style.transform = 'translateX(-50%)';
        toast.style.background = type === 'critical' ? '#EF4444' : (type === 'safe' ? '#10B981' : '#0E1726');
        toast.style.color = '#FFFFFF';
        toast.style.padding = '10px 20px';
        toast.style.borderRadius = '9999px';
        toast.style.border = '1px solid rgba(255,255,255,0.2)';
        toast.style.boxShadow = '0 8px 30px rgba(0,0,0,0.5)';
        toast.style.zIndex = '9999';
        toast.style.fontWeight = '600';
        toast.style.fontSize = '0.85rem';
        toast.textContent = msg;

        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 4000);
    }
}

window.companionManager = new CompanionManager();
