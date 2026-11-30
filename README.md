# VidhyaVani AI — Voice-First Socratic Tutor for India (Classes 6–10)

> **Speak any Science, Math, or everyday curiosity in Tamil, Hindi, Kannada, or English — Vani listens, explains clearly, and guides you Socratically without spoiling the answer.**

[![Tests](https://img.shields.io/badge/pytest-24%20passed-10B981?style=flat-square)](#empirical-results--benchmarks)
[![Near-Miss Safety](https://img.shields.io/badge/Near--Miss%20Safety-47%2F47%20(100%25)-0D5C46?style=flat-square)](#ablation-study)
[![Languages](https://img.shields.io/badge/Languages-EN%20%7C%20%E0%AE%A4%E0%AE%AE%E0%AE%BF%E0%AE%B4%E0%AF%8D%20%7C%20%E0%A4%B9%E0%A4%BF%E0%A4%A8%E0%A5%8D%E0%A4%A6%E0%A5%80%20%7C%20%E0%B2%95%E0%B2%A8%E0%B3%8D%E0%B2%A8%E0%B2%A1-059669?style=flat-square)](#mvp-features-vs-complete-product-roadmap)
[![License](https://img.shields.io/badge/License-MIT-334155?style=flat-square)](LICENSE)

---

## Why Voice-First?

First-generation school learners in India (Classes 6–10) reason and express ideas faster in their spoken mother tongue than they can type on a QWERTY keyboard — especially in **Tamil (`ta-IN`)**, **Hindi (`hi-IN`)**, **Kannada (`kn-IN`)**, and **Indian English (`en-IN`)**.

1. **Zero Typing Friction (Wispr Flow Primary + Hybrid Mic):** Auto-focused voice inputs let students dictate naturally using **Wispr Flow** (primary desktop voice workflow) or the built-in **Browser Mic** (sequential `getUserMedia` → `SpeechRecognition` with automatic WAV `POST /api/stt` fallback).
2. **Socratic Thinking Over Answer-Dumping:** Instead of handing out copy-paste answers, Vani diagnoses misconceptions via a 17-row deterministic state machine, gives gentle hints, and asks one focused guiding question at a time.
3. **Consistent Female Voice Output (`gTTS`):** Every curated sprint turn (**446 bundled MP3 clips**, 18.52 MB) and every dynamic Explore reply (`GET /api/tts`, disk-cached) speaks aloud in Vani's warm female voice.
4. **Parent Visibility Without Literacy Barriers:** The **For Parents** tab plays a multi-sentence audio weekly summary in the family's chosen language and exports a one-click WhatsApp or `.txt` progress report.

---

## IEEE-Standard Solution Architecture Pipeline

<p align="center">
  <img src="docs/ieee_architecture.jpg" alt="IEEE-Style System Architecture Pipeline" width="100%" />
</p>

| Pipeline Stage | Responsibility | Implementation Modules |
|---|---|---|
| **I. Voice Capture Layer** | Captures Wispr Flow dictation, Web Speech interim streams, or Web Audio PCM | `frontend/src/App.tsx`, `frontend/src/recorder.ts` |
| **II. Hybrid ASR & Router** | Sequential `getUserMedia` → `SpeechRecognition`, WAV `POST /api/stt` fallback, intent & greeting router | `backend/main.py` (`/api/stt`, `/api/route`) |
| **III. Socratic Core** | Negation-aware fuzzy matcher, 17-row FSM engine, curated 4-language packs + Wikipedia lookup | `backend/matcher.py`, `backend/engine.py`, `backend/llm.py` |
| **IV. Multimodal Output** | 446 bundled MP3s, disk-cached `GET /api/tts`, animated 3-frame Vani avatar, non-spoiler SVGs | `content/audio/`, `StudentAvatar.tsx`, `audio.ts` |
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

## Project Structure

```text
vidhyavani-ai/
├── api/
│   └── index.py                  # Vercel serverless FastAPI entrypoint
├── backend/
│   ├── main.py                   # FastAPI app, rate limiter, /api/stt, /api/tts, /api/explore
│   ├── engine.py                 # 17-row deterministic Socratic FSM (diagnose -> teach -> transfer -> wrap)
│   ├── matcher.py                # Negation-aware, self-correction & Tamil-folding fuzzy classifier
│   ├── llm.py                    # Greetings, curated 4-lang Q&A, Wikipedia REST lookup & optional LLM
│   ├── content.py                # Strict YAML loader (prevents yes/no boolean coercion)
│   ├── store.py                  # Zero-PII SQLite persistence (streaks, mastery, weekly bars)
│   └── requirements.txt          # FastAPI, Uvicorn, Pydantic, RapidFuzz, httpx, SpeechRecognition, gTTS
├── content/
│   ├── ui.yaml                   # 4-language UI strings & parent summary templates
│   ├── topics/                   # circuits.yaml, photosynthesis.yaml, force_pressure.yaml, linear_equations.yaml
│   └── audio/{en,ta,hi,kn}/      # 446 pre-generated female gTTS MP3 clips (18.52 MB)
├── frontend/
│   ├── public/                   # Animated avatar frames (idle, listening, speaking), logo, 5 topic SVGs
│   └── src/
│       ├── App.tsx               # 6-screen SPA + Daily Voice Puzzle + Wispr Flow auto-focus
│       ├── recorder.ts           # Sequential getUserMedia -> SpeechRecognition + WAV /api/stt fallback
│       ├── audio.ts              # Clip-first playback + female speechSynthesis fallback
│       └── components/           # StudentAvatar.tsx, TutorBotAvatar.tsx
├── scripts/
│   ├── generate_artifacts.py     # Empirical benchmark runner & plot generator
│   ├── run_ablations.py          # Inference timing & ablation measurement script
│   ├── gen_audio.py              # Batch 4-language MP3 generator
│   └── check_content.py          # Strict YAML & <=25-word / 1-'?' content validator
├── results/
│   ├── benchmark_results.json    # Measured latency, audio coverage & safety metrics
│   └── benchmark_plots.png       # 4-panel empirical evaluation figure
├── docs/
│   ├── ieee_architecture.jpg     # IEEE-style 5-stage pipeline diagram
│   └── screens/                  # 6 captured 1280x800 live dashboard screenshots
├── tests/                        # 24 automated pytest tests + 47 near-miss cases
├── Dockerfile
├── docker-compose.yml
├── requirements.txt              # Root Vercel Python dependency manifest
└── vercel.json                   # Vercel build, static CDN & serverless API routing
```

---

## Empirical Results & Benchmarks

All measurements were collected directly from the running codebase (`scripts/generate_artifacts.py`, `scripts/run_ablations.py`, and `pytest tests -q`):

<p align="center">
  <img src="results/benchmark_plots.png" alt="VidhyaVani AI Empirical Benchmarks" width="100%" />
</p>

### Inference Timings (Measured)

| Component / Endpoint | Median Latency | Execution Path |
|---|---|---|
| **Negation-Aware Matcher (`classify`)** | **1.37 ms** | In-process Python (`backend/matcher.py`) |
| **Greeting / Small-Talk Router** | **< 0.01 ms** | Deterministic intent pre-filter (`backend/llm.py`) |
| **Curated 4-Lang Socratic Pack** | **0.01 ms** | In-memory topic-aware Q&A (`backend/llm.py`) |
| **Cached Female TTS (`GET /api/tts`)** | **7.94 ms** | Disk-cached MP3 (`data/tts_cache/`) |
| **Core REST Endpoints** | **4.47 – 8.20 ms** | `/api/health` (4.47 ms), `/api/route` (6.25 ms), `/api/turn` (7.57 ms), `/api/summary` (8.20 ms) |
| **Open-Topic Wikipedia Socratic Lookup** | **382.64 ms** | Live Wikimedia REST API (`POST /api/explore`) |

### Ablation Study

| Subsystem | Baseline (Ablated) | Full VidhyaVani Pipeline | Measured / Observed Impact |
|---|---|---|---|
| **Answer Safety Guard** | Naive keyword matching | `matcher.py` (Negation + Self-Correction + Tamil Folding + RapidFuzz) | **47 / 47 (100.0%)** near-miss & negated utterances rejected (`tests/near_miss.yaml`) |
| **Voice Input Reliability** | Browser `SpeechRecognition` only | Wispr Flow auto-focus + Sequential `getUserMedia` → `SpeechRecognition` + WAV `/api/stt` | Eliminates Windows mic contention & `network` dead-ends in embedded/restricted browsers |
| **General Doubt Handling** | Single generic fallback prompt | Greeting router + Curated 4-lang packs + Wikipedia REST lookup (`382.64 ms`) | Answers arbitrary topics (e.g., *black holes*, *Einstein*, *cricket*) with real facts + 1 Socratic question |
| **Voice Output Quality** | Browser `speechSynthesis` only | **446** bundled female `gTTS` MP3s + disk-cached `GET /api/tts` (`7.94 ms` hit) | Consistent warm female voice across all 4 languages without robotic OS voices |

---

## MVP Features vs Complete Product Roadmap

| Capability | Current MVP (Implemented & Verified) | Complete Product (Roadmap) |
|---|---|---|
| **Voice Input** | Wispr Flow primary auto-focused input + Web Speech API + WAV `/api/stt` fallback | Wake-word hands-free mode + offline on-device Whisper Tiny |
| **Voice Output** | 446 bundled female `gTTS` MP3s + cached dynamic `GET /api/tts` | Custom regional neural voice cloning + speed controls |
| **Socratic Tutoring** | 4 curated Science/Math sprints (17-row FSM) + general Q&A (curated + Wikipedia) | Full NCERT/State-Board Classes 6–10 syllabus graph |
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
