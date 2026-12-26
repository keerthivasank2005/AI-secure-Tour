from fastapi import APIRouter, Depends
from typing import Dict, Any, List
from app.core.security import get_current_user
from app.models.schemas import AssistantChatRequest, AssistantChatResponse

router = APIRouter(prefix="/assistant", tags=["Multilingual AI Emergency Assistant"])

MULTILINGUAL_KNOWLEDGE_BASE = {
    "en": {
        "greeting": "Hello! I am AI-SecureTour Assistant. How can I assist with your safety and navigation today?",
        "lost": "Do not panic. Stay in well-lit public corridors. The nearest Police Tourist Help Post is 800m north at Triplicane Station. Would you like me to share walking directions or activate SOS?",
        "danger": "🚨 EMERGENCY DETECTED: Your safety is the highest priority. Please press ACTIVATE SOS or call Police 112 immediately. I have locked your coordinates for responder dispatch.",
        "safe": "You are currently in a designated Safe Tourist Zone with 24/7 CCTV surveillance and verified patrol teams.",
        "medical": "Medical emergency recognized. Rajiv Gandhi Government General Hospital (RGGGH Trauma Outpost) is 1.2km away. Emergency ambulance 108 is available.",
        "group_drift": "Notice: You are currently separated from your travel group mesh by over 150 meters."
    },
    "ta": {
        "greeting": "வணக்கம்! நான் AI-SecureTour பாதுகாப்பு உதவியாளர். உங்கள் பாதுகாப்பு மற்றும் வழிசெலுத்தலுக்கு நான் எவ்வாறு உதவ முடியும்?",
        "lost": "பயப்பட வேண்டாம். வெளிச்சமான பகுதியில் இருங்கள். அருகில் உள்ள திருவல்லிக்கேணி சுற்றுலா காவல் உதவி மையம் 800 மீ தொலைவில் உள்ளது. அவசர SOS இயக்க வேண்டுமா?",
        "danger": "🚨 அவசர எச்சரிக்கை: உங்கள் பாதுகாப்பு மிக முக்கியம். தயவுசெய்து SOS பொத்தானை அழுத்தவும் அல்லது காவல்துறை 112 ஐ அழைக்கவும்.",
        "safe": "நீங்கள் தற்போது 24/7 கண்காணிப்பு உள்ள பாதுகாப்பான சுற்றுலா மண்டலத்தில் உள்ளீர்கள்.",
        "medical": "மருத்துவ அவசரம்: ராஜீவ் காந்தி அரசு பொது மருத்துவமனை 1.2 கி.மீ தொலைவில் உள்ளது. ஆம்புலன்ஸ் எண்: 108.",
        "group_drift": "எச்சரிக்கை: நீங்கள் உங்கள் பயணக் குழுவை விட்டு 150 மீட்டருக்கு மேல் விலகி உள்ளீர்கள்."
    },
    "hi": {
        "greeting": "नमस्ते! मैं AI-SecureTour सुरक्षा सहायक हूँ। आज आपकी सुरक्षा और मार्गदर्शन में कैसे मदद कर सकता हूँ?",
        "lost": "घबराएं नहीं। रोशनी वाले सार्वजनिक क्षेत्र में रहें। निकटतम पुलिस पर्यटक सहायता केंद्र 800 मीटर दूर है। क्या आपको सुरक्षित दिशा या SOS चाहिए?",
        "danger": "🚨 आपातकालीन चेतावनी: आपकी सुरक्षा सर्वोच्च प्राथमिकता है। कृपया तुरंत SOS बटन दबाएं या पुलिस 112 पर कॉल करें।",
        "safe": "आप वर्तमान में 24/7 निगरानी वाले सुरक्षित पर्यटक क्षेत्र में हैं।",
        "medical": "चिकित्सा आपातकाल: निकटतम राजीव गांधी सरकारी अस्पताल 1.2 किमी दूर है। एम्बुलेंस 108 उपलब्ध है।",
        "group_drift": "चेतावनी: आप अपने यात्रा समूह से 150 मीटर से अधिक दूर हो गए हैं।"
    },
    "te": {
        "greeting": "నమస్కారం! నేను AI-SecureTour భద్రతా సహాయకుడిని. మీ భద్రత మరియు మార్గదర్శకత్వంలో నేను ఎలా సహాయపడగలను?",
        "lost": "కంగారు పడవద్దు. వెలుతురు ఉన్న ప్రాంతంలో ఉండండి. సమీపంలోని పోలీస్ టూరిస్ట్ హెల్ప్ పోస్ట్ 800 మీటర్ల దూరంలో ఉంది. మీరు SOS ని సక్రియం చేయాలనుకుంటున్నారా?",
        "danger": "🚨 అత్యవసర హెచ్చరిక: మీ భద్రతే మా ప్రథమ ప్రాధాన్యత. దయచేసి వెంటనే SOS బటన్ నొక్కండి లేదా 112 కు కాల్ చేయండి.",
        "safe": "మీరు ప్రస్తుతం 24/7 పర్యవేక్షణ గల సురక్షిత జోన్‌లో ఉన్నారు.",
        "medical": "వైద్య అత్యవసరం: సమీప రాజీవ్ గాంధీ ఆసుపత్రి 1.2 కి.మీ దూరంలో ఉంది. అంబులెన్స్ 108 అందుబాటులో ఉంది.",
        "group_drift": "హెచ్చరిక: మీరు మీ ప్రయాణ బృందం నుండి 150 మీటర్ల కంటే ఎక్కువ దూరంలో ఉన్నారు."
    },
    "ml": {
        "greeting": "നമസ്കാരം! ഞാൻ AI-SecureTour സുരക്ഷാ അസിസ്റ്റന്റാണ്. നിങ്ങളുടെ സുരക്ഷയ്ക്ക് എങ്ങനെ സഹായിക്കാം?",
        "lost": "ഭയപ്പെടേണ്ടതില്ല. വെളിച്ചമുള്ള സ്ഥലത്ത് നിൽക്കുക. അടുത്തുള്ള പോലീസ് ടൂറിസ്റ്റ് ഹെൽപ്പ് പോസ്റ്റ് 800 മീറ്റർ അകലെയാണ്. SOS സഹായം ആവശ്യമുണ്ടോ?",
        "danger": "🚨 അടിയന്തര മുന്നറിയിപ്പ്: നിങ്ങളുടെ സുരക്ഷയ്ക്കാണ് പ്രഥമ പരിഗണന. ദയവായി ഉടൻ തന്നെ SOS സജീവമാക്കുക അല്ലെങ്കിൽ പോലീസ് 112 ലേക്ക് വിളിക്കുക.",
        "safe": "നിങ്ങൾ ഇപ്പോൾ 24/7 സിസിടിവി നിരീക്ഷണമുള്ള സുരക്ഷിത മേഖലയിലാണ്.",
        "medical": "മെഡിക്കൽ എമർജൻസി: രാജീവ് ഗാന്ധി ജനറൽ ആശുപത്രി 1.2 കി.മീ അകലെയാണ്. ആംബുലൻസ്: 108.",
        "group_drift": "മുന്നറിയിപ്പ്: നിങ്ങൾ നിങ്ങളുടെ ഗ്രൂപ്പിൽ നിന്ന് 150 മീറ്ററിലധികം ദൂരത്തിലാണ്."
    },
    "kn": {
        "greeting": "ನಮಸ್ಕಾರ! ನಾನು AI-SecureTour ಸುರಕ್ಷತಾ ಸಹಾಯಕ. ನಿಮ್ಮ ಸುರಕ್ಷತೆ ಮತ್ತು ಮಾರ್ಗದರ್ಶನಕ್ಕಾಗಿ ನಾನು ಹೇಗೆ ಸಹಾಯ ಮಾಡಲಿ?",
        "lost": "ಹೆದರಬೇಡಿ. ಬೆಳಕಿರುವ ಸಾರ್ವಜನಿಕ ಸ್ಥಳದಲ್ಲಿ ಇರಿ. ಹತ್ತಿರದ ಪೊಲೀಸ್ ಪ್ರವಾಸಿ ಸಹಾಯ ಕೇಂದ್ರವು 800 ಮೀ ದೂರದಲ್ಲಿದೆ. SOS ಸಕ್ರಿಯಗೊಳಿಸಬೇಕೆ?",
        "danger": "🚨 ತುರ್ತು ಎಚ್ಚರಿಕೆ: ನಿಮ್ಮ ಸುರಕ್ಷತೆ ಅತ್ಯಂತ ಮುಖ್ಯ. ದಯವಿಟ್ಟು ತಕ್ಷಣ SOS ಬಟನ್ ಒತ್ತಿ ಅಥವಾ ಪೊಲೀಸ್ 112 ಗೆ ಕರೆ ಮಾಡಿ.",
        "safe": "ನೀವು ಪ್ರಸ್ತುತ 24/7 ಕಣ್ಗಾವಲು ಹೊಂದಿರುವ ಸುರಕ್ಷಿತ ಪ್ರವಾಸಿ ವಲಯದಲ್ಲಿದ್ದೀರಿ.",
        "medical": "ವೈದ್ಯಕೀಯ ತುರ್ತುಸ್ಥಿತಿ: ರಾಜೀವ್ ಗಾಂಧಿ ಆಸ್ಪತ್ರೆ 1.2 ಕಿ.ಮೀ ದೂರದಲ್ಲಿದೆ. ಆಂಬ್ಯುಲೆನ್ಸ್: 108.",
        "group_drift": "ಎಚ್ಚರಿಕೆ: ನೀವು ನಿಮ್ಮ ಗುಂಪಿನಿಂದ 150 ಮೀಟರ್‌ಗಿಂತ ಹೆಚ್ಚು ದೂರದಲ್ಲಿದ್ದೀರಿ."
    }
}


