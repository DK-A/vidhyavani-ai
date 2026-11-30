"""Generate VidhyaVani AI Pitch Deck (.docx + selectable-text .pdf) with embedded diagrams and screenshots."""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

from PIL import Image as PILImage
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DOCX_PATH = DOCS / "VidhyaVani_AI_Pitch_Deck.docx"
PDF_PATH = DOCS / "VidhyaVani_AI_Pitch_Deck.pdf"

EMERALD = RGBColor(0x0D, 0x5C, 0x46)
NAVY = RGBColor(0x0F, 0x17, 0x2A)
SLATE = RGBColor(0x47, 0x55, 0x69)
MUTED = RGBColor(0x64, 0x74, 0x8B)


def shade_cell(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def add_heading_styled(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.name = "Calibri"
    run.font.size = Pt(18 if level == 1 else 13)
    run.font.color.rgb = EMERALD if level == 1 else NAVY


def add_body(doc: Document, text: str, bold_prefix: str = "", space_after: int = 6) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.2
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
    rb.font.size = Pt(10.5)
    rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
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
    r1.font.size = Pt(11)
    r1.font.color.rgb = EMERALD
    r2 = p.add_run(body)
    r2.font.name = "Calibri"
    r2.font.size = Pt(10)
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
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, row in enumerate(rows):
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = tbl.cell(i + 1, j)
            shade_cell(cell, bg)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9.5)
            r.font.color.rgb = NAVY if j == 0 else SLATE
            if j == 0:
                r.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def to_png_stream(img_path: Path) -> io.BytesIO:
    buf = io.BytesIO()
    with PILImage.open(img_path) as im:
        im.convert("RGB").save(buf, format="PNG")
    buf.seek(0)
    return buf


def add_image_centered(doc: Document, img_path: Path, width_in: float, caption: str) -> None:
    if not img_path.is_file():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(to_png_stream(img_path), width=Inches(width_in))

    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_after = Pt(6)
    cr = cp.add_run(caption)
    cr.italic = True
    cr.font.name = "Calibri"
    cr.font.size = Pt(9)
    cr.font.color.rgb = MUTED


def build_docx() -> None:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.65)
        section.bottom_margin = Inches(0.65)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    # --- SLIDE 1: TITLE & EXECUTIVE VISION ---
    logo = ROOT / "frontend" / "public" / "logo.jpg"
    if logo.is_file():
        lp = doc.add_paragraph()
        lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        lp.add_run().add_picture(to_png_stream(logo), width=Inches(0.95))

    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_after = Pt(4)
    tr = tp.add_run("VidhyaVani AI")
    tr.bold = True
    tr.font.name = "Calibri"
    tr.font.size = Pt(28)
    tr.font.color.rgb = EMERALD

    sp = doc.add_paragraph()
    sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sp.paragraph_format.space_after = Pt(10)
    sr = sp.add_run("A Voice-First, Multilingual Socratic Tutor for First-Generation Learners in India (Classes 6–10)")
    sr.bold = True
    sr.font.name = "Calibri"
    sr.font.size = Pt(13)
    sr.font.color.rgb = NAVY

    add_callout(
        doc,
        "Scaler × Wispr Flow: India Runs on Voice — Submission Overview",
        "• Live Deployed App (HTTPS): https://vidhyavani-ai-rho.vercel.app/\n"
        "• GitHub Repository: https://github.com/DK-A/vidhyavani-ai\n"
        "• Languages Supported: English (en-IN), Tamil (ta-IN), Hindi (hi-IN), Kannada (kn-IN)\n"
        "• Core Promise: Speak any Science, Math, or everyday curiosity — Vani explains clearly first, then guides Socratically without spoiling the answer.",
    )

    add_heading_styled(doc, "1. The Opportunity: Why Voice-First Matters for India", level=1)
    add_body(
        doc,
        "Across India, over 100 million students in Classes 6–10 think, reason, and ask their sharpest questions in their spoken mother tongue. "
        "Yet nearly every digital learning tool expects fluent English typing on a QWERTY keyboard—turning a simple science curiosity into a frustrating spelling barrier. "
        "Meanwhile, generic AI chatbots hand over copy-paste answers immediately, bypassing the active thinking that builds real conceptual mastery.",
    )
    add_bullet(doc, "Voice as the Primary Interface: ", "Students express reasoning 3–4× faster by speaking than typing. VidhyaVani makes Wispr Flow dictation and one-tap browser voice effortless and natural.")
    add_bullet(doc, "Explain First, Then Socratic Guidance: ", "Vani first delivers a warm, spoken 1–2 sentence concept primer so learners feel supported, then guides them step-by-step with one focused question at a time.")
    add_bullet(doc, "Inclusive Family Loop: ", "Parents do not need English fluency or dashboards full of jargon—the For Parents tab speaks a weekly summary aloud in their home language and exports a one-click WhatsApp report.")

    doc.add_page_break()

    # --- SLIDE 2: SOLUTION & NOVELTY ---
    add_heading_styled(doc, "2. Our Solution & Key Technical Novelty", level=1)
    add_body(
        doc,
        "VidhyaVani AI combines human-centered pedagogy with resilient voice engineering so it works reliably across laptops, mobile phones, and low-bandwidth environments with zero mandatory paid API keys.",
    )

    add_styled_table(
        doc,
        ["Innovation Pillar", "Conventional Chatbots", "VidhyaVani AI Novelty"],
        [
            ["Voice Capture", "Text-first box; fragile Web Speech only", "Auto-focused Wispr Flow + sequential getUserMedia -> SpeechRecognition + 16 kHz WAV /api/stt fallback"],
            ["Pedagogy", "Dumps full final answers immediately", "Explain-First spoken primer + 17-row deterministic Socratic FSM (Diagnose -> Teach -> Transfer -> Wrap)"],
            ["Answer Safety", "Fooled by negation or near-misses", "Negation-aware + self-correction ('wait no') + Tamil-folding RapidFuzz matcher (47/47 near-misses rejected)"],
            ["Open Questions", "Generic fallback or expensive LLM only", "Greeting/small-talk layer + curated 4-language packs + live Wikipedia REST summary lookup (~383 ms)"],
            ["Voice Output", "Robotic OS male/default TTS", "446 bundled female gTTS MP3s (18.52 MB) + disk-cached dynamic GET /api/tts (7.94 ms hit)"],
            ["Privacy & Trust", "Requires login, stores PII", "Zero-PII SQLite store (device UUID only), IST streak tracking, daily 2-sprint healthy cap"],
        ],
    )

    add_heading_styled(doc, "3. IEEE-Standard System Architecture Pipeline", level=1)
    add_image_centered(
        doc,
        DOCS / "ieee_architecture.jpg",
        6.6,
        "Fig. 1. Five-stage IEEE-style system architecture pipeline with closed-loop Socratic guardrails.",
    )

    doc.add_page_break()

    # --- SLIDE 3: LIVE DASHBOARD GALLERY ---
    add_heading_styled(doc, "4. Live Product Experience & Dashboard Showcase", level=1)
    add_body(
        doc,
        "Every screen is designed around calm emerald-and-cream visual clarity, zero clutter, and instant voice feedback—featuring a 3-frame illustrated Vani avatar (idle, ear-cupping listening, and cheerful speaking).",
    )

    add_image_centered(
        doc,
        DOCS / "screens" / "01_home_voice_hub.png",
        5.5,
        "Fig. 2. Home Voice-First Hub with auto-focused Wispr Flow input, browser mic, animated Vani avatar, and quick-question chips.",
    )
    add_image_centered(
        doc,
        DOCS / "screens" / "03_socratic_sprint.png",
        5.5,
        "Fig. 3. Five-Minute Socratic Sprint showing spoken Concept Primer, non-spoiler diagram, live transcript, and mastery levels.",
    )

    doc.add_page_break()

    add_image_centered(
        doc,
        DOCS / "screens" / "05_for_parents.png",
        5.5,
        "Fig. 4. For Parents audio weekly summary in EN/TA/HI/KN with one-click WhatsApp share and downloadable progress report.",
    )

    # --- SLIDE 4: EMPIRICAL EVALUATION & ABLATIONS ---
    add_heading_styled(doc, "5. Empirical Evaluation, Inference Timings & Ablation Study", level=1)
    add_image_centered(
        doc,
        ROOT / "results" / "benchmark_plots.png",
        6.3,
        "Fig. 5. Measured audio coverage (446 MP3s), FastAPI endpoint latencies, near-miss safety (47/47), and MVP verification metrics.",
    )

    add_styled_table(
        doc,
        ["Component / Benchmark", "Measured Result", "Verification Method"],
        [
            ["Automated Test Suite", "24 / 24 Passed (2.44 s)", "pytest tests -q (matcher, 17-row FSM, store, API, content gate)"],
            ["Negation & Near-Miss Rejection", "47 / 47 Rejected (100.0% Safe)", "tests/near_miss.yaml evaluated on backend/matcher.py"],
            ["Matcher Inference Latency", "1.37 ms median", "scripts/run_ablations.py (in-process classify)"],
            ["Core REST API Latency", "4.47 – 8.20 ms median", "/api/health (4.47 ms), /api/route (6.25 ms), /api/turn (7.57 ms)"],
            ["Open-Topic Wikipedia Socratic", "382.64 ms", "Live Wikimedia REST summary + Socratic follow-up"],
            ["Cached Female TTS (/api/tts)", "7.94 ms median", "Disk-cached gTTS MP3 in data/tts_cache/"],
        ],
    )

    doc.add_page_break()

    # --- SLIDE 5: MVP VS COMPLETE PRODUCT ROADMAP ---
    add_heading_styled(doc, "6. MVP Scope vs. Complete Product Roadmap", level=1)
    add_body(
        doc,
        "Our hackathon MVP is fully deployed, tested, and usable today at https://vidhyavani-ai-rho.vercel.app/. "
        "Looking ahead, our architecture scales cleanly into a nationwide voice companion for rural and semi-urban schools.",
    )

    add_styled_table(
        doc,
        ["Capability", "Hackathon MVP (Live Today)", "Complete Product (Post-Hackathon Roadmap)"],
        [
            ["Voice Input", "Wispr Flow primary dictation + Web Speech + 16 kHz WAV /api/stt", "Wake-word hands-free mode + on-device Whisper Tiny offline ASR"],
            ["Voice Output", "446 female gTTS MP3s + cached dynamic /api/tts (EN/TA/HI/KN)", "Expressive regional neural voices across 12+ Indian languages"],
            ["Curriculum", "4 Science & Math Sprints + open-topic Explore & Daily Puzzle", "Full NCERT & State-Board Classes 6–10 mastery graph"],
            ["Avatar & Visuals", "3-frame animated Vani avatar + non-spoiler SVG diagrams", "Real-time viseme lip-sync + interactive physics/math simulations"],
            ["Family & Safety", "Zero-PII SQLite, audio weekly summary, WhatsApp & .txt export", "Phone OTP login, DPDP parental consent, automated WhatsApp nudges"],
        ],
    )

    add_callout(
        doc,
        "Conclusion: Built for Real Students, Ready Today",
        "VidhyaVani AI proves that voice-first learning does not require heavy paid infrastructure to feel warm, intelligent, and trustworthy. "
        "By pairing Wispr Flow and hybrid voice capture with explain-first Socratic pedagogy, we help every student think with confidence in the language of their home.",
    )

    DOCS.mkdir(exist_ok=True)
    doc.save(str(DOCX_PATH))
    print(f"DOCX saved: {DOCX_PATH} ({DOCX_PATH.stat().st_size // 1024} KB)")


