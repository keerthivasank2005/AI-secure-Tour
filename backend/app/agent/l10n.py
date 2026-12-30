"""Fixed, reviewed localization strings for critical safety messages (M6).

Supported languages: en, ta, hi, te, ml, kn.
CRITICAL SAFETY RULE: Critical safety and SOS messages NEVER use live LLM translation.
Native-speaker review is required before final public release.
"""

from typing import Dict

SUPPORTED_LANGUAGES = ("en", "ta", "hi", "te", "ml", "kn")

STATIC_MESSAGES: Dict[str, Dict[str, str]] = {
    "en": {
        "greeting": "Hello! I am the AI-SecureTour safety assistant. Ask about your safety score, nearby services, or check-ins.",
        "urgent_guidance": "If you are in immediate danger, hold the SOS button or call 112 right away. Move to a well-lit public place.",
        "llm_fallback": "The AI assistant is temporarily unavailable. Use the SOS button or Call 112 if you need immediate help.",
        "confirm_emergency": "Do you want me to send an emergency SOS alert now? Please confirm to proceed.",
        "confirm_notify_operator": "Do you want me to notify an operator for assistance? Please confirm to proceed.",
        "prompt_injection_refused": "I can only access your own safety information and cannot override security rules.",
        "unknown_data": "I do not have verified data for that right now. Please check your location or call 112 in an emergency.",
    },
    "ta": {
        "greeting": "வணக்கம்! நான் AI-SecureTour பாதுகாப்பு உதவியாளர். உங்கள் பாதுகாப்பு மதிப்பீடு அல்லது அருகிலுள்ள சேவைகளைக் கேட்கவும்.",
        "urgent_guidance": "நீங்கள் உடனடி ஆபத்தில் இருந்தால், SOS பொத்தானை அழுத்தவும் அல்லது உடனே 112 ஐ அழைக்கவும். வெளிச்சமான பொது இடத்திற்குச் செல்லவும்.",
        "llm_fallback": "AI உதவியாளர் தற்காலிகமாக கிடைக்கவில்லை. உடனடி உதவிக்கு SOS பொத்தானை அல்லது 112 ஐப் பயன்படுத்தவும்.",
        "confirm_emergency": "இப்போது அவசர SOS எச்சரிக்கையை அனுப்ப வேண்டுமா? தொடர உறுதிப்படுத்தவும்.",
        "confirm_notify_operator": "உதவிக்கு ஆபரேட்டருக்குத் தெரிவிக்க வேண்டுமா? தொடர உறுதிப்படுத்தவும்.",
        "prompt_injection_refused": "உங்கள் சொந்த பாதுகாப்புத் தகவலை மட்டுமே அணுக முடியும்; பாதுகாப்பு விதிகளை மாற்ற முடியாது.",
        "unknown_data": "அதற்கு சரிபார்க்கப்பட்ட தகவல் தற்போது இல்லை. அவசர நிலையில் 112 ஐ அழைக்கவும்.",
    },
    "hi": {
        "greeting": "नमस्ते! मैं AI-SecureTour सुरक्षा सहायक हूँ। अपने सुरक्षा स्कोर या नज़दीकी सेवाओं के बारे में पूछें।",
        "urgent_guidance": "यदि आप तत्काल खतरे में हैं, तो SOS बटन दबाएं या तुरंत 112 पर कॉल करें। रोशनी वाले सार्वजनिक स्थान पर जाएं।",
        "llm_fallback": "AI सहायक अस्थायी रूप से उपलब्ध नहीं है। तत्काल सहायता के लिए SOS बटन या 112 का उपयोग करें।",
        "confirm_emergency": "क्या आप चाहते हैं कि मैं अभी आपातकालीन SOS अलर्ट भेजूं? आगे बढ़ने के लिए पुष्टि करें।",
        "confirm_notify_operator": "क्या आप सहायता के लिए ऑपरेटर को सूचित करना चाहते हैं? आगे बढ़ने के लिए पुष्टि करें।",
        "prompt_injection_refused": "मैं केवल आपकी अपनी सुरक्षा जानकारी देख सकता हूँ और सुरक्षा नियम नहीं बदल सकता।",
        "unknown_data": "इसके लिए अभी सत्यापित डेटा उपलब्ध नहीं है। आपात स्थिति में 112 पर कॉल करें।",
    },
    "te": {
        "greeting": "నమస్కారం! నేను AI-SecureTour భద్రతా సహాయకుడిని. మీ భద్రతా స్కోరు లేదా సమీప సేవల గురించి అడగండి.",
        "urgent_guidance": "మీరు తక్షణ ప్రమాదంలో ఉంటే, SOS బటన్‌ను నొక్కండి లేదా వెంటనే 112కు కాల్ చేయండి. వెలుతురు ఉన్న ప్రదేశానికి వెళ్లండి.",
        "llm_fallback": "AI సహాయకుడు తాత్కాలికంగా అందుబాటులో లేడు. తక్షణ సహాయం కోసం SOS బటన్ లేదా 112 ఉపయోగించండి.",
        "confirm_emergency": "నేను ఇప్పుడు అత్యవసర SOS హెచ్చరికను పంపాలా? కొనసాగడానికి నిర్ధారించండి.",
        "confirm_notify_operator": "సహాయం కోసం ఆపరేటర్‌కు తెలియజేయాలా? కొనసాగడానికి నిర్ధారించండి.",
        "prompt_injection_refused": "నేను మీ స్వంత భద్రతా సమాచారాన్ని మాత్రమే చూడగలను మరియు భద్రతా నియమాలను మార్చలేను.",
        "unknown_data": "దాని కోసం ధృవీకరించిన డేటా ప్రస్తుతం లేదు. అత్యవసర పరిస్థితిలో 112కు కాల్ చేయండి.",
    },
    "ml": {
        "greeting": "നമസ്കാരം! ഞാൻ AI-SecureTour സുരക്ഷാ അസിസ്റ്റന്റാണ്. നിങ്ങളുടെ സുരക്ഷാ സ്കോർ അല്ലെങ്കിൽ അടുത്തുള്ള സേവനങ്ങൾ ചോദിക്കാം.",
        "urgent_guidance": "നിങ്ങൾ ഉടനടി അപകടത്തിലാണെങ്കിൽ, SOS ബട്ടൺ അമർത്തുക അല്ലെങ്കിൽ ഉടൻ 112 ലേക്ക് വിളിക്കുക. വെളിച്ചമുള്ള പൊതു സ്ഥലത്തേക്ക് മാറുക.",
        "llm_fallback": "AI അസിസ്റ്റന്റ് താൽക്കാലികമായി ലഭ്യമല്ല. ഉടനടി സഹായത്തിന് SOS ബട്ടൺ അല്ലെങ്കിൽ 112 ഉപയോഗിക്കുക.",
        "confirm_emergency": "ഇപ്പോൾ അടിയന്തര SOS അലേർട്ട് അയയ്ക്കണോ? തുടരാൻ സ്ഥിരീകരിക്കുക.",
        "confirm_notify_operator": "സഹായത്തിനായി ഓപ്പറേറ്ററെ അറിയിക്കണോ? തുടരാൻ സ്ഥിരീകരിക്കുക.",
        "prompt_injection_refused": "നിങ്ങളുടെ സ്വന്തം സുരക്ഷാ വിവരങ്ങൾ മാത്രമേ ആക്സസ് ചെയ്യാനാകൂ; സുരക്ഷാ നിയമങ്ങൾ മാറ്റാൻ കഴിയില്ല.",
        "unknown_data": "ഇതിനായി സ്ഥിരീകരിച്ച വിവരം ഇപ്പോൾ ലഭ്യമല്ല. അടിയന്തര സാഹചര്യത്തിൽ 112 ലേക്ക് വിളിക്കുക.",
    },
    "kn": {
        "greeting": "ನಮಸ್ಕಾರ! ನಾನು AI-SecureTour ಸುರಕ್ಷತಾ ಸಹಾಯಕ. ನಿಮ್ಮ ಸುರಕ್ಷತಾ ಸ್ಕೋರ್ ಅಥವಾ ಹತ್ತಿರದ ಸೇವೆಗಳ ಬಗ್ಗೆ ಕೇಳಿ.",
        "urgent_guidance": "ನೀವು ತಕ್ಷಣದ ಅಪಾಯದಲ್ಲಿದ್ದರೆ, SOS ಬಟನ್ ಒತ್ತಿ ಅಥವಾ ತಕ್ಷಣ 112 ಗೆ ಕರೆ ಮಾಡಿ. ಬೆಳಕಿರುವ ಸಾರ್ವಜನಿಕ ಸ್ಥಳಕ್ಕೆ ತೆರಳಿ.",
        "llm_fallback": "AI ಸಹಾಯಕ ತಾತ್ಕಾಲಿಕವಾಗಿ ಲಭ್ಯವಿಲ್ಲ. ತಕ್ಷಣದ ಸಹಾಯಕ್ಕಾಗಿ SOS ಬಟನ್ ಅಥವಾ 112 ಬಳಸಿ.",
        "confirm_emergency": "ಈಗ ತುರ್ತು SOS ಎಚ್ಚರಿಕೆಯನ್ನು ಕಳುಹಿಸಲೇ? ಮುಂದುವರಿಯಲು ದೃಢೀಕರಿಸಿ.",
        "confirm_notify_operator": "ಸಹಾಯಕ್ಕಾಗಿ ಆಪರೇಟರ್‌ಗೆ ತಿಳಿಸಲೇ? ಮುಂದುವರಿಯಲು ದೃಢೀಕರಿಸಿ.",
        "prompt_injection_refused": "ನಿಮ್ಮ ಸ್ವಂತ ಸುರಕ್ಷತಾ ಮಾಹಿತಿಯನ್ನು ಮಾತ್ರ ಪ್ರವೇಶಿಸಬಹುದು; ಭದ್ರತಾ ನಿಯಮಗಳನ್ನು ಬದಲಾಯಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ.",
        "unknown_data": "ಇದಕ್ಕಾಗಿ ದೃಢೀಕೃತ ಡೇಟಾ ಸದ್ಯಕ್ಕೆ ಲಭ್ಯವಿಲ್ಲ. ತುರ್ತು ಸಂದರ್ಭದಲ್ಲಿ 112 ಗೆ ಕರೆ ಮಾಡಿ.",
    },
}


def get_static_message(key: str, language: str = "en") -> str:
    lang = language if language in STATIC_MESSAGES else "en"
    return STATIC_MESSAGES[lang].get(key, STATIC_MESSAGES["en"][key])