@router.post("/chat", response_model=AssistantChatResponse)
async def chat_with_assistant(
    payload: AssistantChatRequest,
    _current_user: Dict[str, Any] = Depends(get_current_user),
):
    msg_lower = payload.message.lower()
    lang = payload.language if payload.language in MULTILINGUAL_KNOWLEDGE_BASE else "en"
    kb = MULTILINGUAL_KNOWLEDGE_BASE[lang]

    if any(w in msg_lower for w in ["danger", "help", "attack", "threat", "scared", "stalk", "emergency", "காப்பாற்று", "ஆபத்து", "खतरा", "मदद", "ఆపద", "ಸಂಕಷ್ಟ"]):
        reply = kb["danger"]
        intent = "SOS_ESCALATION"
        escalate = True
        actions = ["PRESS_SOS", "CALL_POLICE_112", "SHARE_LIVE_COORDINATES"]
    elif any(w in msg_lower for w in ["lost", "where am i", "direction", "route", "வழி தெரியவில்லை", "रास्ता", "దారి తప్పిపోయాను"]):
        reply = kb["lost"]
        intent = "LOST_GUIDANCE"
        escalate = False
        actions = ["VIEW_SAFE_ROUTE", "FIND_NEARBY_POLICE", "CALL_HELPDESK"]
    elif any(w in msg_lower for w in ["hospital", "doctor", "medical", "injury", "bleeding", "மருத்துவமனை", "अस्पताल", "డాక్టర్"]):
        reply = kb["medical"]
        intent = "MEDICAL_EMERGENCY"
        escalate = True
        actions = ["CALL_AMBULANCE_108", "SHOW_HOSPITALS_ON_MAP"]
    elif any(w in msg_lower for w in ["drift", "group", "lost friends", "friends", "குழு", "दोस्त"]):
        reply = kb["group_drift"]
        intent = "GROUP_DRIFT"
        escalate = False
        actions = ["OPEN_GROUP_RADAR", "NAVIGATE_TO_LEADER"]
    else:
        reply = kb["greeting"]
        intent = "SAFE_QUERY"
        escalate = False
        actions = ["CHECK_SAFETY_SCORE", "VIEW_SAFETY_HEATMAP", "SILENT_COMPANION"]

    return AssistantChatResponse(
        reply=reply,
        language=lang,
        detected_intent=intent,
        escalate_to_sos=escalate,
        suggested_actions=actions,
        nearby_safe_points=[
            {"name": "Triplicane Police Tourist Desk", "distance": "800m", "type": "POLICE"},
            {"name": "Central Plaza Safe Haven", "distance": "400m", "type": "SAFE_HAVEN"}
        ]
    )
