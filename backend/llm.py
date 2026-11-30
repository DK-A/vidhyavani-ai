"""Socratic Explore engine (Curated Q&A + Wikipedia Knowledge + optional LLM)."""

from __future__ import annotations

import json
import os
import re
from typing import Any
from urllib.parse import quote

import httpx


def is_llm_configured() -> bool:
    key = os.getenv("LLM_API_KEY", "").strip()
    return bool(key and key != "your_key_here")


def judge_unclear_answer(
    utterance: str,
    question: str,
    allowed_misconceptions: list[str],
) -> tuple[str, str | None] | None:
    """Ask optional LLM to classify an unclear answer into strict JSON."""
    if not is_llm_configured():
        return None

    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    api_key = os.getenv("LLM_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()

    prompt = (
        "You are grading a school student's spoken answer (Tamil/Hindi/Kannada/English/code-mixed). "
        'Return ONLY JSON: {"verdict":"correct|partial|misconception|unclear","misconception_id":null|"<id>"}.\n'
        f"Question: {question}\n"
        f"Allowed misconception IDs: {allowed_misconceptions}\n"
        f'Student said: "{utterance}"'
    )

    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "temperature": 0,
                    "max_tokens": 60,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"].strip()
            data: dict[str, Any] = json.loads(content)
            v = data.get("verdict")
            mid = data.get("misconception_id")
            if v not in {"correct", "partial", "misconception", "unclear"}:
                return None
            if v == "misconception" and mid not in allowed_misconceptions:
                return "unclear", None
            return v, mid if v == "misconception" else None
    except Exception:
        return None


# Curated Science, Math & Everyday Q&A packs (real explanation + Socratic follow-up)
_EXPLORE_PACKS: list[tuple[tuple[str, ...], dict[str, list[str]]]] = [
    (
        ("cricket", "bat", "ball", "sport", "football", "throw", "six", "spin", "swing"),
        {
            "en": [
                "Cricket is played between two teams of 11 players on a 22-yard pitch — and it's full of physics! When a batter hits a six, what force pulls the ball back down to the ground?",
                "Spinners use air pressure (the Magnus effect) and seam angle to curve the ball in mid-air. Why do you think a ball slows down faster on thick grass than on a smooth pitch?",
                "Great thinking! Speed, angle, and friction decide every boundary. Want to test your Force & Motion skills in a 5-minute Science Sprint?",
            ],
            "ta": [
                "கிரிக்கெட் 11 வீரர்கள் கொண்ட இரு அணிகளுக்கு இடையே 22 கெஜம் ஆடுகளத்தில் விளையாடப்படுகிறது! சிக்ஸர் அடிக்கும்போது, பந்தை மீண்டும் கீழே இழுக்கும் விசை எது?",
                "சுழற்பந்து காற்றழுத்தத்தால் திசை மாறுகிறது! புல் தரையில் பந்து ஏன் வேகமாக நிற்கிறது என்று நினைக்கிறாய்?",
                "சூப்பர்! Learn பிரிவில் உள்ள 'Force & Pressure' பாடத்தில் இதை இன்னும் ஆழமாகப் பார்க்கலாம்!",
            ],
            "hi": [
                "क्रिकेट 22 गज की पिच पर 11-11 खिलाड़ियों की दो टीमों के बीच खेला जाता है! छक्का लगने पर गेंद को वापस नीचे कौन-सा बल खींचता है?",
                "स्पिन गेंद हवा के दबाव से घूमती है! घास के मैदान पर गेंद चिकनी पिच से जल्दी क्यों रुकती है?",
                "बहुत बढ़िया! Learn में 'Force & Pressure' पाठ खोलकर अपनी गति और बल की समझ जांचें!",
            ],
            "kn": [
                "ಕ್ರಿಕೆಟ್ 22 ಗಜಗಳ ಪಿಚ್‌ನಲ್ಲಿ 11 ಆಟಗಾರರ ಎರಡು ತಂಡಗಳ ನಡುವೆ ನಡೆಯುತ್ತದೆ! ಸಿಕ್ಸರ್ ಹೊಡೆದಾಗ ಚೆಂಡನ್ನು ಕೆಳಗೆ ಎಳೆಯುವ ಬಲ ಯಾವುದು?",
                "ಸ್ಪಿನ್ ಚೆಂಡು ಗಾಳಿಯ ಒತ್ತಡದಿಂದ ತಿರುಗುತ್ತದೆ! ಹುಲ್ಲಿನ ಮೇಲೆ ಚೆಂಡು ಬೇಗ ಯಾಕೆ ನಿಲ್ಲುತ್ತದೆ?",
                "ಚೆನ್ನಾಗಿದೆ! Learn ನಲ್ಲಿ 'Force & Pressure' ಪಾಠದಲ್ಲಿ ಇದನ್ನು ಇನ್ನಷ್ಟು ಕಲಿಯೋಣ!",
            ],
        },
    ),
    (
        ("sky", "blue", "light", "sun", "rainbow", "color", "colour", "shadow", "mirror", "prism"),
        {
            "en": [
                "Sunlight looks white, but it contains all 7 rainbow colors! Blue light has shorter waves, so air molecules scatter it across the sky. What happens at sunset when sunlight travels through more air?",
                "Raindrops act like tiny glass prisms that bend and split white sunlight into 7 colors! Which two things must both be present to see a rainbow?",
                "Nice! Light travels in straight lines, which is also why shadows form. Want to try a Science Sprint?",
            ],
            "ta": [
                "சூரிய ஒளி 7 வண்ணங்களைக் கொண்டது; நீல நிறம் காற்றில் அதிகமாகச் சிதறுவதால் வானம் நீலமாகத் தெரிகிறது! மாலையில் சூரியன் மறையும்போது வானம் ஏன் சிவப்பாகத் தெரிகிறது?",
                "மழைத்துளிகள் கண்ணாடிப் பட்டகம் போல ஒளியை 7 நிறங்களாகப் பிரிக்கின்றன! வானவில் தெரிய எவை இரண்டும் தேவை?",
                "நல்ல சிந்தனை! ஒளி நேர்க்கோட்டில் செல்வதால்தான் நிழல்கள் உருவாகின்றன!",
            ],
            "hi": [
                "सूरज की रोशनी में 7 रंग होते हैं; नीला रंग हवा में सबसे ज़्यादा बिखरता है इसलिए आसमान नीला दिखता है! सूर्यास्त के समय आसमान लाल क्यों दिखता है?",
                "बारिश की बूँदें प्रिज्म की तरह धूप को 7 रंगों में बाँटती हैं! इंद्रधनुष देखने के लिए क्या दो चीज़ें चाहिए?",
                "बहुत बढ़िया! रोशनी सीधी रेखा में चलती है, इसलिए परछाई बनती है!",
            ],
            "kn": [
                "ಸೂರ್ಯನ ಬೆಳಕಿನಲ್ಲಿ 7 ಬಣ್ಣಗಳಿವೆ; ನೀಲಿ ಬಣ್ಣ ಗಾಳಿಯಲ್ಲಿ ಹೆಚ್ಚು ಚದುರುವುದರಿಂದ ಆಕಾಶ ನೀಲಿಯಾಗಿ ಕಾಣುತ್ತದೆ! ಸೂರ್ಯಾಸ್ತದ ಸಮಯದಲ್ಲಿ ಆಕಾಶ ಕೆಂಪಾಗಿ ಯಾಕೆ ಕಾಣುತ್ತದೆ?",
                "ಮಳೆಹನಿಗಳು ಪ್ರಿಸ್ಮ್‌ನಂತೆ ಬೆಳಕನ್ನು 7 ಬಣ್ಣಗಳಾಗಿ ಒಡೆಯುತ್ತವೆ! ಕಾಮನಬಿಲ್ಲು ಕಾಣಲು ಯಾವ ಎರಡು ಅಂಶಗಳು ಬೇಕು?",
                "ಚೆನ್ನಾಗಿದೆ! ಬೆಳಕು ನೇರ ರೇಖೆಯಲ್ಲಿ ಚಲಿಸುವುದರಿಂದಲೇ ನೆರಳು ಉಂಟಾಗುತ್ತದೆ!",
            ],
        },
    ),
    (
        ("rain", "water", "cloud", "evaporat", "ocean", "sea", "river", "ice", "boil", "steam"),
        {
            "en": [
                "Heat turns liquid water into invisible vapor (evaporation), which cools high in the sky to form clouds (condensation) and falls as rain! Why does wet clothes dry faster on a windy, sunny day?",
                "Water is one of the few things that expands when it freezes, making ice less dense than water. That's why ice floats! What would happen to fish in winter if ice sank?",
                "Awesome! You've got the water cycle down. Pick a Science Sprint in Learn to earn mastery!",
            ],
            "ta": [
                "வெப்பத்தால் நீர் ஆவியாகி மேலே குளிர்ந்து மேகமாகி மழையாகப் பொழிகிறது! காற்றுள்ள வெயில் நாளில் ஈரத் துணி ஏன் வேகமாகக் காய்கிறது?",
                "பனிக்கட்டி நீரை விட அடர்த்தி குறைவானது, அதனால் மிதக்கிறது! குளிர்காலத்தில் பனி மூழ்கினால் மீன்களுக்கு என்ன ஆகும்?",
                "சூப்பர்! நீர் சுழற்சியை நன்றாகப் புரிந்துகொண்டாய்!",
            ],
            "hi": [
                "गर्मी से पानी भाप बनकर ऊपर ठंडा होकर बादल बनता है और बारिश के रूप में गिरता है! धूप और हवा में गीले कपड़े जल्दी क्यों सूखते हैं?",
                "बर्फ पानी से हल्की होती है इसलिए तैरती है! सोचो, अगर सर्दियों में बर्फ डूब जाती तो मछलियों का क्या होता?",
                "शाबाश! आपने जल चक्र बहुत अच्छे से समझा!",
            ],
            "kn": [
                "ಬಿಸಿಯಿಂದ ನೀರು ಆವಿಯಾಗಿ ಮೇಲೆ ತಂಪಾಗಿ ಮೋಡವಾಗಿ ಮಳೆಯಾಗಿ ಬರುತ್ತದೆ! ಬಿಸಿಲು ಮತ್ತು ಗಾಳಿಯಲ್ಲಿ ಒದ್ದೆ ಬಟ್ಟೆ ಬೇಗ ಯಾಕೆ ಒಣಗುತ್ತದೆ?",
                "ಮಂಜುಗಡ್ಡೆ ನೀರಿಗಿಂತ ಕಡಿಮೆ ಸಾಂದ್ರತೆ ಹೊಂದಿರುವುದರಿಂದ ತೇಲುತ್ತದೆ! ಮಂಜು ಮುಳುಗಿದ್ದರೆ ಮೀನುಗಳಿಗೆ ಏನಾಗುತ್ತಿತ್ತು?",
                "ಅದ್ಭುತ! ನೀರಿನ ಚಕ್ರವನ್ನು ಚೆನ್ನಾಗಿ ಅರ್ಥಮಾಡಿಕೊಂಡಿದ್ದೀರಿ!",
            ],
        },
    ),
    (
        ("gravity", "fall", "moon", "planet", "space", "earth", "star", "orbit", "weight", "rocket", "newton"),
        {
            "en": [
                "Gravity is the invisible pull between masses — Earth pulls everything toward its center at 9.8 m/s²! If you went to the Moon (1/6th of Earth's gravity), what would change: your mass or your weight?",
                "Newton's 3rd Law says every action has an equal and opposite reaction! How does a rocket push itself upward in empty space?",
                "Great reasoning! You can practice Force & Motion in our Science Sprint anytime.",
            ],
            "ta": [
                "புவியீர்ப்பு விசை எல்லாப் பொருட்களையும் பூமியின் மையத்தை நோக்கி இழுக்கிறது! நிலவில் (பூமியை விட 1/6 ஈர்ப்பு) உன் எடை மாறுமா அல்லது நிறை மாறுமா?",
                "நியூட்டனின் 3-வது விதிப்படி ஒவ்வொரு வினைக்கும் சம எதிர்வினை உண்டு! விண்வெளியில் ராக்கெட் எப்படி மேலே பறக்கிறது?",
                "நல்ல சிந்தனை! Learn-இல் 'Force & Pressure' பாடத்தை முயற்சி செய்!",
            ],
            "hi": [
                "गुरुत्वाकर्षण पृथ्वी के केंद्र की ओर हर वस्तु को खींचता है! चाँद पर (जहाँ गुरुत्व 1/6 है) आपका भार बदलेगा या द्रव्यमान?",
                "न्यूटन के तीसरे नियम के अनुसार हर क्रिया की बराबर विपरीत प्रतिक्रिया होती है! अंतरिक्ष में रॉकेट ऊपर कैसे जाता है?",
                "बहुत बढ़िया! Learn में 'Force & Pressure' पाठ ज़रूर खेलें!",
            ],
            "kn": [
                "ಗುರುತ್ವಾಕರ್ಷಣೆಯು ಎಲ್ಲ ವಸ್ತುಗಳನ್ನು ಭೂಮಿಯ ಕೇಂದ್ರದ ಕಡೆಗೆ ಎಳೆಯುತ್ತದೆ! ಚಂದ್ರನ ಮೇಲೆ ನಿಮ್ಮ ತೂಕ ಬದಲಾಗುತ್ತದೆಯೇ ಅಥವಾ ದ್ರವ್ಯರಾಶಿಯೇ?",
                "ನ್ಯೂಟನ್‌ನ 3ನೇ ನಿಯಮದಂತೆ ಪ್ರತಿ ಕ್ರಿಯೆಗೂ ಸಮನಾದ ವಿರುದ್ಧ ಪ್ರತಿಕ್ರಿಯೆ ಇರುತ್ತದೆ! ಬಾಹ್ಯಾಕಾಶದಲ್ಲಿ ರಾಕೆಟ್ ಹೇಗೆ ಮೇಲಕ್ಕೆ ಹೋಗುತ್ತದೆ?",
                "ಚೆನ್ನಾಗಿದೆ! Learn ನಲ್ಲಿ 'Force & Pressure' ಪಾಠವನ್ನು ಪ್ರಯತ್ನಿಸಿ!",
            ],
        },
    ),
]


def _extract_topic_query(utterance: str) -> str:
    q = utterance.strip()
    patterns = [
        r"^(i want to learn about|tell me about|explain|what is|what are|who is|who was|how does|how do|why is|why are|why does|define|teach me)\s+",
        r"^(a|an|the)\s+",
    ]
    for pat in patterns:
        q = re.sub(pat, "", q, flags=re.IGNORECASE).strip()
    q = re.sub(r"[?!.]+$", "", q).strip()
    return q or utterance.strip()


def _fetch_wikipedia_fact(query: str) -> str | None:
    """Fetch a clean 1-2 sentence factual summary from Wikipedia REST API (no API key)."""
    clean_q = _extract_topic_query(query)
    if not clean_q or len(clean_q) < 2:
        return None
    headers = {"User-Agent": "VidhyaVaniAI/1.0 (Educational Socratic Tutor)"}
    try:
        with httpx.Client(timeout=3.5, headers=headers) as client:
            # 1. Search Wikipedia for the best matching page title
            search_resp = client.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": clean_q,
                    "srlimit": 1,
                    "format": "json",
                },
            )
            title = clean_q
            if search_resp.status_code == 200:
                hits = search_resp.json().get("query", {}).get("search", [])
                if hits:
                    title = hits[0]["title"]

            # 2. Fetch concise summary extract
            sum_resp = client.get(
                f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(title)}"
            )
            if sum_resp.status_code != 200:
                return None
            extract = (sum_resp.json().get("extract") or "").strip()
            if not extract:
                return None

            # Keep first 1-2 clean sentences (~40 words max)
            sentences = re.split(r"(?<=[.!?])\s+", extract)
            short = sentences[0]
            if len(short.split()) < 14 and len(sentences) > 1:
                short = f"{short} {sentences[1]}"
            words = short.split()
            if len(words) > 42:
                short = " ".join(words[:42]).rstrip(",;:") + "..."
            return short
    except Exception:
        return None


