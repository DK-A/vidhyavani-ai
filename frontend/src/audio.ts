let currentAudio: HTMLAudioElement | null = null;

if (typeof window !== "undefined" && "speechSynthesis" in window) {
  window.speechSynthesis.getVoices();
}

export function stopAudio() {
  if (currentAudio) {
    currentAudio.pause();
    currentAudio = null;
  }
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}

export async function playClipOrSpeech(
  audioUrl: string | null,
  text: string,
  lang: string,
  onEnd?: () => void,
  onBlocked?: () => void
): Promise<void> {
  stopAudio();
  if (audioUrl) {
    try {
      const a = new Audio(audioUrl);
      currentAudio = a;
      a.onended = () => {
        currentAudio = null;
        onEnd?.();
      };
      a.onerror = () => {
        currentAudio = null;
        speakFallback(text, lang, onEnd);
      };
      await a.play();
      return;
    } catch (err: any) {
      if (err?.name === "NotAllowedError") {
        onBlocked?.();
        return;
      }
    }
  }
  speakFallback(text, lang, onEnd);
}

const BCP_MAP: Record<string, string> = {
  en: "en-IN",
  ta: "ta-IN",
  hi: "hi-IN",
  kn: "kn-IN",
};

const FEMALE_HINTS = [
  "neerja",
  "heera",
  "swara",
  "pallavi",
  "sapna",
  "kalpana",
  "kavya",
  "vani",
  "zira",
  "aria",
  "jenny",
  "hazel",
  "susan",
  "sonia",
  "libby",
  "female",
  "woman",
  "google हिन्दी",
  "google தமிழ்",
  "google ಕನ್ನಡ",
  "google uk english female",
];

const MALE_HINTS = [
  "ravi",
  "david",
  "mark",
  "hemant",
  "prabhat",
  "valluvar",
  "madhur",
  "gagan",
  "guy",
  "ryan",
  "george",
  "male",
];

function pickFemaleVoice(voices: SpeechSynthesisVoice[], bcp: string, lang: string): SpeechSynthesisVoice | undefined {
  const byLang = voices.filter((v) => v.lang.toLowerCase() === bcp.toLowerCase());
  const byPrefix = voices.filter((v) => v.lang.toLowerCase().startsWith(lang.toLowerCase()));
  const pool = byLang.length ? byLang : byPrefix;

  const isFemale = (v: SpeechSynthesisVoice) =>
    FEMALE_HINTS.some((h) => v.name.toLowerCase().includes(h));
  const isMale = (v: SpeechSynthesisVoice) =>
    MALE_HINTS.some((h) => v.name.toLowerCase().includes(h));

  return (
    pool.find(isFemale) ||
    pool.find((v) => !isMale(v)) ||
    voices.find((v) => v.lang.toLowerCase().startsWith("en") && isFemale(v)) ||
    pool[0]
  );
}

function speakFallback(text: string, lang: string, onEnd?: () => void) {
  if (typeof window === "undefined" || !("speechSynthesis" in window) || !text.trim()) {
    onEnd?.();
    return;
  }
  const voices = window.speechSynthesis.getVoices();
  const bcp = BCP_MAP[lang] || "en-IN";
  const u = new SpeechSynthesisUtterance(text);
  u.lang = bcp;
  u.rate = 0.95;
  u.pitch = 1.08; // Warm female tone for Vani
  const chosen = pickFemaleVoice(voices, bcp, lang);
  if (chosen) u.voice = chosen;
  u.onend = () => onEnd?.();
  u.onerror = () => onEnd?.();
  window.speechSynthesis.speak(u);
}

export async function playPlaylist(
  items: { id: string; audio: string | null; text: string }[],
  lang: string,
  onItem: (id: string) => void,
  onComplete: () => void
) {
  for (const item of items) {
    onItem(item.id);
    await new Promise<void>((resolve) => {
      playClipOrSpeech(item.audio, item.text, lang, () => resolve(), () => resolve());
    });
  }
  onComplete();
}
