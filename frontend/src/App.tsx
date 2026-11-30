import React, { useEffect, useMemo, useRef, useState } from "react";
import { exploreDoubt, fetchConfig, fetchSummary, routeUtterance, sendTurn, startSession } from "./api";
import { playClipOrSpeech, playPlaylist, stopAudio } from "./audio";
import { createRecorder } from "./recorder";
import { StudentAvatar } from "./components/StudentAvatar";
import { TutorBotAvatar } from "./components/TutorBotAvatar";

type Tab = "home" | "learn" | "progress" | "parents" | "settings";
type Lang = "en" | "ta" | "hi" | "kn";

const LANG_LABELS: Record<Lang, string> = {
  ta: "தமிழ்",
  en: "EN",
  hi: "हिंदी",
  kn: "ಕನ್ನಡ",
};

const GREETINGS: Record<Lang, string> = {
  ta: "வணக்கம்! 👋",
  en: "Hello! 👋",
  hi: "नमस्ते! 👋",
  kn: "ನಮಸ್ಕಾರ! 👋",
};

const BCP_LANG: Record<Lang, string> = {
  ta: "ta-IN",
  en: "en-IN",
  hi: "hi-IN",
  kn: "kn-IN",
};

const PHASES = ["ROUTE", "DIAGNOSE", "TEACH", "TRANSFER", "WRAP"];

const TOPIC_PRIMERS: Record<string, Record<Lang, string>> = {
  circuits_parallel: {
    en: "Let's understand circuits first: electricity needs a complete closed loop to flow. In series, bulbs share one path; in parallel, each bulb gets its own separate path. Now let's think together!",
    ta: "முதலில் மின்சுற்றைப் புரிந்துகொள்வோம்: மின்சாரம் பாய முழுமையான மூடிய சுற்று தேவை. தொடர் சுற்றில் ஒரே பாதை; இணை சுற்றில் ஒவ்வொரு பல்பிற்கும் தனித்தனி பாதை. இப்போது சிந்திப்போம்!",
    hi: "पहले परिपथ को समझते हैं: बिजली बहने के लिए पूरा बंद रास्ता चाहिए। श्रेणी में एक ही रास्ता होता है, जबकि समानांतर में हर बल्ब का अलग रास्ता होता है। अब सोचते हैं!",
    kn: "ಮೊದಲು ಸರ್ಕ್ಯೂಟ್ ಅರ್ಥಮಾಡಿಕೊಳ್ಳೋಣ: ವಿದ್ಯುತ್ ಹರಿಯಲು ಪೂರ್ಣ ಮುಚ್ಚಿದ ಮಾರ್ಗ ಬೇಕು. ಸರಣಿಯಲ್ಲಿ ಒಂದೇ ದಾರಿ; ಸಮಾನಾಂತರದಲ್ಲಿ ಪ್ರತಿ ಬಲ್ಬ್‌ಗೂ ಪ್ರತ್ಯೇಕ ದಾರಿ ಇರುತ್ತದೆ. ಈಗ ಯೋಚಿಸೋಣ!",
  },
  photosynthesis: {
    en: "Let's understand photosynthesis first: plants make their own food, called glucose, inside green leaves using sunlight, water, and carbon dioxide, while releasing fresh oxygen. Now let's think together!",
    ta: "முதலில் ஒளிச்சேர்க்கையைப் புரிந்துகொள்வோம்: தாவரங்கள் சூரிய ஒளி, நீர் மற்றும் கார்பன் டை ஆக்சைடு உதவியால் பச்சை இலைகளில் உணவு தயாரித்து ஆக்ஸிஜனை வெளியிடுகின்றன. இப்போது சிந்திப்போம்!",
    hi: "पहले प्रकाश संश्लेषण को समझते हैं: पौधे सूरज की रोशनी, पानी और कार्बन डाइऑक्साइड की मदद से हरी पत्तियों में अपना भोजन बनाते हैं और ऑक्सीजन छोड़ते हैं। अब सोचते हैं!",
    kn: "ಮೊದಲು ದ್ಯುತಿಸಂಶ್ಲೇಷಣೆಯನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳೋಣ: ಸಸ್ಯಗಳು ಸೂರ್ಯನ ಬೆಳಕು, ನೀರು ಮತ್ತು ಕಾರ್ಬನ್ ಡೈಆಕ್ಸೈಡ್ ಬಳಸಿ ಹಸಿರು ಎಲೆಗಳಲ್ಲಿ ಆಹಾರ ತಯಾರಿಸಿ ಆಮ್ಲಜನಕ ಬಿಡುಗಡೆ ಮಾಡುತ್ತವೆ. ಈಗ ಯೋಚಿಸೋಣ!",
  },
  force_pressure: {
    en: "Let's understand force and pressure first: a force is simply a push or a pull, and pressure is that force spread over an area — smaller area creates higher pressure. Now let's think together!",
    ta: "முதலில் விசை மற்றும் அழுத்தத்தைப் புரிந்துகொள்வோம்: விசை என்பது தள்ளுதல் அல்லது இழுத்தல். அழுத்தம் என்பது பரப்பளவில் செயல்படும் விசை; பரப்பளவு குறைந்தால் அழுத்தம் கூடும். இப்போது சிந்திப்போம்!",
    hi: "पहले बल और दाब को समझते हैं: बल एक धक्का या खिंचाव है, और दाब क्षेत्रफल पर लगने वाला बल है — क्षेत्रफल कम होने पर दाब बढ़ता है। अब सोचते हैं!",
    kn: "ಮೊದಲು ಬಲ ಮತ್ತು ಒತ್ತಡವನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳೋಣ: ಬಲ ಎಂದರೆ ತಳ್ಳುವುದು ಅಥವಾ ಎಳೆಯುವುದು; ವಿಸ್ತೀರ್ಣ ಕಡಿಮೆಯಾದರೆ ಒತ್ತಡ ಹೆಚ್ಚಾಗುತ್ತದೆ. ಈಗ ಯೋಚಿಸೋಣ!",
  },
  linear_equations: {
    en: "Let's understand linear equations first: an equation works just like a balanced scale — whatever operation you do on one side, you must do the exact same on the other. Now let's think together!",
    ta: "முதலில் சமன்பாடுகளைப் புரிந்துகொள்வோம்: ஒரு சமன்பாடு சமநிலையான தராசு போன்றது — ஒரு பக்கம் செய்வதை மற்ற பக்கமும் செய்ய வேண்டும். இப்போது சிந்திப்போம்!",
    hi: "पहले समीकरण को समझते हैं: एक समीकरण संतुलित तराजू की तरह होता है — जो काम आप एक तरफ करते हैं, वही दूसरी तरफ भी करना होता है। अब सोचते हैं!",
    kn: "ಮೊದಲು ರೇಖೀಯ ಸಮೀಕರಣವನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳೋಣ: ಸಮೀಕರಣವು ಸಮತೋಲಿತ ತಕ್ಕಡಿಯಂತಿದೆ — ಒಂದು ಬದಿ ಮಾಡಿದ ಕ್ರಿಯೆಯನ್ನೇ ಇನ್ನೊಂದು ಬದಿಯೂ ಮಾಡಬೇಕು. ಈಗ ಯೋಚಿಸೋಣ!",
  },
};