def explore_socratic_reply(utterance: str, lang: str, grade: str, step_idx: int, context: str = "") -> str:
    """Answer any student doubt accurately + handle multi-turn continuation."""
    q_lower = utterance.lower().strip()
    ctx_lower = context.lower().strip()
    q_words = re.findall(r"[a-zA-Z\u0B80-\u0BFF\u0900-\u097F\u0C80-\u0CFF]+", q_lower)
    use_lang = lang if lang in {"en", "ta", "hi", "kn"} else "en"

    # 0. Natural friendly greetings & small talk (never look up Wikipedia for "hello"!)
    greetings = {"hi", "hii", "hello", "helo", "hey", "vanakkam", "namaste", "namaskara", "hola"}
    if (q_words and all(w in greetings for w in q_words)) or any(
        p in q_lower for p in ("good morning", "good afternoon", "good evening", "hi vani", "hello vani", "hey vani")
    ):
        return {
            "en": "Hi there! I'm Vani, your study buddy. What topic or question is on your mind today?",
            "ta": "வணக்கம்! நான் வாணி, உன் படிப்புத் தோழி. இன்று நாம் எந்தப் பாடம் அல்லது கேள்வியைப் பற்றி பேசலாம்?",
            "hi": "नमस्ते! मैं वाणी हूँ, आपकी पढ़ाई की दोस्त। आज आप किस विषय या सवाल के बारे में जानना चाहते हैं?",
            "kn": "ನಮಸ್ಕಾರ! ನಾನು ವಾಣಿ, ನಿಮ್ಮ ಓದಿನ ಗೆಳತಿ. ಇಂದು ನಾವು ಯಾವ ವಿಷಯ ಅಥವಾ ಪ್ರಶ್ನೆಯ ಬಗ್ಗೆ ಮಾತನಾಡೋಣ?",
        }[use_lang]

    if any(p in q_lower for p in ("how are you", "how r u", "how do you do")):
        return {
            "en": "I'm doing great and excited to learn with you! How is your day going, and what would you like to explore?",
            "ta": "நான் நலமாக இருக்கிறேன்! உன் நாள் எப்படிப் போகிறது? இன்று எதைப் பற்றி தெரிந்துகொள்ள விரும்புகிறாய்?",
            "hi": "मैं बिल्कुल ठीक हूँ और आपके साथ सीखने के लिए तैयार हूँ! आज आप क्या जानना चाहेंगे?",
            "kn": "ನಾನು ಚೆನ್ನಾಗಿದ್ದೇನೆ! ಇಂದು ನೀವು ಯಾವ ವಿಷಯವನ್ನು ಕಲಿಯಲು ಇಷ್ಟಪಡುತ್ತೀರಿ?",
        }[use_lang]

    if any(p in q_lower for p in ("who are you", "what is your name", "whats your name", "your name")):
        return {
            "en": "I'm Vani! I help you understand Science, Math, and everyday wonders by thinking together. Want to ask me something?",
            "ta": "நான் வாணி! அறிவியல், கணிதம் மற்றும் அன்றாட சந்தேகங்களை உரையாடல் மூலம் எளிதாகப் புரிய வைப்பேன். ஒரு கேள்வி கேட்கலாமா?",
            "hi": "मैं वाणी हूँ! मैं बातचीत के ज़रिए विज्ञान, गणित और रोज़मर्रा के सवाल समझने में मदद करती हूँ। क्या पूछना चाहेंगे?",
            "kn": "ನಾನು ವಾಣಿ! ವಿಜ್ಞಾನ, ಗಣಿತ ಮತ್ತು ದೈನಂದಿನ ಪ್ರಶ್ನೆಗಳನ್ನು ಸರಳವಾಗಿ ಅರ್ಥಮಾಡಿಕೊಳ್ಳಲು ಸಹಾಯ ಮಾಡುತ್ತೇನೆ. ಏನಾದರೂ ಕೇಳುವಿರಾ?",
        }[use_lang]

    if q_lower in {"thanks", "thank you", "thx", "ok", "okay", "cool", "nice", "great", "bye", "good"}:
        return {
            "en": "Anytime! I'm right here whenever you have a doubt. Want to try a 5-minute sprint or ask another question?",
            "ta": "மகிழ்ச்சி! எப்போது சந்தேகம் வந்தாலும் கேட்கலாம். அடுத்து என்ன கற்றுக்கொள்ளலாம்?",
            "hi": "आपका स्वागत है! जब भी कोई सवाल हो, बेझिझक पूछें। अगला सवाल क्या है?",
            "kn": "ಧನ್ಯವಾದಗಳು! ಯಾವಾಗ ಬೇಕಾದರೂ ಕೇಳಬಹುದು. ಮುಂದೆ ಏನು ಕಲಿಯೋಣ?",
        }[use_lang]

    # 1. Optional LLM if configured
    if is_llm_configured():
        base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        api_key = os.getenv("LLM_API_KEY", "").strip()
        model = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()
        sys_prompt = (
            f"You are Vani, a warm, helpful Socratic tutor for a {grade} student in India. "
            f"Reply in language code '{use_lang}'. "
            "Give a clear 1-sentence answer or explanation to what the student asked, "
            "then ask 1 short guiding question ending with '?' (max 45 words total)."
        )
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model,
                        "temperature": 0.4,
                        "max_tokens": 100,
                        "messages": [
                            {"role": "system", "content": sys_prompt},
                            {"role": "user", "content": utterance},
                        ],
                    },
                )
                resp.raise_for_status()
                reply = resp.json()["choices"][0]["message"]["content"].strip()
                if reply:
                    return reply
        except Exception:
            pass

    # 2. Match curated Science/Math/Everyday packs (use context on follow-up turns!)
    match_target = ctx_lower if (step_idx >= 1 and ctx_lower) else q_lower
    for keywords, lang_map in _EXPLORE_PACKS:
        if any(kw in match_target for kw in keywords):
            prompts = lang_map.get(use_lang, lang_map["en"])
            next_prompt = prompts[min(step_idx, len(pack_prompts := prompts) - 1)]
            if step_idx >= 1:
                ack = {
                    "en": f"Nice thought on \"{utterance[:30]}\"! ",
                    "ta": f"\"{utterance[:25]}\" — நல்ல சிந்தனை! ",
                    "hi": f"\"{utterance[:25]}\" — बढ़िया सोच! ",
                    "kn": f"\"{utterance[:25]}\" — ಒಳ್ಳೆಯ ಯೋಚನೆ! ",
                }[use_lang]
                return ack + next_prompt
            return next_prompt

    # 3. Follow-up continuation when student answers Vani's question (step_idx >= 1)
    if step_idx >= 1:
        topic_name = _extract_topic_query(context) if context else "this topic"
        unsure_words = ("don't know", "dont know", "not sure", "no idea", "tell me", "explain", "idk")
        if any(u in q_lower for u in unsure_words):
            wiki = _fetch_wikipedia_fact(context or utterance)
            if wiki:
                return f"No worries! Looking closer at {topic_name}: {wiki} Does that clear it up, or want an everyday example?"
            return {
                "en": f"Here is a simple way to picture {topic_name}: energy or force always moves from where there is more to where there is less. Can you spot one everyday example?",
                "ta": f"{topic_name} பற்றி எளிதாகப் புரிந்துகொள்ளலாம்: ஆற்றல் எப்போதும் அதிக இடத்திலிருந்து குறைவான இடத்திற்குச் செல்லும். ஒரு உதாரணம் சொல்ல முடியுமா?",
                "hi": f"{topic_name} को ऐसे समझो: ऊर्जा हमेशा ज़्यादा से कम की ओर जाती है। क्या आप इसका कोई उदाहरण सोच सकते हैं?",
                "kn": f"{topic_name} ಬಗ್ಗೆ ಹೀಗೆ ಅರ್ಥಮಾಡಿಕೊಳ್ಳಿ: ಶಕ್ತಿ ಯಾವಾಗಲೂ ಹೆಚ್ಚಿನ ಕಡೆಯಿಂದ ಕಡಿಮೆ ಕಡೆಗೆ ಚಲಿಸುತ್ತದೆ. ಒಂದು ಉದಾಹರಣೆ ಹೇಳಬಲ್ಲಿರಾ?",
            }[use_lang]

        return {
            "en": f"Great follow-up on {topic_name}! Connecting \"{utterance[:30]}\" shows real thinking — in science, every cause links directly to what we observe. What else do you think happens next in {topic_name}?",
            "ta": f"{topic_name} பற்றிய நல்ல பதில்! \"{utterance[:25]}\" என்பது சரியான சிந்தனை. இதில் அடுத்து என்ன நடக்கும் என்று நினைக்கிறாய்?",
            "hi": f"{topic_name} पर बढ़िया जवाब! \"{utterance[:25]}\" बिल्कुल सही दिशा में है। आपको आगे क्या लगता है?",
            "kn": f"{topic_name} ಬಗ್ಗೆ ಒಳ್ಳೆಯ ಉತ್ತರ! \"{utterance[:25]}\" ಸರಿಯಾದ ಯೋಚನೆ. ಮುಂದೆ ಏನಾಗುತ್ತದೆ ಎಂದು ನಿಮಗೆ ಅನಿಸುತ್ತದೆ?",
        }[use_lang]

    # 4. First turn on any general topic -> Real Wikipedia fact + Socratic question!
    wiki_summary = _fetch_wikipedia_fact(utterance)
    if wiki_summary:
        socratic_tail = {
            "en": "What part of this do you find most interesting, or want to test?",
            "ta": "இதில் உனக்கு எது மிகவும் சுவாரசியமாக உள்ளது?",
            "hi": "इसमें आपको सबसे दिलचस्प बात क्या लगी?",
            "kn": "ಇದರಲ್ಲಿ ನಿಮಗೆ ಯಾವ ಅಂಶ ಹೆಚ್ಚು ಆಸಕ್ತಿದಾಯಕವಾಗಿದೆ?",
        }[use_lang]
        return f"{wiki_summary} {socratic_tail}"

    # 5. Clean fallback if offline
    return {
        "en": f"Great question about \"{utterance[:40]}\"! What do you already know or think happens here?",
        "ta": "நல்ல கேள்வி! இதில் என்ன நடக்கும் என்று நீ நினைக்கிறாய்?",
        "hi": "बढ़िया सवाल! तुम्हें क्या लगता है यहाँ क्या होता है?",
        "kn": "ಒಳ್ಳೆಯ ಪ್ರಶ್ನೆ! ಇಲ್ಲಿ ಏನಾಗುತ್ತದೆ ಎಂದು ನಿನಗೆ ಅನಿಸುತ್ತದೆ?",
    }[use_lang]
