"""FastAPI server for VidhyaVani AI."""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.content import load_content
from backend.engine import TutorEngine
from backend.llm import explore_socratic_reply, is_llm_configured
from backend.store import Store

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
_DEFAULT_DATA = "/tmp/vidhyavani_data" if os.getenv("VERCEL") else str(ROOT / "data")
DATA_DIR = Path(os.getenv("VV_DATA_DIR", _DEFAULT_DATA))
STATIC_DIR = ROOT / "static"

# Load local .env if present (never overwrite explicit env vars)
_ENV_FILE = ROOT / ".env"
if _ENV_FILE.is_file():
    for _line in _ENV_FILE.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if not _line or _line.startswith("#") or "=" not in _line:
            continue
        _k, _v = _line.split("=", 1)
        os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

BUNDLE = load_content(CONTENT_DIR)
STORE = Store(DATA_DIR / "vv.db")
ENGINE = TutorEngine(BUNDLE, STORE)

app = FastAPI(title="VidhyaVani AI", version="1.0.0")

# Simple in-memory per-IP rate limiter (60 req/min on /api/*)
_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)
RATE_LIMIT = int(os.getenv("VV_RATE_LIMIT", "60"))


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        ip = request.client.host if request.client else "unknown"
        now = time.time()
        bucket = [ts for ts in _RATE_BUCKETS[ip] if now - ts < 60.0]
        if len(bucket) >= RATE_LIMIT:
            return JSONResponse(
                status_code=429,
                content={"error": {"code": "rate_limited", "message": "Too many requests. Please wait a minute."}},
            )
        bucket.append(now)
        _RATE_BUCKETS[ip] = bucket
    return await call_next(request)


def _signed_langs(meta: dict) -> list[str]:
    rev = meta.get("review", {})
    return [
        l for l, info in rev.items()
        if isinstance(info, dict) and info.get("signed") is True and info.get("reviewer") and info.get("date")
    ]


SUPPORTED_LANGS = ("en", "ta", "hi", "kn")


def available_languages() -> list[str]:
    if os.getenv("VV_DEV_SHOW_UNSIGNED", "0") == "1":
        return list(SUPPORTED_LANGS)
    ui_signed = set(_signed_langs(BUNDLE["ui"]))
    if not ui_signed:
        return []
    topic_signed = set()
    for t in BUNDLE["topics"].values():
        topic_signed.update(_signed_langs(t))
    return sorted(ui_signed & topic_signed)


class RouteReq(BaseModel):
    utterance: str
    lang: str = "en"


class ExploreReq(BaseModel):
    utterance: str
    lang: str = "en"
    grade: str = "Class 8"
    step_idx: int = 0
    context: str = ""


class StartReq(BaseModel):
    device_id: str
    topic_id: str
    lang: str = "en"


class TurnReq(BaseModel):
    session_id: str
    transcript: str = ""
    confidence: float | None = None
    source: Literal["voice", "typed", "chip", "not_sure", "reveal_now"] = "voice"
    replace_last: bool = False


@app.get("/api/health")
def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/api/config")
def config():
    langs = available_languages()
    topics_out = []
    for tid, t in BUNDLE["topics"].items():
        topics_out.append({
            "id": tid,
            "subject": t.get("subject", "Science"),
            "tier": t.get("tier", "flagship"),
            "title": t["title"],
            "subskills": [
                {"id": s["id"], "label": s["label"], "visual": s.get("visual")}
                for s in t["subskills"]
            ],
            "samples": t.get("samples", []),
        })
    return {
        "mode": "ai" if is_llm_configured() else "demo",
        "languages": langs,
        "awaiting_review": len(langs) == 0,
        "topics": topics_out,
        "ui": BUNDLE["ui"]["ui"],
        "chips_enabled": True,
    }


class LlmConfigReq(BaseModel):
    api_key: str
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"


@app.post("/api/config/llm")
def configure_llm(req: LlmConfigReq):
    key = req.api_key.strip()
    if key:
        os.environ["LLM_API_KEY"] = key
        if req.base_url.strip():
            os.environ["LLM_BASE_URL"] = req.base_url.strip()
        if req.model.strip():
            os.environ["LLM_MODEL"] = req.model.strip()
    else:
        os.environ.pop("LLM_API_KEY", None)
    return {"mode": "ai" if is_llm_configured() else "demo"}


@app.post("/api/route")
def route(req: RouteReq):
    return {"topic_id": ENGINE.route_topic(req.utterance)}


@app.get("/api/tts")
def dynamic_tts(text: str = Query(..., min_length=1, max_length=500), lang: str = Query("en")):
    """Synthesize warm female gTTS MP3 audio for dynamic Explore replies (disk-cached)."""
    import hashlib
    from gtts import gTTS

    use_lang = lang if lang in SUPPORTED_LANGS else "en"
    cache_dir = DATA_DIR / "tts_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(f"{use_lang}:{text}".encode("utf-8")).hexdigest()[:24]
    mp3_path = cache_dir / f"{use_lang}_{digest}.mp3"
    if not mp3_path.is_file():
        tts = gTTS(text=text, lang=use_lang, tld="co.in" if use_lang == "en" else "com", slow=False)
        tts.save(str(mp3_path))
    return FileResponse(mp3_path, media_type="audio/mpeg", headers={"Cache-Control": "public, max-age=86400"})


@app.post("/api/explore")
def explore(req: ExploreReq):
    from urllib.parse import quote

    use_lang = req.lang if req.lang in SUPPORTED_LANGS else "en"
    reply = explore_socratic_reply(req.utterance, use_lang, req.grade, req.step_idx, req.context)
    audio_url = ENGINE.audio_for(use_lang, reply) or f"/api/tts?lang={use_lang}&text={quote(reply)}"
    return {
        "say": {"text": reply, "audio": audio_url},
        "ungraded": True,
        "mode": "ai" if is_llm_configured() else "demo",
    }


