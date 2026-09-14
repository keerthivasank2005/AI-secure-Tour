// Multilingual AI Emergency Assistant Controller
class AssistantManager {
    constructor() {
        this.selectedLanguage = 'en';
    }

    init() {
        this.bindEvents();
    }

    bindEvents() {
        const sendBtn = document.getElementById('btnSendChat');
        const chatInput = document.getElementById('chatInput');
        const langSelect = document.getElementById('chatLanguageSelect');

        if (sendBtn && chatInput) {
            sendBtn.addEventListener('click', () => this.sendMessage());
            chatInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') this.sendMessage();
            });
        }

        if (langSelect) {
            langSelect.addEventListener('change', (e) => {
                this.selectedLanguage = e.target.value;
                this.addMessage('ai', this.getGreetingForLang(this.selectedLanguage));
            });
        }

        const chips = document.querySelectorAll('.chip-btn[data-prompt]');
        chips.forEach(chip => {
            chip.addEventListener('click', () => {
                const promptText = chip.getAttribute('data-prompt');
                if (chatInput) {
                    chatInput.value = promptText;
                    this.sendMessage();
                }
            });
        });
    }

    getGreetingForLang(lang) {
        const greetings = {
            en: "Hello Keerthi! I am your AI Safety Guardian. How can I assist your safe journey today?",
            ta: "வணக்கம் கீர்த்தி! நான் உங்கள் AI பாதுகாப்பு உதவியாளர். உங்களுக்கு என்ன உதவி வேண்டும்?",
            hi: "नमस्ते कीर्ति! मैं आपकी AI सुरक्षा सहायक हूँ। मैं आपकी क्या मदद कर सकती हूँ?",
            te: "నమస్కారం కీర్తి! నేను మీ AI భద్రతా సహాయకుడిని. మీకు ఎలాంటి సహాయం కావాలి?",
            ml: "നമസ്കാരം കീർത്തി! ഞാൻ നിങ്ങളുടെ AI സുരക്ഷാ സഹായിയാണ്. എന്ത് സഹായമാണ് വേണ്ടത്?",
            kn: "ನಮಸ್ಕಾರ ಕೀರ್ತಿ! ನಾನು ನಿಮ್ಮ AI ಸುರಕ್ಷತಾ ಸಹಾಯಕ. ನಾನು ನಿಮಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡಲಿ?"
        };
        return greetings[lang] || greetings.en;
    }

    async sendMessage() {
        const input = document.getElementById('chatInput');
        if (!input || !input.value.trim()) return;

        const text = input.value.trim();
        input.value = '';

        this.addMessage('user', text);

        try {
            const res = await ApiService.sendChatMessage(CONFIG.DEFAULT_USER_ID, text, this.selectedLanguage);
            this.addMessage('ai', res.reply);

            if (res.escalate_to_sos) {
                if (window.companionManager) {
                    window.companionManager.showToast('🚨 Critical distress detected in message! One-tap SOS ready.', 'critical');
                }
            }

            // Optional speech synthesis
            this.speakReply(res.reply);
        } catch (err) {
            console.error('Chat failed:', err);
            this.addMessage('ai', "⚠️ Network alert: If you are in immediate danger, press the RED SOS PANIC BUTTON immediately.");
        }
    }

    addMessage(sender, text) {
        const box = document.getElementById('chatMessagesBox');
        if (!box) return;

        const bubble = document.createElement('div');
        bubble.className = `chat-bubble ${sender}`;
        bubble.textContent = text;
        box.appendChild(bubble);

        box.scrollTop = box.scrollHeight;
    }

    speakReply(text) {
        if ('speechSynthesis' in window) {
            try {
                const utterance = new SpeechSynthesisUtterance(text);
                utterance.rate = 1.0;
                window.speechSynthesis.speak(utterance);
            } catch (e) {
                // Speech synthesis failure silently ignored
            }
        }
    }
}

window.assistantManager = new AssistantManager();
