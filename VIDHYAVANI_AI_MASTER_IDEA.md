# VidhyaVani AI — Master Spec v5 (Technically Airtight)

> **Hackathon:** India Runs on Voice (Build for Bharat · Scaler × Wispr Flow) · **Theme 03 · Inclusive Education**  
> **Team Techtonics:** Akshaya Sreleka P S (Lead) · Dhamarai Kannan A · **Build due 30 Nov 2026, 11:59 pm IST** · Finale 13 Dec
>
> **Governing rule:** every sentence in the repo, video and deck must stay true on a clean clone with no keys and no `.env`. Anything that cannot pass that test is labelled **roadmap**.  
> **Second rule:** the system **fails closed** — when in doubt it never awards mastery, never claims support it has not verified, and never ships unreviewed language.

**What changed from v4:** (A) negation-aware, fail-closed matcher with regression suite · (B) deterministic mastery transition table; completion and mastery are separate in the DB · (C) precise offline/voice claims · (D) language sign-off gate that hides unreviewed languages · (E) a re-planned 3-minute demo · plus sample-data previews so judges can see week-long features.

---

## 1. Pitch
**A voice tutor that never gives the answer.** A first-generation student speaks a Science or Math doubt in Tamil, Hindi, English or a mix. VidhyaVani finds the *specific misconception*, asks **one short spoken question at a time (≤ 25 words)**, and walks the student to the "aha" in a 5-minute sprint. A daily puzzle and streak bring them back; a **spoken weekly summary lets a parent who can't read English hear how their child is doing.**  
*Positioning:* **Others give answers. VidhyaVani gives students a voice — and gives parents a way to listen.**

## 2. Problem, users, why voice
- **Problem (7 pm, shared phone, test tomorrow):** nobody at home can explain "parallel circuit". The student scrolls, or pastes homework into a chatbot, copies four paragraphs of English and understands nothing.
- **Users:** first-generation learners, Classes 6–10, Tier-2/3/rural, vernacular medium, shared Android phones, 30–45 min after 7 pm. *Karthik* (13, Class 8, Tamil medium); *Priya* (12, Class 7, Hinglish).
- **Why voice is essential:** Socratic learning is a spoken exchange of half-formed ideas. A student can *say* "the first bulb uses up the current" in Tamil in three seconds but cannot *type* it in English on a small keyboard. Remove voice and it becomes a typing wall or an answer-bot.

## 3. Scope: three pillars, honestly sized
| Pillar | In the build | Roadmap (not claimed) |
|---|---|---|
| **1 · Misconception engine** | 2 **flagship** topics (Circuits; Heating effect of current) + up to 2 **beta** topics (Force & Pressure; Linear equations) | Full curriculum, teacher authoring tool |
| **2 · Keyless voice** | Browser STT, bundled clips, type-instead fallback, sample-reply chips | On-device STT/TTS, IVR/WhatsApp voice |
| **3 · Streak + spoken parent summary** | Daily puzzle, streak, summary from fixed clips, sample-week preview | Auto WhatsApp/SMS delivery, OTP, verified parental consent |

**Language ship rule (see §8):** a topic×language is offered only if signed off; else English only. **The video uses one flagship topic in the language(s) that are signed off.**

## 4. Pillar 1 — The engine