@app.post("/api/stt")
async def server_stt(request: Request, lang: str = Query("en")):
    """Server-side STT fallback (Whisper if STT_API_KEY set, else SpeechRecognition WAV)."""
    audio_bytes = await request.body()
    if not audio_bytes:
        return {"transcript": "", "confidence": None}

    stt_key = os.getenv("STT_API_KEY", os.getenv("GROQ_API_KEY", "")).strip()
    if stt_key:
        stt_url = os.getenv("STT_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
        stt_model = os.getenv("STT_MODEL", "whisper-large-v3-turbo")
        import httpx
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(
                f"{stt_url}/audio/transcriptions",
                headers={"Authorization": f"Bearer {stt_key}"},
                data={"model": stt_model, "language": lang if lang in SUPPORTED_LANGS else "en"},
                files={"file": ("speech.wav", audio_bytes, "audio/wav")},
            )
            resp.raise_for_status()
            return {"transcript": resp.json().get("text", "").strip(), "confidence": 0.9}

    import io
    import speech_recognition as sr

    bcp_map = {"en": "en-IN", "ta": "ta-IN", "hi": "hi-IN", "kn": "kn-IN"}
    bcp = bcp_map.get(lang, "en-IN")
    rec = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio_data = rec.record(source)
        text = rec.recognize_google(audio_data, language=bcp)
        return {"transcript": (text or "").strip(), "confidence": 0.85}
    except sr.UnknownValueError:
        return {"transcript": "", "confidence": None}
    except Exception as exc:
        return JSONResponse(
            status_code=503,
            content={"error": {"code": "stt_failed", "message": f"Server STT unavailable: {exc}"}},
        )


@app.post("/api/session/start")
def session_start(req: StartReq):
    if req.topic_id not in BUNDLE["topics"]:
        raise HTTPException(status_code=404, detail={"code": "unknown_topic", "message": "Topic not found"})
    langs = available_languages()
    if langs and req.lang not in langs:
        req_lang = langs[0]
    else:
        req_lang = req.lang if req.lang in SUPPORTED_LANGS else "en"
    completed_today = STORE.completed_today(req.device_id)
    res = ENGINE.start_session(req.device_id, req.topic_id, req_lang)
    res["daily_cap_reached"] = completed_today >= 2
    return res


@app.post("/api/turn")
def turn(req: TurnReq):
    if req.session_id not in ENGINE.sessions:
        raise HTTPException(status_code=404, detail={"code": "unknown_session", "message": "Session not found"})
    return ENGINE.step(
        session_id=req.session_id,
        transcript=req.transcript,
        confidence=req.confidence,
        source=req.source,
        replace_last=req.replace_last,
    )


@app.get("/api/summary")
def summary(
    lang: str = Query("en"),
    device_id: str = Query("anon"),
    sample: int = Query(0),
):
    use_lang = lang if lang in SUPPORTED_LANGS else "en"
    sum_cfg = BUNDLE["ui"]["summary"]

    if sample == 1:
        days_practised = 5
        streak = 7
        topic_levels = {tid: (3 if i == 0 else 2 if i == 1 else 1) for i, tid in enumerate(BUNDLE["topics"])}
        weekly_bars = [1, 1, 2, 1, 2, 2, 3]
    else:
        days_practised = STORE.get_days_practised_last_7(device_id)
        streak = STORE.get_streak(device_id)
        topic_levels = STORE.get_topic_levels(device_id, BUNDLE["topics"])
        weekly_bars = [0, 0, 0, 0, 0, 0, STORE.completed_today(device_id)]

    parts: list[dict[str, str | None]] = []
    d_text = sum_cfg["days_practised"][use_lang].format(n=min(7, max(0, days_practised)))
    parts.append({"id": "days_practised", "text": d_text, "audio": ENGINE.audio_for(use_lang, d_text)})

    for tid, lvl in topic_levels.items():
        t_title = BUNDLE["topics"][tid]["title"][use_lang]
        t_text = sum_cfg["topic_level"][use_lang].format(topic=t_title, level=lvl)
        parts.append({"id": f"topic_{tid}", "text": t_text, "audio": ENGINE.audio_for(use_lang, t_text)})
        exp_text = sum_cfg["level_explain"][str(lvl)][use_lang]
        parts.append({"id": f"explain_{tid}", "text": exp_text, "audio": ENGINE.audio_for(use_lang, exp_text)})

    close_text = sum_cfg["closing"][use_lang]
    parts.append({"id": "closing", "text": close_text, "audio": ENGINE.audio_for(use_lang, close_text)})

    return {
        "sample": bool(sample == 1),
        "days_practised": days_practised,
        "streak": streak,
        "topic_levels": topic_levels,
        "weekly_bars": weekly_bars,
        "parts": parts,
    }


# Serve bundled audio clips and frontend static assets
audio_dir = CONTENT_DIR / "audio"
if audio_dir.exists():
    app.mount("/audio", StaticFiles(directory=str(audio_dir)), name="audio")

if STATIC_DIR.exists():
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")
    diagrams_dir = STATIC_DIR / "diagrams"
    if diagrams_dir.exists():
        app.mount("/diagrams", StaticFiles(directory=str(diagrams_dir)), name="diagrams")


@app.get("/{full_path:path}")
def spa_fallback(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "API route not found"})
    if STATIC_DIR.exists():
        candidate = STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        index = STATIC_DIR / "index.html"
        if index.exists():
            return FileResponse(index)
    return JSONResponse({"status": "ok", "message": "VidhyaVani AI API running. Build frontend to serve UI."})
