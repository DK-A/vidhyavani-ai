# VidhyaVani AI — Scaler × Wispr Flow Hackathon Blueprint

> **Hackathon:** India Runs on Voice (*Build for Bharat* — Scaler × Wispr Flow)  
> **Team:** Techtonics (Lead: **AKSHAYA SRELEKA P S**, Member: **DHAMARAI KANNAN A**, up to 3 members)  
> **Selected Track:** **Theme 03 · Inclusive Education** (*"Learning for first-generation students"*)  
> **Product Name:** **VidhyaVani AI** (*Vidhya* = Knowledge/Education · *Vani* = Voice · *AI*)

---

## 1. Critical Deadlines & Rules

- **29 Nov 2026, 11:59 pm IST:** Registrations & **Round 1** close (must pass all 3 sequential R1 activities to unlock Round 2).
  - *Team lock rule:* Team roster locks permanently on the first Round 1 submission.
  - *Submission rule:* Any team member can edit/save drafts; **only Team Lead (AKSHAYA SRELEKA P S)** can submit Round 1 activities.
- **30 Nov 2026:** **Round 2 — Submit your build** (any 1 team member can submit for the team).
- **2 Dec 2026:** Round 2 results & Finale shortlist announced.
- **13 Dec 2026:** **Round 3 — In-person Finale on campus** (continue developing Round 2 idea + live demo to Wispr leadership, AI founders, and investors).
- **Prize Pool:** ₹30 L across top 15 teams (1st: ₹7 L, 2nd: ₹5 L, 3rd: ₹3 L, 4th–15th: ₹1.25 L) + 12 months Flow Pro per member, sponsored Singapore trip, and Wispr interview access.

---

## 2. Complete Hackathon Requirements

### Round 1 · Warm-up (Gates Round 2, Not Scored)
All 3 activities are sequential and pass through an automated AI quality check:
1. **Activity 01 — Idea** *(Open now · 50–500 words · text only)*
   - Must cover: **The problem**, **Who has it, where & how often**, **The voice-first product (step by step)**, and **Why voice comes first**.
   - AI quality check prioritizes **whether voice is essential** and **how specific the problem is**.
2. **Activity 02 — Prompt** *(Unlocks after Activity 1 passes)*
   - Convert the Activity 1 idea into a prompt an AI app builder can use to create a working prototype.
3. **Activity 03 — Impact** *(Unlocks after Activity 2 passes)*
   - Describe who benefits if the idea works, what changes for them, and how you would measure it.

### Round 2 · The Build (Due 30 Nov 2026)
*Note from Dashboard FAQ: There is **no** common problem statement in Round 2—build any idea fitting Theme 3 (continuing Round 1 or starting fresh).*

#### Technical Requirements
- **Voice-First Working Prototype:** End users **must give input by voice** (any Indian language allowed; any tech stack/AI tools allowed).
- **Docker Compose:** The entire application must start cleanly with `docker compose up`.
- **No Committed Secrets & Keyless Startup:**
  - Do **not** commit real API keys. Include `.env.example` with placeholder values.
  - **Crucial:** The app **must boot via `docker compose up` and display its main screen even without a `.env` file or real API keys** (features requiring a key can display `"API key not set"` / run in graceful demo mode).

#### Exact Deliverables to Submit
1. **Public GitHub Repository** (keep public at least until 2 Dec results, or through 13 Dec Finale if shortlisted).
2. **YouTube Demo Video** (Public or Unlisted on **YouTube** only—Vimeo/Google Drive links are rejected; **≤ 3 minutes**, showing live voice interaction in the working prototype).
3. **Pitch / Idea Deck (PDF)** (**≤ 30 pages**, **≤ 10 MB**).
   - **Important:** *Only the text in the PDF is read during evaluation, not images.* Ensure all key content is real selectable text.
   - Must cover:
     1. Problem and solution
     2. Addressable market
     3. Third-party dependencies (voice providers, models, APIs) with cost/availability risks
     4. Go-to-market (GTM) plan
4. **Deployed Live Link (Optional):** Public URL (no login wall), matching the repo, for a small bonus.

---

## 3. Locked Preliminary Idea (Round 1 · Activity 1 Draft)

- **The problem:** First-generation school students either waste hours passively scrolling on smartphones or copy-paste homework answers from AI without understanding Science and Math. They lack guidance at home, and existing apps either lecture in dense English text or hand out instant answers that kill real thinking.
- **Who has it, where and how often:** Millions of first-generation students in Grades 6–10 across Tier-2, Tier-3, and rural India—on shared family smartphones at home during evening study or exam prep, facing conceptual roadblocks and unproductive screen time every single day.
- **The voice-first product:** **VidhyaVani AI**, a vernacular voice-first Socratic tutor built on Jane Street’s `socratic-tutor` skill-mapping methodology.
  1. **Start from their real need:** The student taps the mic and speaks their immediate need in their own language or Hinglish/Tanglish (e.g., *"Kal mera electricity chapter ka test hai, parallel circuit samjha do"* or *"Phone charger garam kyun hota hai?"*).
  2. **Diagnostic & 0–5 Skill Map:** VidhyaVani AI runs a 2-question spoken diagnostic to gauge baseline understanding and builds a live **0–5 Skill Mastery Map** for a focused 5-minute productive sprint.
  3. **One Socratic question at a time:** Instead of giving copy-paste answers, it asks **strictly one spoken question at a time** in simple regional language, listens to the student's reasoning, catches misconceptions, and nudges them until they discover the answer themselves.
  4. **Productive AI & Internet habits:** It coaches students on *how to think and ask better questions*—rewarding sharp follow-ups, scheduling spaced spoken reviews, and turning phone time into active curiosity rather than passive consumption.