def export_pdf_via_word() -> bool:
    try:
        import win32com.client  # type: ignore

        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(str(DOCX_PATH.resolve()))
        # 17 = wdFormatPDF
        doc.SaveAs(str(PDF_PATH.resolve()), FileFormat=17)
        doc.Close(False)
        word.Quit()
        return PDF_PATH.is_file()
    except Exception as exc:
        print(f"Word COM PDF export unavailable ({exc}); using ReportLab fallback...")
        return False


def export_pdf_via_reportlab() -> None:
    """Clean selectable-text PDF fallback matching the DOCX sections and images."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Image as RLImage, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    doc_pdf = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        title="VidhyaVani AI — Pitch Deck",
    )
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], textColor=colors.HexColor("#0D5C46"), fontSize=16, spaceAfter=6)
    body = ParagraphStyle("Body", parent=styles["Normal"], textColor=colors.HexColor("#334155"), fontSize=10, leading=14, spaceAfter=6)
    title_s = ParagraphStyle("TitleS", parent=styles["Title"], textColor=colors.HexColor("#0D5C46"), fontSize=24, spaceAfter=4)
    sub_s = ParagraphStyle("SubS", parent=styles["Normal"], alignment=1, textColor=colors.HexColor("#0F172A"), fontSize=12, spaceAfter=10)

    story = []
    story.append(Paragraph("VidhyaVani AI", title_s))
    story.append(Paragraph("<b>Voice-First, Multilingual Socratic Tutor for India (Classes 6–10)</b>", sub_s))
    story.append(Paragraph("Live App: https://vidhyavani-ai-rho.vercel.app/  |  GitHub: https://github.com/DK-A/vidhyavani-ai", sub_s))
    story.append(Spacer(1, 8))

    story.append(Paragraph("1. Why Voice-First for India?", h1))
    story.append(Paragraph(
        "Over 100 million students in Classes 6–10 think faster in Tamil, Hindi, Kannada, or spoken English than they can type. "
        "VidhyaVani AI replaces typing friction with Wispr Flow dictation and one-tap browser voice, explains concepts clearly first, "
        "and guides students Socratically without spoiling the answer.",
        body,
    ))
    story.append(Paragraph("2. IEEE-Standard Solution Architecture Pipeline", h1))
    ieee_img = DOCS / "ieee_architecture.jpg"
    if ieee_img.is_file():
        story.append(RLImage(str(ieee_img), width=6.6 * inch, height=3.1 * inch))
    story.append(PageBreak())

    story.append(Paragraph("3. Live Product Showcase", h1))
    for name in ("01_home_voice_hub.png", "03_socratic_sprint.png", "05_for_parents.png"):
        p = DOCS / "screens" / name
        if p.is_file():
            story.append(RLImage(str(p), width=5.6 * inch, height=3.3 * inch))
            story.append(Spacer(1, 6))
    story.append(PageBreak())

    story.append(Paragraph("4. Empirical Results, Timings & Ablations", h1))
    bp = ROOT / "results" / "benchmark_plots.png"
    if bp.is_file():
        story.append(RLImage(str(bp), width=6.4 * inch, height=4.1 * inch))
    data = [
        ["Metric", "Measured Result"],
        ["Automated Tests", "24 / 24 Passed (pytest tests -q)"],
        ["Near-Miss & Negation Safety", "47 / 47 Rejected (100.0%)"],
        ["Matcher Latency", "1.37 ms median"],
        ["Core API Latency", "4.47 – 8.20 ms median"],
        ["Bundled Female TTS Audio", "446 MP3 clips (18.52 MB, EN/TA/HI/KN)"],
    ]
    t = Table(data, colWidths=[2.6 * inch, 3.8 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0D5C46")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
    ]))
    story.append(t)
    doc_pdf.build(story)


if __name__ == "__main__":
    build_docx()
    if not export_pdf_via_word():
        export_pdf_via_reportlab()
    import fitz

    pdf = fitz.open(str(PDF_PATH))
    txt_len = sum(len(page.get_text()) for page in pdf)
    size_mb = round(PDF_PATH.stat().st_size / (1024 * 1024), 2)
    print(f"PDF verified: {PDF_PATH} | pages={len(pdf)} | size={size_mb} MB | selectable_chars={txt_len}")