const DAILY_PUZZLE = {
  question: {
    en: "Two identical bulbs are connected in parallel to one battery. If one bulb breaks, what happens to the other bulb?",
    ta: "இரண்டு ஒரே மாதிரியான பல்புகள் ஒரு பேட்டரியுடன் இணையாக (parallel) இணைக்கப்பட்டுள்ளன. ஒரு பல்பு உடைந்தால், மற்ற பல்பிற்கு என்ன ஆகும்?",
    hi: "दो एक जैसे बल्ब एक बैटरी से समानांतर (parallel) जुड़े हैं। अगर एक बल्ब टूट जाए, तो दूसरे बल्ब का क्या होगा?",
    kn: "ಎರಡು ಒಂದೇ ರೀತಿಯ ಬಲ್ಬ್‌ಗಳನ್ನು ಒಂದು ಬ್ಯಾಟರಿಗೆ ಸಮಾನಾಂತರವಾಗಿ (parallel) ಜೋಡಿಸಲಾಗಿದೆ. ಒಂದು ಬಲ್ಬ್ ಒಡೆದರೆ, ಇನ್ನೊಂದು ಬಲ್ಬ್‌ಗೆ ಏನಾಗುತ್ತದೆ?",
  },
  hint: {
    en: "Think: in a parallel circuit, does each bulb have its own separate path to the battery?",
    ta: "சிந்தித்துப் பார்: இணைச் சுற்றில் ஒவ்வொரு பல்பிற்கும் தனித்தனி பாதை உள்ளதா?",
    hi: "सोचो: क्या समानांतर परिपथ में हर बल्ब का बैटरी तक अपना अलग रास्ता होता है?",
    kn: "ಯೋಚಿಸಿ: ಸಮಾನಾಂತರ ಸರ್ಕ್ಯೂಟ್‌ನಲ್ಲಿ ಪ್ರತಿ ಬಲ್ಬ್‌ಗೂ ಬ್ಯಾಟರಿಗೆ ತನ್ನದೇ ಆದ ಪ್ರತ್ಯೇಕ ದಾರಿ ಇದೆಯೇ?",
  },
  keywords: ["glow", "stays on", "lights", "lit", "bright", "on", "unchanged", "still", "எரியும்", "பிரகாச", "जलता", "रहेगा", "ಉರಿಯುತ್ತದೆ", "ಬೆಳಗುತ್ತದೆ"],
};

function getOrCreateDeviceId(): string {
  const key = "vv_device_id";
  let id = localStorage.getItem(key);
  if (!id) {
    id = "vv_" + crypto.randomUUID();
    localStorage.setItem(key, id);
  }
  return id;
}

