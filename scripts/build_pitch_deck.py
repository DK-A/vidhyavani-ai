"""Generate IEEE-Standard VidhyaVani AI Pitch Deck (.docx + selectable-text .pdf)."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image as PILImage
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DOCX_PATH = DOCS / "VidhyaVani_AI_Pitch_Deck_IEEE.docx"
PDF_PATH = DOCS / "VidhyaVani_AI_Pitch_Deck_IEEE.pdf"

EMERALD = RGBColor(0x0D, 0x5C, 0x46)
NAVY = RGBColor(0x0F, 0x17, 0x2A)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)


def shade_cell(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def to_png_stream(img_path: Path) -> io.BytesIO:
    buf = io.BytesIO()
    with PILImage.open(img_path) as im:
        im.convert("RGB").save(buf, format="PNG")
    buf.seek(0)
    return buf


def add_heading_styled(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(11 if level == 1 else 7)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.name = "Calibri"
    run.font.size = Pt(15 if level == 1 else 12)
    run.font.color.rgb = EMERALD if level == 1 else NAVY


def add_body(doc: Document, text: str, bold_prefix: str = "", space_after: int = 5) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.18
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Calibri"
        rb.font.size = Pt(10.5)
        rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.color.rgb = SLATE


def add_bullet(doc: Document, lead: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    rb = p.add_run(lead)
    rb.bold = True
    rb.font.name = "Calibri"
    rb.font.size = Pt(10.2)
    rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.2)
    r.font.color.rgb = SLATE


def add_callout(doc: Document, title: str, body: str, bg_hex: str = "ECFDF5") -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    shade_cell(cell, bg_hex)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    r1 = p.add_run(title + "\n")
    r1.bold = True
    r1.font.name = "Calibri"
    r1.font.size = Pt(10.5)
    r1.font.color.rgb = EMERALD
    r2 = p.add_run(body)
    r2.font.name = "Calibri"
    r2.font.size = Pt(9.8)
    r2.font.color.rgb = NAVY
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        shade_cell(cell, "0D5C46")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(9.3)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, row in enumerate(rows):
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = tbl.cell(i + 1, j)
            shade_cell(cell, bg)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9.2)
            r.font.color.rgb = NAVY if j == 0 else SLATE
            if j == 0:
                r.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(3)


def add_image_centered(doc: Document, img_path: Path, width_in: float, caption: str) -> None:
    if not img_path.is_file():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(to_png_stream(img_path), width=Inches(width_in))

    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_after = Pt(5)
    cr = cp.add_run(caption)
    cr.italic = True
    cr.font.name = "Calibri"
    cr.font.size = Pt(8.8)
    cr.font.color.rgb = MUTED


def add_two_image_row(doc: Document, left: tuple[Path, str], right: tuple[Path, str]) -> None:
    tbl = doc.add_table(rows=2, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, (img_p, cap) in enumerate((left, right)):
        cell_img = tbl.cell(0, idx)
        p = cell_img.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if img_p.is_file():
            p.add_run().add_picture(to_png_stream(img_p), width=Inches(3.2))
        cell_cap = tbl.cell(1, idx)
        cp = cell_cap.paragraphs[0]
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cr = cp.add_run(cap)
        cr.italic = True
        cr.font.name = "Calibri"
        cr.font.size = Pt(8.5)
        cr.font.color.rgb = MUTED
    doc.add_paragraph().paragraph_format.space_after = Pt(3)


def build_docx() -> None:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.55)
        section.bottom_margin = Inches(0.55)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)

    # --- TITLE & IEEE ABSTRACT ---
    logo = ROOT / "frontend" / "public" / "logo.jpg"
    if logo.is_file():
        lp = doc.add_paragraph()
        lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        lp.add_run().add_picture(to_png_stream(logo), width=Inches(0.85))

    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_after = Pt(2)
    tr = tp.add_run("VidhyaVani AI: A Voice-First, Multilingual Socratic Tutoring System for First-Generation Learners in India")
    tr.bold = True
    tr.font.name = "Calibri"
    tr.font.size = Pt(20)
    tr.font.color.rgb = EMERALD

    sp = doc.add_paragraph()
    sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sp.paragraph_format.space_after = Pt(8)
    sr = sp.add_run(
        "Scaler × Wispr Flow: India Runs on Voice  |  Classes 6–10 (English, Tamil, Hindi, Kannada)\n"
        "Live App: https://vidhyavani-ai-rho.vercel.app/   •   Source: https://github.com/DK-A/vidhyavani-ai"
    )
    sr.font.name = "Calibri"
    sr.font.size = Pt(10)
    sr.font.color.rgb = NAVY

    add_callout(
        doc,
        "Abstract",
        "Over 100 million first-generation school students across India think and reason naturally in regional languages, yet most digital education platforms impose English keyboard friction or deliver copy-paste answers that bypass conceptual understanding. "
        "We present VidhyaVani AI, a voice-first, explain-first Socratic tutoring platform supporting English (en-IN), Tamil (ta-IN), Hindi (hi-IN), and Kannada (kn-IN). "
        "Our system integrates Wispr Flow primary dictation with a resilient hybrid speech pipeline (mobile-safe Web Speech + 16 kHz WAV /api/stt fallback), a negation-aware and self-correction-tolerant fuzzy classifier (1.37 ms median latency, 47/47 near-miss safety), "
        "a 17-row deterministic Socratic finite-state machine, context-preserving general Q&A (curated packs + live Wikimedia REST lookup), 446 bundled female gTTS audio clips, and a zero-PII SQLite mastery store with audio weekly parent summaries.",
    )
    add_body(
        doc,
        "Voice-First Education, Socratic Tutoring, Wispr Flow, Multilingual ASR, Negation-Aware NLP, Zero-PII Learning Analytics.",
        bold_prefix="Index Terms — ",
        space_after=6,
    )

    # --- SECTION I ---
    add_heading_styled(doc, "I. Introduction & Problem Statement", level=1)
    add_body(
        doc,
        "First-generation learners in Classes 6–10 face a dual barrier when using conventional EdTech tools: (1) input friction from typing complex Science and Mathematics terminology on a QWERTY keyboard in a second language, and (2) passive answer-dumping from generic chatbots that reveal final solutions without diagnosing misconceptions. "
        "VidhyaVani AI bridges this gap with a warm, optimistic, voice-first experience where students speak freely, receive a clear concept explanation first, and then reason step-by-step through Socratic dialogue.",
    )

    # --- SECTION II ---
    add_heading_styled(doc, "II. Why Voice-First? (Primary Interface Justification)", level=1)
    add_bullet(doc, "Wispr Flow as Primary Desktop Input: ", "Auto-focused input fields on both Home and Sprint screens allow students to hold their Wispr Flow hotkey, speak naturally in mixed regional phrasing, and submit effortlessly.")
    add_bullet(doc, "Cross-Device Hybrid Mic Pipeline: ", "On mobile (Android/iOS), Web Speech runs without simultaneous getUserMedia contention (continuous=false). On restricted desktop browsers, the recorder seamlessly switches to 16 kHz mono WAV capture via POST /api/stt.")
    add_bullet(doc, "Warm Female Voice Output (gTTS): ", "446 pre-generated female MP3 clips (18.52 MB) plus disk-cached GET /api/tts ensure every explanation and follow-up sounds natural and encouraging rather than robotic.")
    add_bullet(doc, "Parent Inclusion Without Literacy Barriers: ", "The For Parents screen speaks a multi-sentence weekly summary aloud in the family's chosen language and exports a one-click WhatsApp or .txt progress report.")

    doc.add_page_break()

    # --- SECTION III ---
    add_heading_styled(doc, "III. IEEE-Standard System Architecture Pipeline", level=1)
    add_image_centered(
        doc,
        DOCS / "ieee_architecture.jpg",
        6.8,
        "Fig. 1. Five-stage IEEE-style system architecture pipeline with closed-loop Socratic guardrails.",
    )
    add_styled_table(
        doc,
        ["Stage", "Core Responsibility", "Key Modules & Engineering Design"],
        [
            ["I. Voice Capture", "Wispr Flow dictation, live interim transcripts, 16 kHz PCM", "frontend/src/App.tsx (auto-focus), recorder.ts (downsampleTo16k)"],
            ["II. Hybrid ASR & Router", "Zero-contention SpeechRecognition + WAV /api/stt + intent routing", "backend/main.py (/api/stt, /api/route, /api/explore)"],
            ["III. Socratic Core", "Negation/self-correction matcher, 17-row FSM, context-aware Q&A", "matcher.py, engine.py, llm.py (greetings, curated + Wikipedia REST)"],
            ["IV. Multimodal Output", "446 female MP3s, cached /api/tts, 3-frame Vani avatar, 5 SVGs", "content/audio/, StudentAvatar.tsx, audio.ts, non-spoiler diagrams"],
            ["V. Zero-PII Store", "Mastery levels (0–5), IST streaks, weekly bars, daily 2-sprint cap", "backend/store.py (SQLite vv.db, /tmp/vidhyavani_data on Vercel)"],
        ],
    )

    # --- SECTION IV ---
    add_heading_styled(doc, "IV. Key Technical Novelty", level=1)
    add_styled_table(
        doc,
        ["Dimension", "Conventional Chatbots", "VidhyaVani AI Novelty"],
        [
            ["Pedagogy", "Dumps full answers immediately", "Explain-First spoken Concept Primer + 17-row Socratic FSM (Diagnose -> Teach -> Transfer -> Wrap)"],
            ["Answer Classification", "Naive keyword match fooled by negation", "Negation window + self-correction ('wait no') + Tamil folding + RapidFuzz (47/47 near-misses rejected)"],
            ["Open-Topic Follow-Ups", "Treats follow-up replies as new queries", "Context-preserving multi-turn Explore Mode remembers the topic across voice & typed replies"],
            ["Deployment & Cost", "Requires paid GPU/LLM API keys", "Runs 100% free on Vercel serverless + local/Docker with zero mandatory paid API keys"],
        ],
    )

    doc.add_page_break()

    # --- SECTION V ---
    add_heading_styled(doc, "V. Live Dashboard Showcase", level=1)
    add_body(doc, "All six screens are live at https://vidhyavani-ai-rho.vercel.app/ with an illustrated 3-frame Vani avatar (idle, ear-cupping listening, cheerful speaking).")
    add_two_image_row(
        doc,
        (DOCS / "screens" / "01_home_voice_hub.png", "Fig. 2. Home Voice Hub (Wispr Flow + Mic + Quick Chips)."),
        (DOCS / "screens" / "02_learn_topics.png", "Fig. 3. Learn Hub (4 Languages + Daily Voice Puzzle)."),
    )
    add_two_image_row(
        doc,
        (DOCS / "screens" / "03_socratic_sprint.png", "Fig. 4. 5-Minute Socratic Sprint + Concept Primer."),
        (DOCS / "screens" / "04_my_progress.png", "Fig. 5. My Progress (IST Streak & Mastery Levels)."),
    )
    add_two_image_row(
        doc,
        (DOCS / "screens" / "05_for_parents.png", "Fig. 6. For Parents (Audio Summary + WhatsApp/TXT)."),
        (DOCS / "screens" / "06_settings.png", "Fig. 7. Settings (Language & Primary Voice Mode)."),
    )

    doc.add_page_break()

    # --- SECTION VI ---
    add_heading_styled(doc, "VI. Empirical Evaluation, Inference Timings & Ablation Study", level=1)
    add_image_centered(
        doc,
        ROOT / "results" / "benchmark_plots.png",
        6.5,
        "Fig. 8. Empirical evaluation: 4-language MP3 coverage (446 clips), FastAPI latencies, 47/47 near-miss safety, and MVP summary.",
    )
    add_styled_table(
        doc,
        ["Measured Component / Endpoint", "Median Latency", "Observed Output / Verification"],
        [
            ["Negation-Aware Matcher (classify)", "1.37 ms", "47 / 47 (100.0%) near-miss & negated answers safely rejected"],
            ["Greeting & Curated Socratic Packs", "< 0.01 – 0.01 ms", "Instant 4-language explain-first + Socratic responses"],
            ["Core REST Endpoints", "4.47 – 8.20 ms", "/api/health (4.47 ms), /api/route (6.25 ms), /api/turn (7.57 ms), /api/summary (8.20 ms)"],
            ["Cached Female TTS (GET /api/tts)", "7.94 ms", "Disk-cached MP3 audio playback across EN/TA/HI/KN"],
            ["Open-Topic Wikipedia Lookup", "382.64 ms", "Real-time Wikimedia summary + Socratic follow-up"],
            ["Automated Test Suite (pytest)", "2.23 s total", "24 / 24 tests passing (matcher, 17-row FSM, store zero-PII, API, content gate)"],
        ],
    )

    # --- SECTION VII ---
    add_heading_styled(doc, "VII. Dependencies, Cost Resilience & Failure Fallbacks", level=1)
    add_body(
        doc,
        "VidhyaVani AI is engineered so no single external tool or paid API can break the core learning experience if it becomes costly, rate-limited, or unavailable:",
    )
    add_styled_table(
        doc,
        ["Dependency / Service", "Role in VidhyaVani AI", "What Happens If It Gets Costly or Stops Working"],
        [
            ["Wispr Flow (Desktop Voice)", "Primary hands-free dictation on laptop", "Browser Web Speech API, 16 kHz WAV /api/stt, or typed input / sample chips take over seamlessly"],
            ["Web Speech API & /api/stt", "Browser speech-to-text & WAV fallback", "Swaps cleanly to Wispr Flow, typed answers, 'Not sure', or 'Show Answer' chips; optional local Whisper Tiny on roadmap"],
            ["gTTS (Text-to-Speech)", "446 bundled female MP3s + /api/tts", "All 446 curated sprint clips are pre-bundled offline in content/audio/; dynamic turns fall back to browser speechSynthesis"],
            ["Wikimedia REST API", "Open-topic general Q&A lookup", "Falls back in <1 ms to curated 4-language Socratic packs and local deterministic guidance with zero crashes"],
            ["Optional OpenAI/Groq LLM", "Not required (optional enhancement)", "100% of sprints, 17-row FSM, matcher, and general Q&A run at ₹0 with zero external LLM API keys"],
        ],
    )

    add_heading_styled(doc, "VIII. Target Users, Market Size & Launch Plan", level=1)
    add_body(
        doc,
        "Target Users: First-generation students in Classes 6–10 (ages 11–16) and their parents across semi-urban and rural India—representing 100M+ learners who think faster in Tamil, Hindi, Kannada, or spoken Indian English than they type.",
    )
    add_bullet(doc, "Phase 1 — First 1,000 Users (Weeks 1–4): ", "Partner with 10 government-aided schools and after-school tuition centers in Tamil Nadu and Karnataka using WhatsApp parent groups and 5-minute daily voice sprint challenges.")
    add_bullet(doc, "Phase 2 — Community & Teacher Loop (Months 2–3): ", "Equip tuition teachers with zero-setup Vercel/Docker links and one-click WhatsApp parent audio summaries, driving organic word-of-mouth referrals across families.")
    add_bullet(doc, "Phase 3 — Statewide Scale (Months 4–12): ", "Expand from 4 to 12+ Indian languages aligned with NCERT & State-Board syllabi, add offline Whisper Tiny for low-connectivity schools, and introduce Phone OTP with DPDP parental consent.")

    add_heading_styled(doc, "IX. MVP Scope vs. Complete Product Roadmap", level=1)
    add_styled_table(
        doc,
        ["Capability", "Hackathon MVP (Live Today)", "Complete Product Roadmap"],
        [
            ["Voice Input & ASR", "Wispr Flow + Mobile-Safe Web Speech + 16 kHz WAV /api/stt", "Hands-free wake-word + offline on-device Whisper Tiny"],
            ["Voice Output", "446 female gTTS MP3s + cached /api/tts (EN/TA/HI/KN)", "Expressive regional neural voices across 12+ Indian languages"],
            ["Curriculum & Visuals", "4 Science/Math Sprints + Explore Mode + Daily Puzzle + 5 SVGs", "Full NCERT/State-Board Classes 6–10 graph + interactive sims"],
            ["Privacy & Family", "Zero-PII SQLite, audio weekly summary, WhatsApp + .txt export", "Phone OTP login, DPDP parental consent, automated WhatsApp nudges"],
        ],
    )

    add_heading_styled(doc, "X. Conclusion & Future Work", level=1)
    add_body(
        doc,
        "VidhyaVani AI demonstrates that an equitable, voice-first Socratic tutor can be both pedagogically rigorous and engineering-efficient without relying on costly proprietary GPU infrastructure. "
        "By unifying Wispr Flow desktop dictation, a contention-free mobile Web Speech and 16 kHz WAV /api/stt fallback pipeline, an explain-first Concept Primer, a negation-aware RapidFuzz classifier (1.37 ms median latency, 47/47 near-miss safety), "
        "and a 17-row deterministic finite-state machine across English, Tamil, Hindi, and Kannada, the platform removes the keyboard and language barriers that hold back over 100 million first-generation learners in Classes 6–10.",
    )
    add_body(
        doc,
        "Equally important, VidhyaVani AI extends learning beyond the student to the family through zero-PII SQLite mastery tracking, a healthy daily 2-sprint cap, warm female gTTS voice output (446 bundled clips plus disk-cached dynamic synthesis), "
        "and one-click audio and WhatsApp parent summaries. Deployed live on HTTPS via Vercel serverless, every core workflow—from multi-turn general Q&A to structured Science and Mathematics sprints—is verified end-to-end with 24/24 passing automated tests. "
        "In future work, we plan to integrate on-device Whisper Tiny for completely offline rural classrooms, expand to 12+ Indian languages aligned with the full NCERT and State-Board syllabus graph, and introduce Phone OTP with DPDP-compliant parental consent.",
    )

    add_heading_styled(doc, "References", level=1)
    refs = [
        "[1] Ministry of Education, Government of India, \"National Education Policy (NEP) 2020: Multilingualism, Foundational Literacy, and Experiential Learning,\" New Delhi, India, 2020.",
        "[2] K. VanLehn, \"The relative effectiveness of human tutoring, intelligent tutoring systems, and other tutoring systems,\" Educational Psychologist, vol. 46, no. 4, pp. 197–221, 2011.",
        "[3] Wispr Flow, \"Context-Aware Voice Dictation and Accessibility Input Pipeline,\" 2025. [Online]. Available: https://wisprflow.ai/",
        "[4] W3C Community Group, \"Web Speech API Specification (SpeechRecognition & SpeechSynthesis),\" World Wide Web Consortium, 2024. [Online]. Available: https://wicg.github.io/speech-api/",
        "[5] W3C, \"Media Capture and Streams (navigator.mediaDevices.getUserMedia),\" World Wide Web Consortium, 2024.",
        "[6] M. Bachmann, \"RapidFuzz: Fast String Matching in Python and C++,\" GitHub Repository, 2024. [Online]. Available: https://github.com/rapidfuzz/RapidFuzz",
        "[7] S. Ramírez, \"FastAPI: Modern, High-Performance Python Web Framework,\" 2024. [Online]. Available: https://fastapi.tiangolo.com/",
        "[8] Wikimedia Foundation, \"Wikimedia REST API v1 — Page Summary Service,\" 2024. [Online]. Available: https://en.wikipedia.org/api/rest_v1/",
    ]
    for ref in refs:
        add_body(doc, ref, space_after=3)

    DOCS.mkdir(exist_ok=True)
    doc.save(str(DOCX_PATH))
    print(f"DOCX saved: {DOCX_PATH} ({DOCX_PATH.stat().st_size // 1024} KB)")


def export_pdf_via_word() -> bool:
    try:
        import win32com.client  # type: ignore

        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(str(DOCX_PATH.resolve()))
        doc.SaveAs(str(PDF_PATH.resolve()), FileFormat=17)
        doc.Close(False)
        word.Quit()
        return PDF_PATH.is_file()
    except Exception as exc:
        print(f"Word COM PDF export unavailable ({exc})")
        return False


if __name__ == "__main__":
    build_docx()
    if not export_pdf_via_word():
        raise RuntimeError("Word COM PDF export failed")
    import fitz

    pdf = fitz.open(str(PDF_PATH))
    txt_len = sum(len(page.get_text()) for page in pdf)
    size_mb = round(PDF_PATH.stat().st_size / (1024 * 1024), 2)
    print(f"PDF verified: {PDF_PATH} | pages={len(pdf)} | size={size_mb} MB | selectable_chars={txt_len}")
