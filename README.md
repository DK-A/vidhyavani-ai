# VidhyaVani AI — Voice-First Socratic Tutor for India (Classes 6–10)

> **Speak any Science, Math, or everyday curiosity in Tamil, Hindi, Kannada, or English — Vani listens, explains clearly, and guides you Socratically without spoiling the answer.**

[![Tests](https://img.shields.io/badge/pytest-24%20passed-10B981?style=flat-square)](#empirical-results--benchmarks)
[![Languages](https://img.shields.io/badge/Languages-EN%20%7C%20%E0%AE%A4%E0%AE%AE%E0%AE%BF%E0%AE%B4%E0%AF%8D%20%7C%20%E0%A4%B9%E0%A4%BF%E0%A4%A8%E0%A5%8D%E0%A4%A6%E0%A5%80%20%7C%20%E0%B2%95%E0%B2%A8%E0%B3%8D%E0%B2%A8%E0%B2%A1-0D5C46?style=flat-square)](#mvp-features-vs-complete-product-roadmap)
[![Voice First](https://img.shields.io/badge/Voice--First-Wispr%20Flow%20%2B%20Web%20Speech%20%2B%20WAV%20STT-059669?style=flat-square)](#why-voice-first)
[![License](https://img.shields.io/badge/License-MIT-334155?style=flat-square)](LICENSE)

---

## Why Voice-First?

First-generation school learners in India (Classes 6–10) think and reason faster in their spoken mother tongue than they can type on a QWERTY keyboard — especially in Tamil, Hindi, Kannada, or code-mixed English.

1. **Zero Typing Friction (Wispr Flow Primary + Hybrid Mic):** Auto-focused voice inputs let students dictate naturally using **Wispr Flow** (primary desktop voice workflow) or the built-in **Browser Mic** (`SpeechRecognition` with sequential `getUserMedia` + automatic WAV `/api/stt` fallback).
2. **Socratic Thinking Over Answer-Dumping:** Instead of handing out copy-paste answers, Vani diagnoses misconceptions, gives gentle hints, and asks one focused guiding question at a time.
3. **Warm Female Voice Output (`gTTS`):** Every curated sprint turn (446 bundled MP3 clips) and every dynamic Explore reply (`/api/tts`) speaks aloud in Vani's clear female voice across `en-IN`, `ta-IN`, `hi-IN`, and `kn-IN`.
4. **Parent Visibility Without Literacy Barriers:** The **For Parents** tab plays an audio weekly summary in the family's chosen language and exports a one-click WhatsApp or `.txt` progress report.

---

## IEEE-Standard Solution Architecture Pipeline

<p align="center">
  <img src="docs/ieee_architecture.png" alt="IEEE-Style System Architecture Pipeline" width="100%" />
</p>

| Pipeline Stage | Responsibility | Key Modules & Protocols |
|---|---|---|
| **I. Voice Capture Layer** | Captures Wispr Flow dictation, Web Speech API interim streams, or Web Audio PCM | `frontend/src/App.tsx`, `frontend/src/recorder.ts` |
| **II. Hybrid ASR & Router** | Sequential `getUserMedia` -> `SpeechRecognition`, WAV `POST /api/stt` fallback, intent routing | `backend/main.py` (`/api/stt`, `/api/route`) |
| **III. Socratic Core** | Negation-aware fuzzy matcher, 17-row state machine, curated + Wikipedia Q&A, optional LLM | `backend/matcher.py`, `backend/engine.py`, `backend/llm.py` |
| **IV. Audio & Visual Out** | 446 bundled MP3s, disk-cached `GET /api/tts`, animated 3-frame avatar, non-spoiler SVGs | `content/audio/`, `StudentAvatar.tsx`, `audio.ts` |
| **V. Zero-PII Store** | Tracks mastery levels (0–5), IST streaks, weekly activity bars, and parent summaries | `backend/store.py` (SQLite `vv.db`) |

---

## Dashboard Screenshot Gallery

| Home — Voice-First Hub & Quick Chips | Learn — 4-Language Topics & Daily Puzzle |
| :---: | :---: |
| ![Home Voice Hub](docs/screens/01_home_voice_hub.png) | ![Learn Topics](docs/screens/02_learn_topics.png) |
| **5-Minute Socratic Sprint & Live Avatar** | **My Progress — Streak & Mastery** |
| ![Socratic Sprint](docs/screens/03_socratic_sprint.png) | ![My Progress](docs/screens/04_my_progress.png) |
| **For Parents — Audio Summary & Export** | **Settings — Language & Voice Preferences** |
| ![For Parents](docs/screens/05_for_parents.png) | ![Settings](docs/screens/06_settings.png) |

---

## Empirical Results & Benchmarks

All benchmarks below were measured directly against the live codebase (`scripts/generate_artifacts.py` and `pytest tests -q`):

<p align="center">
  <img src="results/benchmark_plots.png" alt="VidhyaVani AI Empirical Benchmarks" width="100%" />
</p>

| Metric | Measured Result | Source |
|---|---|---|
| **Automated Test Suite** | **24 / 24 passed** (matcher, 17-row engine, store zero-PII, API, content gate) | `pytest tests -q` |
| **Near-Miss & Negation Rejection** | **47 / 47 rejected (100.0% safe)** — zero false-correct leaks | `tests/near_miss.yaml` |
| **Bundled Female TTS Audio** | **446 MP3 clips (18.52 MB)** — `en: 112`, `ta: 112`, `hi: 111`, `kn: 111` | `content/audio/` |
| **Median Endpoint Latency** | `/api/health` **4.47 ms** · `/api/route` **6.25 ms** · `/api/turn` **7.57 ms** · `/api/summary` **8.20 ms** | `results/benchmark_results.json` |

---

## MVP Features vs Complete Product Roadmap

| Capability | Current MVP (Implemented & Verified) | Complete Product (Roadmap) |
|---|---|---|
| **Voice Input** | Wispr Flow primary auto-focused input + Web Speech API + WAV `/api/stt` fallback | Wake-word hands-free mode + offline on-device Whisper Tiny |
| **Voice Output** | 446 bundled female `gTTS` MP3s + cached dynamic `GET /api/tts` | Custom regional neural voice cloning + speed controls |
| **Socratic Tutoring** | 4 curated Science/Math sprints (17-row FSM) + general Q&A (curated + Wikipedia + optional LLM) | Full NCERT/State-Board Classes 6–10 syllabus graph |
| **Visuals & Avatar** | Animated 3-frame illustrated Vani avatar (idle, listening, speaking) + non-spoiler SVGs | Real-time viseme lip-sync + interactive PhET-style simulations |
| **Parent & Progress** | Real SQLite streaks, mastery levels, audio weekly summary, WhatsApp + `.txt` download | Phone OTP login, DPDP parental consent, automated WhatsApp bot |

---

## Quickstart

### 1. Local Development
```powershell
pip install -r backend/requirements.txt
cd frontend && npm install && npm run build && cd ..
$env:VV_DEV_SHOW_UNSIGNED="1"
python -m uvicorn backend.main:app --host 0.0.0.0 --port 3000
```
Open **http://localhost:3000** in Google Chrome or Microsoft Edge.

### 2. Docker Compose
```bash
docker compose up --build
```

### 3. Vercel Deployment
Configured via [vercel.json](vercel.json), [api/index.py](api/index.py), and [requirements.txt](requirements.txt) (automatically uses `/tmp/vidhyavani_data` when `VERCEL=1`).

---

## License

MIT — see [LICENSE](LICENSE).