export function App() {
  const deviceId = useMemo(() => getOrCreateDeviceId(), []);
  const [tab, setTab] = useState<Tab>("home");
  const [lang, setLang] = useState<Lang>("en");
  const [subjectFilter, setSubjectFilter] = useState<string>("All");
  const [grade, setGrade] = useState<string>("Class 8");
  const [search, setSearch] = useState("");
  const [config, setConfig] = useState<any>(null);

  // Optional non-blocking learner profile (client-side localStorage only, zero PII on server)
  const [showProfileModal, setShowProfileModal] = useState(false);
  const [learnerName, setLearnerName] = useState(() => localStorage.getItem("vv_nickname") || "");
  const [speechPref, setSpeechPref] = useState<"voice_both" | "wispr">("voice_both");
  const [notifEnabled, setNotifEnabled] = useState(true);

  // Sprint state
  const [activeTopic, setActiveTopic] = useState<any>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [phase, setPhase] = useState<string>("ROUTE");
  const [say, setSay] = useState<{ text: string; audio: string | null } | null>(null);
  const [feedback, setFeedback] = useState<{ kind: string; text: string } | null>(null);
  const [visual, setVisual] = useState<string | null>(null);
  const [levelMap, setLevelMap] = useState<Record<string, number>>({});
  const [thinkingPts, setThinkingPts] = useState<number>(0);
  const [completed, setCompleted] = useState<boolean>(false);
  const [dailyCapReached, setDailyCapReached] = useState<boolean>(false);
  const [levelUpAnim, setLevelUpAnim] = useState<boolean>(false);

  // Voice & Transcript state
  const [listening, setListening] = useState<boolean>(false);
  const [micLevel, setMicLevel] = useState<number>(0);
  const [speaking, setSpeaking] = useState<boolean>(false);
  const [interim, setInterim] = useState<string>("");
  const [lastHeard, setLastHeard] = useState<string>("");
  const [showTypeBox, setShowTypeBox] = useState<boolean>(false);
  const [typedText, setTypedText] = useState<string>("");
  const [replaceMode, setReplaceMode] = useState<boolean>(false);
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const [noSpeechCount, setNoSpeechCount] = useState<number>(0);
  const [audioBlocked, setAudioBlocked] = useState<boolean>(false);
  const [inputMode, setInputMode] = useState<"wispr" | "browser">("browser");
  const [exploreMode, setExploreMode] = useState<boolean>(false);
  const [exploreStep, setExploreStep] = useState<number>(0);
  const [exploreContext, setExploreContext] = useState<string>("");

  // Daily Puzzle state
  const [showPuzzleModal, setShowPuzzleModal] = useState<boolean>(false);
  const [puzzleAnswer, setPuzzleAnswer] = useState<string>("");
  const [puzzleStatus, setPuzzleStatus] = useState<"idle" | "correct" | "wrong">("idle");

  const typeInputRef = useRef<HTMLInputElement>(null);
  const homeInputRef = useRef<HTMLInputElement>(null);

  const recRef = useRef<ReturnType<typeof createRecorder> | null>(null);
  const holdTimerRef = useRef<number>(0);
  const isHoldRef = useRef<boolean>(false);

  // Summary / Progress state (100% from /api/summary)
  const [summaryData, setSummaryData] = useState<any>(null);
  const [isSamplePreview, setIsSamplePreview] = useState<boolean>(false);
  const [playingPartId, setPlayingPartId] = useState<string | null>(null);

  // Auto-focus home or sprint input so Wispr Flow can type directly into it
  useEffect(() => {
    if (tab === "home") {
      const t = setTimeout(() => homeInputRef.current?.focus(), 100);
      return () => clearTimeout(t);
    }
    if (tab === "learn" && sessionId && !completed) {
      const t = setTimeout(() => typeInputRef.current?.focus(), 100);
      return () => clearTimeout(t);
    }
  }, [tab, sessionId, completed]);

  useEffect(() => {
    fetchConfig().then((c) => {
      setConfig(c);
      if (c.languages?.length && !c.languages.includes(lang)) {
        setLang(c.languages[0]);
      }
    });
    fetchSummary(lang, deviceId, 0).then(setSummaryData).catch(() => {});
  }, [deviceId]);

  useEffect(() => {
    fetchSummary(lang, deviceId, isSamplePreview ? 1 : 0).then(setSummaryData).catch(() => {});
  }, [tab, lang, isSamplePreview, deviceId]);

  const speakTurn = (s: { text: string; audio: string | null } | null) => {
    if (!s) return;
    setSpeaking(true);
    setAudioBlocked(false);
    playClipOrSpeech(
      s.audio,
      s.text,
      lang,
      () => setSpeaking(false),
      () => {
        setSpeaking(false);
        setAudioBlocked(true);
      }
    );
  };

  const beginTopic = async (topic: any) => {
    stopAudio();
    setExploreMode(false);
    setExploreStep(0);
    const res = await startSession(deviceId, topic.id, lang);
    setActiveTopic(topic);
    setSessionId(res.session_id);
    setPhase(res.phase);
    setSay(res.say);
    setVisual(res.visual);
    setLevelMap(res.map);
    setFeedback(null);
    setCompleted(false);
    setLastHeard("");
    setInterim("");
    setDailyCapReached(Boolean(res.daily_cap_reached));
    setTab("learn");
    const primer = TOPIC_PRIMERS[topic.id]?.[lang] || TOPIC_PRIMERS[topic.id]?.en;
    if (primer && res.say) {
      setSpeaking(true);
      setAudioBlocked(false);
      playPlaylist(
        [
          { id: "primer", text: primer, audio: `/api/tts?lang=${lang}&text=${encodeURIComponent(primer)}` },
          { id: "q1", text: res.say.text, audio: res.say.audio || `/api/tts?lang=${lang}&text=${encodeURIComponent(res.say.text)}` },
        ],
        lang,
        () => {},
        () => setSpeaking(false)
      );
    } else {
      speakTurn(res.say);
    }
  };

  const routeAnyDoubt = async (q: string) => {
    if (!q.trim() || !config?.topics?.length) return;
    const res = await routeUtterance(q, lang);
    if (res.topic_id) {
      const matched = config.topics.find((t: any) => t.id === res.topic_id);
      if (matched) {
        beginTopic(matched);
        return;
      }
    }
    stopAudio();
    const exp = await exploreDoubt(q, lang, grade, 0, q);
    setExploreMode(true);
    setExploreStep(1);
    setExploreContext(q);
    setActiveTopic({ id: "explore", title: { en: `General Learning (${grade})` }, subskills: [] });
    setSessionId("explore");
    setPhase("ROUTE");
    setSay(exp.say);
    setFeedback({ kind: "think", text: "Vani Socratic Guide" });
    setVisual(null);
    setLastHeard(q);
    setCompleted(false);
    setTab("learn");
    speakTurn(exp.say);
  };

  const handleExploreTurn = async (txt: string) => {
    if (!txt.trim()) return;
    setLastHeard(txt);
    setTypedText("");
    const exp = await exploreDoubt(txt, lang, grade, exploreStep, exploreContext);
    setExploreStep((s) => s + 1);
    setThinkingPts((p) => p + 5);
    setSay(exp.say);
    speakTurn(exp.say);
  };

  const handleTurn = async (
    text: string,
    confidence: number | null,
    source: "voice" | "typed" | "chip" | "not_sure" | "reveal_now",
    replaceLast = false
  ) => {
    if (!sessionId) return;
    if (exploreMode) {
      await handleExploreTurn(text);
      return;
    }
    if (text) setLastHeard(text);
    setReplaceMode(false);
    const res = await sendTurn({
      session_id: sessionId,
      transcript: text,
      confidence,
      source,
      replace_last: replaceLast,
    });
    setPhase(res.phase);
    setSay(res.say);
    setFeedback(res.feedback);
    setVisual(res.visual);
    setLevelMap(res.map);
    setThinkingPts(res.thinking_points);
    setCompleted(Boolean(res.completed));
    if (res.level_up || res.completed) {
      setLevelUpAnim(true);
      window.setTimeout(() => setLevelUpAnim(false), 1800);
      fetchSummary(lang, deviceId, 0).then(setSummaryData).catch(() => {});
    }
    if (res.say) speakTurn(res.say);
  };

  const startListening = (onHome = false) => {
    if (speaking || listening) return;
    stopAudio();
    setVoiceError(null);
    const rec = createRecorder({
      lang: BCP_LANG[lang],
      onAudioStart: () => setListening(true),
      onVolume: (lvl) => setMicLevel(lvl),
      onInterim: (t) => {
        setInterim(t);
        setTypedText(t);
      },
      onDone: (r) => {
        setListening(false);
        setMicLevel(0);
        setInterim("");
        setTypedText(r.text);
        setNoSpeechCount(0);
        // Keep focus so Wispr Flow can still type
        const targetRef = onHome ? homeInputRef.current : typeInputRef.current;
        setTimeout(() => targetRef?.focus(), 50);
        if (onHome) {
          routeAnyDoubt(r.text);
        } else {
          handleTurn(r.text, r.confidence, "voice", replaceMode);
        }
      },
      onError: (code) => {
        setListening(false);
        setMicLevel(0);
        setInterim("");
        // Re-focus input so Wispr Flow typing still works
        const targetRef = onHome ? homeInputRef.current : typeInputRef.current;
        setTimeout(() => targetRef?.focus(), 50);
        if (code === "no-speech") {
          setNoSpeechCount((n) => {
            const next = n + 1;
            if (next >= 2) setShowTypeBox(true);
            return next;
          });
          setVoiceError("No speech detected. Check your Windows/Chrome microphone or speak closer.");
        } else if (code === "audio-capture") {
          setShowTypeBox(true);
          setVoiceError("No microphone input detected. Check Windows Sound settings or plug in a mic.");
        } else if (code === "not-allowed") {
          setShowTypeBox(true);
          setVoiceError("Microphone blocked. Allow mic permission in Chrome/Edge or type below.");
        } else if (code === "network") {
          setShowTypeBox(true);
          setVoiceError(
            "This embedded browser blocks Web Speech (network). Open http://localhost:3000 in Chrome/Edge for live mic — or use Wispr Flow directly in the box below ↓"
          );
        } else {
          setShowTypeBox(true);
          setVoiceError(`Voice input unavailable (${code}). Open in Chrome/Edge or type below.`);
        }
      },
    });
    if (!rec) {
      setShowTypeBox(true);
      setVoiceError("Browser speech recognition not supported here. Use Chrome/Edge or type below.");
      return;
    }
    recRef.current = rec;
    setListening(true);
    rec.start();
  };

  const onMicPointerDown = (onHome = false) => {
    if (listening) {
      recRef.current?.done();
      return;
    }
    isHoldRef.current = false;
    holdTimerRef.current = window.setTimeout(() => {
      isHoldRef.current = true;
    }, 350);
    startListening(onHome);
  };

  const onMicPointerUp = () => {
    clearTimeout(holdTimerRef.current);
    if (isHoldRef.current && listening) {
      recRef.current?.done();
    }
  };

  const handleSearchSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const q = search.trim();
    if (!q) return;
    setSearch("");
    await routeAnyDoubt(q);
  };

  const currentMaxLevel = Object.values(levelMap).length ? Math.max(...Object.values(levelMap)) : 0;
  const avatarMood = levelUpAnim || completed ? "celebrating" : listening ? "listening" : speaking ? "speaking" : "idle";
  const supportedLangs: Lang[] = config?.languages?.length ? config.languages : ["en", "ta", "hi", "kn"];
  const topicsList = (config?.topics || []).filter(
    (t: any) => subjectFilter === "All" || t.subject === subjectFilter
  );

  // Real computed metrics from summaryData (zero hardcoded values)
  const topicLevelEntries = Object.values(summaryData?.topic_levels || {}) as number[];
  const overallAvgLevel = topicLevelEntries.length
    ? Math.round((topicLevelEntries.reduce((a, b) => a + b, 0) / topicLevelEntries.length) * 10) / 10
    : 0;
  const masteredCount = topicLevelEntries.filter((l) => l >= 3).length;
  const completionPct = topicLevelEntries.length
    ? Math.round((masteredCount / topicLevelEntries.length) * 100)
    : 0;

  const copyWhatsAppSummary = () => {
    if (!summaryData?.parts) return;
    const text = summaryData.parts.map((p: any) => p.text).join(" ");
    navigator.clipboard?.writeText(text);
    window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, "_blank");
  };

  return (
    <div className="app-shell">
      {/* Emerald Forest Sidebar */}
      <aside className="sidebar">
        <div>
          <div className="brand">
            <img className="brand-logo" src="/logo.jpg" alt="VidhyaVani AI logo" />
            <div>
              <div>VidhyaVani AI</div>
              <div style={{ fontSize: "0.68rem", opacity: 0.85, fontWeight: 500 }}>Learn · Ask · Grow</div>
            </div>
          </div>
          <nav className="nav-list">
            <button className={`nav-btn ${tab === "home" ? "active" : ""}`} onClick={() => { setSessionId(null); setTab("home"); }}>
              <span>🏠</span><span>Home</span>
            </button>
            <button className={`nav-btn ${tab === "learn" ? "active" : ""}`} onClick={() => setTab("learn")}>
              <span>📖</span><span>Learn</span>
            </button>
            <button className={`nav-btn ${tab === "progress" ? "active" : ""}`} onClick={() => setTab("progress")}>
              <span>📊</span><span>My Progress</span>
            </button>
            <button className={`nav-btn ${tab === "parents" ? "active" : ""}`} onClick={() => setTab("parents")}>
              <span>👨‍👩‍👧</span><span>For Parents</span>
            </button>
            <button className={`nav-btn ${tab === "settings" ? "active" : ""}`} onClick={() => setTab("settings")}>
              <span>⚙️</span><span>Settings</span>
            </button>
          </nav>
        </div>

        <div className="sidebar-art" aria-hidden="true">
          <svg viewBox="0 0 180 110" width="160" height="96">
            <path d="M20 96 Q40 50 70 86 Q45 96 20 96 Z" fill="#10B981" opacity="0.35" />
            <rect x="46" y="72" width="88" height="16" rx="4" fill="#F59E0B" />
            <rect x="52" y="54" width="76" height="16" rx="4" fill="#34D399" />
            <rect x="58" y="38" width="64" height="14" rx="4" fill="#FFFFFF" opacity="0.9" />
          </svg>
        </div>
      </aside>

      {/* Main Content */}
      <div className="main-wrap">
        <header className="topbar">
          <form className="search-box" onSubmit={handleSearchSubmit}>
            <span>🔍</span>
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search topics, ask anything..."
              aria-label="Search topics or ask any doubt"
            />
          </form>

          <div className="topbar-right">
            <div className="lang-pills" role="group" aria-label="Language switcher">
              {supportedLangs.map((l) => (
                <button
                  key={l}
                  className={`lang-pill ${lang === l ? "active" : ""}`}
                  onClick={() => setLang(l)}
                >
                  {LANG_LABELS[l]}
                </button>
              ))}
            </div>
            <select className="class-select" value={grade} onChange={(e) => setGrade(e.target.value)} aria-label="Class">
              <option>Class 6</option>
              <option>Class 7</option>
              <option>Class 8</option>
              <option>Class 9</option>
              <option>Class 10</option>
            </select>
            <button
              className="btn-ghost"
              style={{ borderRadius: "50%", width: 36, height: 36, padding: 0, fontWeight: 800, background: "#0D5C46", color: "#fff" }}
              onClick={() => setShowProfileModal(true)}
              title="Learner Profile (Optional)"
            >
              {(learnerName?.[0] || "S").toUpperCase()}
            </button>
          </div>
        </header>

        <main className="content">
          {/* SCREEN 1: HOME (VOICE-FIRST GENERAL LEARNING HUB) */}
          {tab === "home" && (
            <div>
              <div className="home-hero">
                <div className="home-left">
                  <div style={{ fontSize: "1.1rem", fontWeight: 700, color: "#0D5C46", marginBottom: 6 }}>
                    {GREETINGS[lang]}
                  </div>
                  <h1 className="page-title" style={{ fontSize: "2.1rem", lineHeight: 1.15 }}>
                    What do you want to <span style={{ color: "#0D5C46" }}>learn</span> today?
                  </h1>
                  <p className="page-sub" style={{ marginTop: 8 }}>
                    Speak any Science, Math, or daily study doubt in Tamil, Hindi, Kannada, or English.
                  </p>
                  <div style={{ marginTop: 18, display: "flex", alignItems: "center", gap: 16 }}>
                    <StudentAvatar mood={avatarMood} />
                    <div>
                      <div className="mic-zone">
                        <div className={`pulse-bars ${listening ? "active" : ""}`}>
                          <div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" />
                        </div>
                        <button
                          className={`mic-btn ${listening ? "listening" : ""}`}
                          onMouseDown={(e) => e.preventDefault()}
                          onPointerDown={() => onMicPointerDown(true)}
                          onPointerUp={onMicPointerUp}
                          aria-label="Tap and tell Vani"
                        >
                          {listening ? "✓" : "🎙️"}
                        </button>
                        <div className={`pulse-bars ${listening ? "active" : ""}`}>
                          <div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" />
                        </div>
                      </div>
                      <div style={{ fontWeight: 700, color: "#0D5C46", fontSize: "0.9rem", textAlign: "center" }}>
                        {listening ? "Listening... release or pause to send" : "Hold or tap to tell Vani"}
                      </div>
                    </div>
                  </div>
                  {(listening || interim) && (
                    <div className="live-transcript-pill" style={{ justifyContent: "space-between" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <span>🎙️</span>
                        <span>{interim || "Speak now — words appear here live..."}</span>
                      </div>
                      {listening && (
                        <span
                          style={{
                            width: 48,
                            height: 6,
                            borderRadius: 99,
                            background: "#d1fae5",
                            overflow: "hidden",
                            display: "inline-block",
                          }}
                          title="Live microphone volume"
                        >
                          <span
                            style={{
                              display: "block",
                              height: "100%",
                              width: `${Math.round(micLevel * 100)}%`,
                              background: "#0D5C46",
                              transition: "width 60ms linear",
                            }}
                          />
                        </span>
                      )}
                    </div>
                  )}
                  <form
                    className="type-row"
                    style={{ marginTop: 12 }}
                    onSubmit={(e) => {
                      e.preventDefault();
                      if (!typedText.trim()) return;
                      const txt = typedText.trim();
                      setTypedText("");
                      routeAnyDoubt(txt);
                    }}
                  >
                    <input
                      ref={homeInputRef}
                      autoFocus
                      value={typedText}
                      onChange={(e) => setTypedText(e.target.value)}
                      placeholder="Speak or type here — Wispr Flow types directly into this box..."
                      aria-label="Voice or text input"
                      style={{ flex: 1 }}
                    />
                    <button className="btn-primary" type="submit">Send</button>
                  </form>
                  <div className="sample-chips" style={{ marginTop: 10 }}>
                    {[
                      "Why is the sky blue?",
                      "What is a black hole?",
                      "How does cricket work?",
                      "How do plants make food?",
                    ].map((q) => (
                      <button
                        key={q}
                        type="button"
                        className="chip-btn"
                        onClick={() => routeAnyDoubt(q)}
                      >
                        💬 {q}
                      </button>
                    ))}
                  </div>
                  {voiceError && (
                    <div style={{ fontSize: "0.8rem", color: "#b91c1c", marginTop: 8, lineHeight: 1.5 }}>
                      {voiceError}
                      {window.location.hostname === "127.0.0.1" && (
                        <span> → <a href="http://localhost:3000" target="_blank" rel="noreferrer" style={{ color: "#0D5C46", fontWeight: 700 }}>Open localhost:3000</a> for voice</span>
                      )}
                    </div>
                  )}
                </div>

                {/* Right Quick Topic Cards */}
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  {(config?.topics || []).slice(0, 3).map((t: any) => (
                    <button key={t.id} className="topic-card" onClick={() => beginTopic(t)}>
                      <div className="topic-thumb">
                        <img src={`/diagrams/${t.subskills?.[0]?.visual || "series_loop.svg"}`} alt={t.title[lang] || t.title.en} />
                      </div>
                      <div className="topic-info">
                        <div className="topic-title">{t.title[lang] || t.title.en}</div>
                        <div className="topic-meta">⏱️ 5 minutes · {t.subject}</div>
                      </div>
                      <span>›</span>
                    </button>
                  ))}
                  <button className="topic-card" onClick={() => setTab("parents")}>
                    <div className="topic-thumb" style={{ fontSize: "1.6rem" }}>👨‍👩‍👧</div>
                    <div className="topic-info">
                      <div className="topic-title">For Parents</div>
                      <div className="topic-meta">Listen to weekly summary</div>
                    </div>
                    <span>›</span>
                  </button>
                </div>
              </div>

              <div style={{ marginTop: 16, display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
                <span style={{ fontSize: "0.84rem", color: "#475569" }}>
                  ✨ Voice-first Socratic Tutor · Tamil, Hindi, Kannada &amp; English
                </span>
                <button className="btn-ghost" onClick={() => config?.topics?.[0] && beginTopic(config.topics[0])}>
                  No microphone? Try sample answers →
                </button>
              </div>
            </div>
          )}

          {/* SCREEN 2: LEARN TOPIC HUB */}
          {tab === "learn" && !sessionId && (
            <div className="learn-grid">
              <div>
                <h1 className="page-title">Learn</h1>
                <p className="page-sub">Explore topics for {grade} (English, Tamil, Hindi & Kannada)</p>

                <div className="subject-tabs">
                  {["All", "Science", "Mathematics"].map((sub) => (
                    <button
                      key={sub}
                      className={`subject-tab ${subjectFilter === sub ? "active" : ""}`}
                      onClick={() => setSubjectFilter(sub)}
                    >
                      {sub === "Science" ? "🧪 Science" : sub === "Mathematics" ? "🧮 Mathematics" : "✨ All Subjects"}
                    </button>
                  ))}
                </div>

                <div className="section-label">⭐ Flagship & Beta Topics</div>
                <div className="topic-cards">
                  {topicsList.map((t: any) => {
                    const realPct = ((summaryData?.topic_levels?.[t.id] ?? 0) / 5) * 100;
                    return (
                      <button key={t.id} className="topic-card" onClick={() => beginTopic(t)}>
                        <div className="topic-thumb">
                          <img
                            src={`/diagrams/${t.subskills?.[0]?.visual || "series_loop.svg"}`}
                            alt={t.title[lang] || t.title.en}
                          />
                        </div>
                        <div className="topic-info">
                          <div className="topic-title">{t.title[lang] || t.title.en}</div>
                          <div className="topic-meta">
                            <span>⏱️ 5 min</span>
                            <span>• {t.subject}</span>
                            {t.tier === "beta" && <span className="beta-tag">Beta</span>}
                          </div>
                          <div className="progress-mini">
                            <div className="progress-mini-fill" style={{ width: `${realPct}%` }} />
                          </div>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="puzzle-card">
                <div style={{ fontSize: "2.4rem", marginBottom: 6 }}>🏆</div>
                <h3>Daily Puzzle</h3>
                <p>Solve today&apos;s quick voice puzzle and keep your streak alive!</p>
                <button
                  className="btn-primary"
                  style={{ width: "100%" }}
                  onClick={() => {
                    setPuzzleAnswer("");
                    setPuzzleStatus("idle");
                    setShowPuzzleModal(true);
                    speakTurn({ text: DAILY_PUZZLE.question[lang] || DAILY_PUZZLE.question.en, audio: null });
                  }}
                >
                  Play Now →
                </button>
              </div>
            </div>
          )}

          {/* SCREEN 3: 5-MINUTE SPRINT */}
          {tab === "learn" && sessionId && activeTopic && (
            <div>
              <div className="sprint-header">
                <div>
                  <button className="btn-ghost" onClick={() => { stopAudio(); setSessionId(null); }}>
                    ← Back to Learn
                  </button>
                  <h2 style={{ marginTop: 8 }}>{activeTopic.title[lang] || activeTopic.title.en}</h2>
                </div>
                <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                  <span className="mode-badge">💡 Thinking pts: {thinkingPts}</span>
                  {!exploreMode && <span className="level-pill">⭐ Level {currentMaxLevel} of 5</span>}
                </div>
              </div>

              {dailyCapReached && (
                <div className="sample-banner">
                  Phone break — you already completed 2 sprints today! See you tomorrow.
                </div>
              )}

              <div className="sprint-stage">
                <div className="avatar-panel">
                  <StudentAvatar mood={avatarMood} />
                  <span className="avatar-state-tag">
                    {avatarMood === "celebrating"
                      ? "Level Up! 🎉"
                      : listening
                      ? "Listening..."
                      : speaking
                      ? "Vani is speaking..."
                      : "Ready to think"}
                  </span>
                  <div style={{ width: "100%", fontSize: "0.78rem", color: "#475569" }}>
                    {activeTopic.subskills?.map((s: any) => (
                      <div key={s.id} style={{ marginTop: 6 }}>
                        <div style={{ display: "flex", justifyContent: "space-between" }}>
                          <span>{s.label[lang] || s.label.en}</span>
                          <strong>{levelMap[s.id] ?? 0}/5</strong>
                        </div>
                        <div className="progress-mini">
                          <div className="progress-mini-fill" style={{ width: `${((levelMap[s.id] ?? 0) / 5) * 100}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="center-stage">
                  {!exploreMode && !completed && TOPIC_PRIMERS[activeTopic.id] && (
                    <div
                      style={{
                        background: "#ECFDF5",
                        border: "1px solid #A7F3D0",
                        borderRadius: 12,
                        padding: "10px 14px",
                        fontSize: "0.88rem",
                        color: "#065F46",
                        fontWeight: 600,
                        lineHeight: 1.45,
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: 10,
                      }}
                    >
                      <span>📘 {TOPIC_PRIMERS[activeTopic.id][lang] || TOPIC_PRIMERS[activeTopic.id].en}</span>
                      <button
                        type="button"
                        className="btn-ghost"
                        style={{ padding: "4px 8px", flexShrink: 0 }}
                        aria-label="Replay concept explanation"
                        onClick={() => {
                          const p = TOPIC_PRIMERS[activeTopic.id][lang] || TOPIC_PRIMERS[activeTopic.id].en;
                          speakTurn({ text: p, audio: `/api/tts?lang=${lang}&text=${encodeURIComponent(p)}` });
                        }}
                      >
                        🔊
                      </button>
                    </div>
                  )}
                  {say && (
                    <div className="question-bubble" onClick={() => stopAudio()}>
                      {feedback && <span className={`feedback-chip ${feedback.kind}`}>{feedback.text}</span>}
                      <div className="question-top">
                        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                          <TutorBotAvatar speaking={speaking} />
                          <div className="question-text">{say.text}</div>
                        </div>
                        <button
                          className="btn-ghost"
                          onClick={(e) => {
                            e.stopPropagation();
                            speakTurn(say);
                          }}
                          aria-label="Replay question audio"
                        >
                          🔊
                        </button>
                      </div>
                      {audioBlocked && (
                        <div style={{ fontSize: "0.78rem", color: "#b45309", marginTop: 6 }}>
                          Tap 🔊 to hear the question audio.
                        </div>
                      )}
                    </div>
                  )}

                  {!completed && (
                    <>
                      <div className="input-mode-tabs" role="group" aria-label="Voice input mode">
                        <button
                          className={`input-mode-btn ${inputMode === "browser" ? "active" : ""}`}
                          onClick={() => setInputMode("browser")}
                        >
                          🎙️ Browser Mic
                        </button>
                        <button
                          className={`input-mode-btn ${inputMode === "wispr" ? "active" : ""}`}
                          onClick={() => {
                            setInputMode("wispr");
                            setShowTypeBox(true);
                            setTimeout(() => typeInputRef.current?.focus(), 50);
                          }}
                        >
                          ✨ Wispr Flow Dictation
                        </button>
                      </div>

                      {inputMode === "browser" && (
                        <div className="mic-zone">
                          <div className={`pulse-bars ${listening || speaking ? "active" : ""}`}>
                            <div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" />
                          </div>
                          <button
                            className={`mic-btn ${listening ? "listening" : ""}`}
                            disabled={speaking}
                            onMouseDown={(e) => e.preventDefault()}
                            onPointerDown={() => onMicPointerDown(false)}
                            onPointerUp={onMicPointerUp}
                            aria-pressed={listening}
                            aria-label={listening ? "Done speaking" : "Tap or hold to speak"}
                          >
                            {listening ? "✓" : "🎙️"}
                          </button>
                          <div className={`pulse-bars ${listening || speaking ? "active" : ""}`}>
                            <div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" />
                          </div>
                        </div>
                      )}

                      <div style={{ fontSize: "0.82rem", color: "#475569", textAlign: "center" }}>
                        {inputMode === "wispr"
                          ? "Hold your Wispr Flow hotkey & speak — press Enter to send"
                          : listening
                          ? "Tap ✓ when done (or release hold)"
                          : "Tap mic to speak (or hold)"}
                      </div>

                      {voiceError && <div style={{ fontSize: "0.8rem", color: "#b91c1c" }}>{voiceError}</div>}

                      {!exploreMode && (
                        <div className="action-row">
                          <button className="btn-ghost" onClick={() => handleTurn("", null, "not_sure")}>
                            🤔 Not sure
                          </button>
                          <button className="btn-ghost" onClick={() => handleTurn("", null, "reveal_now")}>
                            ⚡ Show Answer
                          </button>
                        </div>
                      )}

                      <form
                        className="type-row"
                        onSubmit={async (e) => {
                          e.preventDefault();
                          if (!typedText.trim()) return;
                          const txt = typedText;
                          setTypedText("");
                          if (exploreMode) {
                            await handleExploreTurn(txt);
                            return;
                          }
                          handleTurn(txt, null, "typed", replaceMode);
                        }}
                      >
                        <input
                          ref={typeInputRef}
                          autoFocus
                          value={typedText}
                          onChange={(e) => setTypedText(e.target.value)}
                          placeholder={
                            inputMode === "wispr"
                              ? "Dictate here with Wispr Flow and press Send..."
                              : "Spoken text appears here live — or type & press Send..."
                          }
                        />
                        <button className="btn-primary" type="submit">Send</button>
                      </form>

                      {activeTopic.samples?.length > 0 && (
                        <div className="sample-chips">
                          {activeTopic.samples.map((s: any, idx: number) => (
                            <button
                              key={idx}
                              className="chip-btn"
                              onClick={() => handleTurn(s.text[lang] || s.text.en, 0.95, "chip")}
                            >
                              {s.label[lang] || s.label.en}
                            </button>
                          ))}
                        </div>
                      )}
                    </>
                  )}

                  {completed && (
                    <button className="btn-primary" onClick={() => setTab("progress")}>
                      View Progress & Parent Summary →
                    </button>
                  )}
                </div>

                <div className="transcript-panel">
                  {visual && (
                    <div className="diagram-box">
                      <img src={`/diagrams/${visual}`} alt="Concept setup diagram" />
                    </div>
                  )}
                  <div style={{ fontSize: "0.82rem", fontWeight: 700, color: "#0D5C46" }}>
                    💬 Transcript
                  </div>
                  <div style={{ fontSize: "0.88rem", color: "#334155", minHeight: 54 }}>
                    {interim ? (
                      <em>{interim}</em>
                    ) : lastHeard ? (
                      <>
                        <span>You said: &ldquo;{lastHeard}&rdquo;</span>
                        {!exploreMode && (
                          <button
                            className="btn-ghost"
                            style={{ marginLeft: 8, padding: "2px 8px", fontSize: "0.75rem" }}
                            onClick={() => {
                              setTypedText(lastHeard);
                              setReplaceMode(true);
                              setShowTypeBox(true);
                            }}
                          >
                            ✎ Fix
                          </button>
                        )}
                      </>
                    ) : (
                      <span style={{ color: "#64748b" }}>Your spoken answer will appear here...</span>
                    )}
                  </div>
                </div>
              </div>

              {!exploreMode && (
                <div className="stepper">
                  {PHASES.map((p, idx) => {
                    const curIdx = phase === "DONE" ? 5 : PHASES.indexOf(phase);
                    const cls = idx < curIdx ? "done" : idx === curIdx ? "active" : "";
                    return (
                      <div key={p} className={`step-item ${cls}`}>
                        <div className="step-dot">{idx < curIdx ? "✓" : idx + 1}</div>
                        <span>{p}</span>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {/* SCREEN 4: MY PROGRESS */}
          {tab === "progress" && (
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
                <div>
                  <h1 className="page-title">My Progress</h1>
                  <p className="page-sub">Track your real learning journey across every topic.</p>
                </div>
                <button className="btn-ghost" onClick={() => setIsSamplePreview((v) => !v)}>
                  {isSamplePreview ? "Show My Real Data" : "Preview: sample week"}
                </button>
              </div>

              {isSamplePreview && (
                <div className="sample-banner">⚠️ SAMPLE DATA — not a real student</div>
              )}

              <div className="stats-grid">
                <div className="stat-card">
                  <div>🔥 Current Streak</div>
                  <div className="stat-big">{summaryData?.streak ?? 0} days</div>
                  <div style={{ fontSize: "0.84rem", color: "#64748b" }}>
                    Practised {summaryData?.days_practised ?? 0} of last 7 days
                  </div>
                </div>

                <div className="stat-card">
                  <div>📈 Weekly Activity</div>
                  <div className="week-bars">
                    {["M", "T", "W", "T", "F", "S", "S"].map((d, i) => {
                      const val = summaryData?.weekly_bars?.[i] ?? 0;
                      return (
                        <div key={i} className="week-col">
                          <div className="week-bar" style={{ height: `${Math.max(6, Math.min(60, val * 18))}px` }} />
                          <span>{d}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>

                <div className="stat-card">
                  <div>✅ Topic Completion</div>
                  <div className="stat-big">{completionPct}%</div>
                  <div style={{ fontSize: "0.84rem", color: "#64748b" }}>
                    {masteredCount} of {topicLevelEntries.length} topics at Level 3+
                  </div>
                </div>

                <div className="stat-card">
                  <div>⭐ Average Mastery</div>
                  <div className="stat-big">Level {overallAvgLevel} / 5</div>
                  <div className="progress-mini">
                    <div className="progress-mini-fill" style={{ width: `${(overallAvgLevel / 5) * 100}%` }} />
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* SCREEN 5: FOR PARENTS */}
          {tab === "parents" && (
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
                <div>
                  <h1 className="page-title">For Parents</h1>
                  <p className="page-sub">Summary So Far — tap Play to listen in {LANG_LABELS[lang]}</p>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <button className="btn-ghost" onClick={() => setIsSamplePreview(true)}>Preview: sample week</button>
                  <button className="btn-ghost" onClick={() => setIsSamplePreview(false)}>My Real Summary</button>
                </div>
              </div>

              {summaryData?.sample && (
                <div className="sample-banner">⚠️ SAMPLE DATA — not a real student</div>
              )}

              <div className="parent-grid">
                <div className="stat-card">
                  <h3>Listen to this week&apos;s summary</h3>
                  <div style={{ display: "flex", alignItems: "center", gap: 14, marginTop: 14 }}>
                    <button
                      className="btn-primary"
                      onClick={() => {
                        if (!summaryData?.parts) return;
                        playPlaylist(
                          summaryData.parts,
                          lang,
                          (id) => setPlayingPartId(id),
                          () => setPlayingPartId(null)
                        );
                      }}
                    >
                      ▶ Play Summary
                    </button>
                    <div className={`pulse-bars ${playingPartId ? "active" : ""}`}>
                      <div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" /><div className="pulse-bar" />
                    </div>
                  </div>

                  <div className="sentence-list">
                    {(summaryData?.parts || []).map((p: any) => (
                      <div key={p.id} className={`sentence-item ${playingPartId === p.id ? "playing" : ""}`}>
                        {p.text}
                      </div>
                    ))}
                  </div>
                </div>

                <div className="stat-card">
                  <h3>Learner Overview</h3>
                  <div style={{ marginTop: 12, display: "flex", flexDirection: "column", gap: 10, fontSize: "0.94rem" }}>
                    <div>👤 <strong>Learner:</strong> {learnerName || "Anonymous"} ({grade})</div>
                    <div>📅 <strong>Practised:</strong> {summaryData?.days_practised ?? 0} days</div>
                    <div>🔥 <strong>Streak:</strong> {summaryData?.streak ?? 0} days</div>
                    {Object.entries(summaryData?.topic_levels || {}).map(([tid, lvl]) => (
                      <div key={tid}>⭐ <strong>{tid}:</strong> Level {String(lvl)} / 5</div>
                    ))}
                  </div>
                  <button className="btn-primary" style={{ width: "100%", marginTop: 18 }} onClick={copyWhatsAppSummary}>
                    💬 Copy WhatsApp Summary
                  </button>
                  <button
                    className="btn-ghost"
                    style={{ width: "100%", marginTop: 8 }}
                    onClick={() => {
                      const lines = [
                        `VidhyaVani AI — Weekly Progress Report`,
                        `Learner: ${learnerName || "Student"} (${grade})`,
                        `Days Practised: ${summaryData?.days_practised ?? 0}`,
                        `Streak: ${summaryData?.streak ?? 0} days`,
                        "",
                        "Topic Mastery:",
                        ...Object.entries(summaryData?.topic_levels || {}).map(([k, v]) => `- ${k}: Level ${v} / 5`),
                        "",
                        "Weekly Summary:",
                        ...(summaryData?.parts || []).map((p: any) => p.text),
                      ].join("\n");
                      const blob = new Blob([lines], { type: "text/plain;charset=utf-8" });
                      const url = URL.createObjectURL(blob);
                      const a = document.createElement("a");
                      a.href = url;
                      a.download = "vidhyavani_progress_report.txt";
                      a.click();
                      URL.revokeObjectURL(url);
                    }}
                  >
                    📄 Download Report
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* SCREEN 6: SETTINGS */}
          {tab === "settings" && (
            <div style={{ maxWidth: 680 }}>
              <h1 className="page-title">Settings</h1>
              <p className="page-sub">Personalize your voice & language experience</p>

              <div className="stats-grid" style={{ gridTemplateColumns: "1fr" }}>
                <div className="stat-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div>
                    <strong>🌐 Language</strong>
                    <div style={{ fontSize: "0.84rem", color: "#64748b" }}>Tamil, English, Hindi, or Kannada</div>
                  </div>
                  <select className="class-select" value={lang} onChange={(e) => setLang(e.target.value as Lang)}>
                    {supportedLangs.map((l) => (
                      <option key={l} value={l}>{LANG_LABELS[l]}</option>
                    ))}
                  </select>
                </div>

                <div className="stat-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div>
                    <strong>🎙️ Speech Preferences</strong>
                    <div style={{ fontSize: "0.84rem", color: "#64748b" }}>Primary Voice Mode</div>
                  </div>
                  <select
                    className="class-select"
                    value={speechPref}
                    onChange={(e) => {
                      const val = e.target.value as "voice_both" | "wispr";
                      setSpeechPref(val);
                      setInputMode(val === "wispr" ? "wispr" : "browser");
                    }}
                  >
                    <option value="voice_both">Voice Input & Output</option>
                    <option value="wispr">Wispr Flow Dictation Primary</option>
                  </select>
                </div>

                <div className="stat-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div>
                    <strong>🔔 Study Reminders</strong>
                    <div style={{ fontSize: "0.84rem", color: "#64748b" }}>Daily 5-minute sprint nudge</div>
                  </div>
                  <input type="checkbox" checked={notifEnabled} onChange={(e) => setNotifEnabled(e.target.checked)} />
                </div>

                <div className="stat-card">
                  <strong>ℹ️ About VidhyaVani AI</strong>
                  <p style={{ fontSize: "0.86rem", color: "#475569", marginTop: 6 }}>
                    Voice-first Socratic tutor for first-generation students (Classes 6–10). Zero PII is stored on the server; full Phone OTP & DPDP parental consent ship in the production roadmap.
                  </p>
                </div>
              </div>
            </div>
          )}
        </main>
      </div>

      {/* Daily Puzzle Modal */}
      {showPuzzleModal && (
        <div
          style={{
            position: "fixed", inset: 0, background: "rgba(15,23,42,0.45)",
            display: "grid", placeItems: "center", zIndex: 60, padding: 16,
          }}
          onClick={() => setShowPuzzleModal(false)}
        >
          <div className="stat-card" style={{ maxWidth: 480, width: "100%" }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h3>🏆 Daily Voice Puzzle</h3>
              <button className="btn-ghost" onClick={() => setShowPuzzleModal(false)}>✕</button>
            </div>
            <p style={{ marginTop: 10, fontSize: "0.98rem", fontWeight: 600, color: "#0f172a" }}>
              {DAILY_PUZZLE.question[lang] || DAILY_PUZZLE.question.en}
            </p>
            <p style={{ marginTop: 6, fontSize: "0.82rem", color: "#64748b" }}>
              💡 {DAILY_PUZZLE.hint[lang] || DAILY_PUZZLE.hint.en}
            </p>
            <form
              className="type-row"
              style={{ marginTop: 14 }}
              onSubmit={(e) => {
                e.preventDefault();
                const ans = puzzleAnswer.toLowerCase();
                if (!ans.trim()) return;
                const ok = DAILY_PUZZLE.keywords.some((k) => ans.includes(k));
                setPuzzleStatus(ok ? "correct" : "wrong");
                if (ok) {
                  setThinkingPts((p) => p + 10);
                }
              }}
            >
              <input
                autoFocus
                value={puzzleAnswer}
                onChange={(e) => setPuzzleAnswer(e.target.value)}
                placeholder="Speak with Wispr Flow or type your answer..."
              />
              <button className="btn-primary" type="submit">Check</button>
            </form>
            {puzzleStatus === "correct" && (
              <div style={{ marginTop: 12, padding: 10, borderRadius: 10, background: "#dcfce7", color: "#166534", fontWeight: 700 }}>
                🎉 Spot on! Each parallel bulb has its own path, so the other bulb keeps glowing! (+10 Thinking Points)
              </div>
            )}
            {puzzleStatus === "wrong" && (
              <div style={{ marginTop: 12, padding: 10, borderRadius: 10, background: "#fef3c7", color: "#92400e", fontWeight: 600 }}>
                🤔 Almost! Think about whether the second bulb still has a complete loop to the battery. Try again!
              </div>
            )}
          </div>
        </div>
      )}

      {/* Optional Non-Blocking Learner Profile Modal */}
      {showProfileModal && (
        <div
          style={{
            position: "fixed", inset: 0, background: "rgba(15,23,42,0.45)",
            display: "grid", placeItems: "center", zIndex: 60, padding: 16,
          }}
          onClick={() => setShowProfileModal(false)}
        >
          <div className="stat-card" style={{ maxWidth: 420, width: "100%" }} onClick={(e) => e.stopPropagation()}>
            <h3>Learner Profile (Optional)</h3>
            <p style={{ fontSize: "0.82rem", color: "#64748b", marginTop: 4 }}>
              Stored locally in your browser only. Full Phone OTP login & verified DPDP parental consent will be enabled in the production build.
            </p>
            <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 14 }}>
              <input
                style={{ padding: 10, borderRadius: 10, border: "1px solid #cbd5e1" }}
                placeholder="Nickname (optional)"
                value={learnerName}
                onChange={(e) => {
                  setLearnerName(e.target.value);
                  localStorage.setItem("vv_nickname", e.target.value);
                }}
              />
              <button className="btn-primary" onClick={() => setShowProfileModal(false)}>Done</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
export default App;