- **Why voice comes first:** Socratic thinking is a live back-and-forth dialogue. First-generation students cannot type half-formed scientific reasoning in English on a small phone keyboard—typing breaks their curiosity and pushes them back to passive scrolling or copy-pasting. Speaking aloud in their mother tongue makes productive, critical-thinking AI mentorship effortless and natural.

---

## 4. Core Novelties (What Makes VidhyaVani AI a Top-1 Solution)

1. **Jane Street `agent_skills` (`socratic-tutor`) State Machine:**
   - Adapts [`janestreet/agent_skills`](https://github.com/janestreet/agent_skills) (`socratic-tutor` `SKILL.md` methodology) from a text coding-agent skill into a **voice-first pedagogy engine**:
     - `DIAGNOSTIC` → assesses baseline intuition before teaching.
     - `SKILL_MAP (0–5)` → breaks any chapter/curiosity into live sub-skills tracked from `0` to `5`.
     - `ONE_QUESTION_LOOP` → strictly one spoken question/nudge per turn; **never** lectures or hands out copy-paste answers.
     - `SPACED_REVIEW` → revisits weak sub-skills in future 5-minute sprints.
2. **Productive Time Hook (5-Minute Real-Need Sprints):**
   - Meets students at their exact moment of need (tomorrow's class test, stuck homework, or daily-life curiosity like *"why does a charger heat up?"*) and turns 5 minutes on a shared phone into measurable mastery gains.
3. **Productive AI & Internet Literacy Coach:**
   - Directly combats smartphone doomscrolling and AI copy-pasting by scoring **Question Quality / Reasoning Depth**—rewarding students when they hypothesize, challenge, or ask sharper follow-up questions to AI.
4. **Zero-Friction Vernacular Voice UX:**
   - Mobile-first web app (works on any phone or laptop browser via `docker compose up`) supporting code-switched Indian speech (Hinglish, Tanglish, Tamil, Hindi, English) with short spoken replies and visual skill-map feedback instead of walls of text.

---

## 5. Top-1 Round 2 Build Blueprint (`docker compose up`)

### Recommended Stack
- **Frontend:** React + Vite (mobile-first responsive web app) with browser `MediaRecorder` / Web Audio API for live voice capture, animated waveform, live **0–5 Skill Mastery Map**, **5-Minute Sprint Timer**, and **AI-Thinking / Question Quality Score**.
- **Backend:** Python **FastAPI** (or Node/Express) implementing:
  - `/api/health` & `/api/session/start`
  - `/api/voice-turn` (STT → Socratic State Machine → Skill Map Update + Question Quality Score → TTS / text response)
  - SQLite/JSON persistence for student skill maps & spaced review queue.
- **Voice & LLM Providers (with Keyless Demo Mode):**
  - Configurable via `.env` (e.g., Whisper / Groq / Sarvam / OpenAI / Gemini).
  - **Keyless Fallback:** If no API key is set when judges run `docker compose up`, the UI boots cleanly, displays a clear `"Demo Mode (API key not set)"` badge, and still lets judges test the full Socratic voice/scripted flow and live 0–5 Skill Map without errors.

### 3-Minute YouTube Demo Structure (Must Show Live Voice)
- **0:00–0:30:** The Hook — First-gen student with a phone: doomscrolling/copy-pasting vs. VidhyaVani AI.
- **0:30–1:45:** Live Voice Demo — Student speaks a Grade 8 Science doubt in Hinglish/Tamil-English; VidhyaVani AI runs a quick diagnostic, builds the **0–5 Skill Map**, asks **one Socratic question**, catches a misconception, and guides the student to the "aha!" moment.
- **1:45–2:30:** Novelty & AI Literacy — Show the **Skill Map leveling up**, **Question Quality score**, and **Spaced Review** powered by the `socratic-tutor` state machine.
- **2:30–3:00:** Architecture & Impact — `docker compose up` readiness, pan-India language reach, and Theme 3 impact.

### PDF Pitch Deck Checklist (Text-Readable, ≤ 30 Pages, ≤ 10 MB)
- Slide 1–2: **Problem & Solution** (First-gen students, rote learning + unproductive AI use → VidhyaVani AI).
- Slide 3–4: **Product & Novelty** (Voice-first UX + Jane Street `socratic-tutor` 0–5 Skill Map + AI Literacy score).
- Slide 5: **Addressable Market** (India Grades 6–10 regional/first-gen student TAM/SAM/SOM).
- Slide 6: **Third-Party Dependencies & Risks** (STT, LLM, TTS providers, per-minute/token cost estimates, latency, and fallback/open-source model mitigation).
- Slide 7: **Go-To-Market (GTM)** (School/teacher distribution, WhatsApp/community sharing, freemium 5-min daily sprints).