### 4.1 Sprint flow
`ROUTE → DIAGNOSE (2 probes, no hints) → TEACH → TRANSFER → WRAP → SCHEDULE_REVIEW`
- **ROUTE:** keyword + whitelist-fuzzy match to a topic; no match → topic chips or **Explore Mode** (§4.6).
- **TEACH outcomes:** *correct* → level-up; *known misconception* → targeted **counter-question** (the next turn is graded against that counter's own expected answer); *partial* → one clarifying question (max 2 per probe, then treated as unclear); *unclear* → **hint ladder** Nudge → Daily-life analogy → Contrast → Reveal-and-restate, then always advance (never dead-end).
- **Noise:** empty/garbled/low-confidence STT (`0 < confidence < 0.35`) → "Say that again?" — **no hint, no mastery change**. Confidence `0`/`undefined` = *unknown*, not low.
- **Invariants in code, not prompts:** exactly one `?`, ≤ 25 words, target concept not stated before an attempt (except reveal), transitions depend only on the verdict.

### 4.2 Matcher — fail-closed, negation-aware
**Principle:** *credit requires positive evidence; any ambiguity downgrades to partial/unclear, never to correct.*

**Pattern language (YAML):**
```yaml
exact: [parallel, series, தனி, समांतर]           # accepted verbatim for short answers (≤3 tokens)
fuzzy_terms: [parallel, series]                   # the ONLY words allowed fuzzy matching (Latin, ≥6 chars, ratio ≥ 85)
correct:
  - {all: [[other, others, baaki, மற்ற], [glow, glows, jalte, எரி, எரியும்]], window: 6}
  - {all: [[separate, own, alag, தனி, தனித்தனி], [path, wire, rasta, வழி]], window: 6}
  - {all: [[still, tab bhi], [glow, jalte, எரி]], window: 6}
misconceptions:
  - id: used_up
    patterns:
      - {all: [[uses, used, finish, khatam, खत्म, தீர்ந்து, குறைந்து], [current, करंट, கரண்ட்]], window: 6}
      - {phrase: [uses, it, all]}
    counter: {q: {...}, correct: [...], exact: [...]}
```
**Algorithm (`backend/matcher.py`):**
1. Normalise: lowercase, NFC, curly→straight apostrophes, strip punctuation (keep Devanagari U+0900–097F, Tamil U+0B80–0BFF), tokenise.
2. **Self-correction:** if a marker (`wait`, `actually`, `i mean`, `sorry`, `no wait`, `illa illa`, `nahi nahi`) appears, classify only the segment **after the last marker** (empty segment → noise).
3. For each pattern, all groups must hit within `window` tokens (phrase alternatives are token sequences). Fuzzy only for `fuzzy_terms`.
4. **Negation scope:** a hit is **negated** if any negator is within ±3 tokens of its span. Negators are the union of English / Hindi / Tamil lists (students code-mix), including Tamil suffix forms (`-ாது`, `-வில்லை`) — lists are extended with the native reviewer's input and every regression case.
5. Decision (first match wins):
```text
misconception hit (un-negated) AND correct hit (un-negated) → partial   # contradiction
misconception hit (un-negated)                              → misconception:<id>
correct hit un-negated AND correct hit negated              → partial
correct hit un-negated, no negated-correct                  → correct
correct hit negated only ("current doesn't flow")           → partial   # never credit
no hit                                                      → unclear
≤3 tokens: only `exact` / whitelist-fuzzy can be correct; any negator present → partial
```
A negated *misconception* ("it is **not** used up") is neutralised (not a misconception) and earns **no** credit by itself.  
**LLM judge (optional) is subordinate:** it may upgrade `unclear` → `correct` only if the rules found **no** misconception hit and **no** negation in the matched span; otherwise rules veto. LLM timeouts/invalid JSON → rules verdict.

### 4.3 Regression and safety tests (hard gate)
- `tests/matcher_cases.yaml`: `utterance, lang, probe, expected` — **append-only**: every misclassification found in testing is added here *with the fix commit*.
- **Negation sweep (property test):** for every correct phrase, auto-generate variants with a negator inserted in scope (en/hi/ta) → assert verdict ≠ `correct`.
- **Near-miss suite:** ≥ 40 wrong/near-miss utterances per flagship topic (kids' short words, partial truths) → assert **false-correct = 0**.
- **Real STT variants:** hidden `/debug/stt` page logs transcript + confidence; every target answer spoken ×5 per language in Chrome Android (plus one noisy take) by native speakers; add the distinct outputs as patterns/`exact`.

### 4.4 Mastery transition table
Mastery is an **integer 0–5 per sub-skill**, written only by the events below. **Completion is a separate record.**
| # | Event | Mastery effect (`L` = current level) | Other effect |
|---|---|---|---|
| 1 | Topic opened, sub-skill never seen | `L = 0` (untested) | — |
| 2 | Diagnostic: unclear / noise-free but no credit | `L = max(L, 1)` | no hints given |
| 3 | Diagnostic: misconception detected | `L = min(max(L,1), 2)` | record misconception id |
| 4 | Diagnostic: correct (un-negated, full match) | `L = max(L, 4)` | sub-skill's teach step skipped |
| 5 | Teach: correct, **0 hints** | `L = max(L, 4)` | — |
| 6 | Teach: correct after hint 1–3 (nudge / analogy / contrast) | `L = max(L, 3)` | — |
| 7 | Teach: correct restate after **reveal** | `L = max(L, 2)` | — |
| 8 | Teach: reveal shown, no correct restate (moved on) | **no change** | advance |
| 9 | Misconception detected in teach | `L = min(L, 2)` (once per misconception id per sprint) | counter-question armed |
| 10 | Counter-question answered correctly | **no change** | return to original idea; counts as hint 1 |
| 11 | `partial` verdict (clarify) | **no change** | max 2 clarifications, then treated as unclear |
| 12 | Noise / low-confidence STT | **no change** | "Say that again?" |
| 13 | Transfer: correct, **0 hints** | `L = 5` | **only path to 5** |
| 14 | Transfer: correct with hints | **no change** | — |
| 15 | Transfer: wrong after full ladder | **no change** | advance |
| 16 | **WRAP completed** (full or partial credit) | **no change — never** | `sprints.completed = 1`, `wrap_full` flag, streak credit, schedule review |
| 17 | Spaced review: correct | **no change** | `box = min(box+1, 2)`, new due date |
| 18 | Spaced review: wrong | `L = min(L, 3)` | `box = 0` |
| 19 | Explore Mode (any event) | **no change** | not recorded in metrics |
| 20 | Streak/Daily Puzzle completion | **no change** | streak credit only |

**Schema:**
```sql
CREATE TABLE mastery (device_id TEXT, topic_id TEXT, sub_id TEXT,
  level INTEGER NOT NULL CHECK (level BETWEEN 0 AND 5), updated TEXT,
  PRIMARY KEY (device_id, topic_id, sub_id));
CREATE TABLE sprints (id INTEGER PRIMARY KEY, device_id TEXT, topic_id TEXT, started TEXT,
  completed INTEGER DEFAULT 0, wrap_full INTEGER DEFAULT 0, hints_used INTEGER, thinking_points INTEGER);
CREATE TABLE reviews (device_id TEXT, topic_id TEXT, sub_id TEXT, box INTEGER, due TEXT,
  PRIMARY KEY (device_id, topic_id, sub_id));
CREATE TABLE streak (device_id TEXT PRIMARY KEY, streak INTEGER, best INTEGER, last_day TEXT, freezes INTEGER);
-- No name, phone, audio or transcript columns exist.
```
Spaced review applies to sub-skills at level ≥ 3, intervals **Day 1 / 3 / 7**. *Thinking points* (student's own why/what-if turns) are an engagement signal, never a mastery input.

### 4.5 Content pack
`ui` (shared lines incl. `say_again`, `clarify`) · `diagnostic[2]` · `subskills[]` (`teach`, `visual`, misconception `counter{q, correct, exact}`, 4 hints) · `transfer` · `wrap{must_include (≥2 groups), nudge}` · `samples` · `review{ta,hi,en}` sign-off block (§8). Daily Puzzle draws from `transfer` + counters (no separate content).

### 4.6 Explore Mode ("Explore — ungraded")
Outside the bank. Same ≤ 25-word / one-question guardrails; **awards nothing** (row 19). With a key: LLM follow-ups under code guardrails and "do not state facts as answers". Keyless: four generic prompts and an honest line — "I can only check answers on the topics I know — pick one below." A graceful dead-end handler, never demoed.

## 5. Pillar 2 — Voice, stated precisely
| Component | Needs internet? | Needs API key? | Claim we may make |
|---|---|---|---|
| Lesson engine, matcher, mastery, DB | **No** | **No** | "Core engine runs fully offline, keyless." |
| Bundled audio clips (questions, hints, summary pieces) | **No** | **No** | "Pre-generated audio plays offline, keyless." |
| **Browser speech recognition (STT)** | **Depends on browser/vendor** | No | "Speech recognition depends on the browser; it needs no API key from us." |
| Type-instead box | No | No | "Always available as an offline fallback." |
| `speechSynthesis` fallback | Depends on installed OS voices | No | Best-effort only |
| Optional LLM / server STT / server TTS | Yes | Yes | Optional upgrades |

- Speech out: **bundled clips first** (keyed `sha1(lang|text)` + `manifest.json`), then `speechSynthesis`; every spoken line also shown as text with 🔊 Replay. Dev-time clip generator (`scripts/gen_audio.py`): `edge-tts` is dev-time only, never a commercial dependency.
- Speech in: `SpeechRecognition` (`ta-IN`, `hi-IN`, `en-IN`), one utterance per turn, confidence guard, mic-denied help card; type box if unsupported, after two `no-speech` errors, or on tap (also works with Wispr Flow system dictation — not an integration).
- **Sample-reply chips** (wrong / misconception / correct) tagged "sample" for mic-less judges; the **video shows real live voice, no chips.**
- Non-spoiler SVG per sub-skill (setup only, never the answer) with alt text.

## 6. Pillar 3 — Streak and spoken parent summary
- **Streak:** +1 per IST calendar day with ≥ 1 **completed** sprint or Daily Puzzle; one freeze earned per 7-day streak (max 2) covers one missed day; gentle copy ("Streak paused — welcome back"). **Healthy cap:** after 2 sprints/day → "Great work! Phone break — see you tomorrow."
- **Parent summary from fixed clips (works offline/keyless):** composed from a small vocabulary and played as a playlist of pre-rendered pieces (`stems` + `numbers 0–10` + `topic names`, ≈ 30 clips × language, label-then-number phrasing). Text shown on screen + 1-tap **Copy WhatsApp summary** (`wa.me`, no key). **No name/phone/PII.**
- **Judge-visible without waiting a week:** **"Summary so far"** plus two clearly bannered preview buttons — **"Preview: sample week"** (`/api/summary?sample=1`) and **"Preview: tomorrow's review"** (`/api/review/due?sample=1`) — with a persistent **"SAMPLE DATA — not a real student"** banner (never touches DB).
- **Roadmap:** automatic weekly WhatsApp/SMS to a verified number after OTP + verified parental consent.

## 7. Privacy for minors
Server stores only an anonymous `device_id` and the four tables in §4.4. **No name, phone, audio or transcripts are persisted;** transcripts live in memory for the session. Disclose browser STT vendor audio & optional LLM/TTS/STT text. Per-IP rate limit on `/api/*`; keys server-side only; `.env` git-ignored; `.env.example` placeholders. Roadmap: phone OTP, verified parental consent under DPDP framework ("designed for"), school data agreements.

## 8. Language quality gate
**Rule:** *machine translation may draft; only a native reviewer may ship.* A topic×language is exposed in the UI **only if** its sign-off (`review.<lang>.signed: true`) is present; otherwise hidden and falls back to English. Enforced by `scripts/check_content.py` (checks missing lines, >25 words, ≠1 `?`, stale clip hashes, post-sign-off edits).

## 9. Architecture, Docker, hosting
Multi-stage `Dockerfile` (Node 20 → Python 3.12 serving `/static` + API on port `3000`). Compose uses `environment: ${VAR:-}` defaults, boots with **no `.env`**, shows **"Demo Mode (no API key)"**, and `/` returns the React app. Optional live link: same Dockerfile, HTTPS required for mic (*HF Docker Spaces* need `app_port: 3000` in README front matter and the direct `*.hf.space` URL).

## 10. Trade-offs
Code owns lesson + rules veto LLM · Fail-closed matcher (zero false-correct) · 2 flagship topics only · Browser STT (free, Chrome/Edge, online) · Bundled clips first (offline, fixed vocab) · Sign-off gate on languages · Anonymous IDs only.

## 11. The 3-minute demo, re-planned
**0:00–0:15** Karthik hook → **0:15–0:30** `docker compose up` keyless boot → **0:30–2:10** uncut live Tamil sprint on Circuits (real mic, no chips: doubt → diagnostic → misconception → counter-question → hint → "aha" bar 2→4 → transfer bar 5) → **2:10–2:35** Parent summary Tamil audio + streak → **2:35–2:50** 1-slide architecture ("Code owns the lesson — AI only assists") → **2:50–3:00** Repo URL + tagline.

## 12. Deliverables
Public GitHub (`vidhyavani-ai`, MIT attribution to Jane Street's `socratic-tutor`, ≥ 300 lines own code, `pytest`) · YouTube demo (≤ 3:00) · Pitch deck PDF (≤ 30 pp, ≤ 10 MB, selectable text, sourced UDISE+/ASER market, competitive gap, dependencies & risks, keyless vs keyed cost arithmetic, planned pilot, GTM, roadmap, fail-closed matcher differentiator).

## 13. Claims versus reality & Acceptance tests
Every claim in §13 must pass the 7 acceptance tests in §14: fresh-clone `docker compose up` (<2 min, no `.env`), `pytest` matcher/negation/near-miss (`false-correct = 0`)/mastery/WRAP-invariant/`check_content.py`, Chrome Android voice sprint in signed-off languages, offline container split test, Firefox/mic-denied fallback, clean git history + selectable PDF + ≤3:00 video, and friend ZIP download test.

## 14. Work order and cut order
**Order:** engine + matcher + tests → flagship content (English) → native review → audio clips → STT variants → UI/voice → Docker clean start → video → deck → submit with buffer.  
**Cut if short:** live link → beta topics → Daily Puzzle polish → Explore LLM path → non-flagship SVGs.  
**Never cut:** keyless flagship sprint, Docker clean start, matcher safety tests, native sign-off (cut the *language* instead), real-voice video.
