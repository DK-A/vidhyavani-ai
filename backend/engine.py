"""Deterministic Socratic Tutor Engine for VidhyaVani AI."""

from __future__ import annotations

import pickle
import uuid
from dataclasses import dataclass, field
from typing import Any

from backend.content import clip_key
from backend.llm import judge_unclear_answer
from backend.matcher import can_llm_upgrade, classify, norm
from backend.store import Store

THINKING_MARKERS = ("why", "what if", "how come", "ஏன்", "என்ன ஆகும்", "kyun", "kya hoga")


def assert_valid_line(text: str, require_question: bool = True) -> None:
    """Enforce <= 25 words and (optionally) exactly 1 '?'."""
    words = text.strip().split()
    if len(words) > 25:
        raise ValueError(f"Line exceeds 25 words ({len(words)}): {text!r}")
    if require_question and (text.count("?") + text.count("？")) != 1:
        raise ValueError(f"Question must have exactly 1 '?': {text!r}")


@dataclass
class Session:
    session_id: str
    device_id: str
    topic_id: str
    lang: str
    sprint_id: int
    phase: str = "DIAGNOSE"  # DIAGNOSE | TEACH | TRANSFER | WRAP | DONE
    sub_i: int = 0
    hints: int = 0
    clarifies: int = 0
    pending: dict[str, Any] | None = None
    misconceptions_seen: set[str] = field(default_factory=set)
    levels: dict[str, int] = field(default_factory=dict)
    thinking_points: int = 0
    hints_used_total: int = 0
    wrap_tries: int = 0
    wrap_full: bool = False
    history: list[bytes] = field(default_factory=list)


class TutorEngine:
    def __init__(self, bundle: dict[str, Any], store: Store):
        self.ui = bundle["ui"]["ui"]
        self.topics = bundle["topics"]
        self.manifest = bundle["manifest"]
        self.store = store
        self.sessions: dict[str, Session] = {}

    def audio_for(self, lang: str, text: str) -> str | None:
        k = clip_key(lang, text)
        if k in self.manifest:
            return f"/audio/{self.manifest[k]['path']}"
        return None

    def say_obj(self, lang: str, text: str) -> dict[str, Any]:
        return {"text": text, "audio": self.audio_for(lang, text)}

    def feedback_obj(self, lang: str, kind: str) -> dict[str, Any]:
        txt = self.ui["feedback"][kind][lang]
        return {"kind": kind, "text": txt, "audio": self.audio_for(lang, txt)}

    def route_topic(self, utterance: str) -> str | None:
        t = norm(utterance)
        if not t:
            return None
        for tid, topic in self.topics.items():
            for kw in topic.get("route_keywords", []):
                if norm(kw) in t:
                    return tid
        return None

    def start_session(self, device_id: str, topic_id: str, lang: str) -> dict[str, Any]:
        topic = self.topics[topic_id]
        sub_ids = [s["id"] for s in topic["subskills"]]
        levels = self.store.get_levels(device_id, topic_id, sub_ids)
        sprint_id = self.store.record_sprint_start(device_id, topic_id)
        sid = str(uuid.uuid4())
        sess = Session(
            session_id=sid,
            device_id=device_id,
            topic_id=topic_id,
            lang=lang,
            sprint_id=sprint_id,
            levels=levels,
        )
        self.sessions[sid] = sess
        q_text = topic["diagnostic"][0]["q"][lang]
        return {
            "session_id": sid,
            "phase": sess.phase,
            "say": self.say_obj(lang, q_text),
            "map": dict(sess.levels),
            "visual": topic["subskills"][0].get("visual"),
        }

    def _snapshot(self, sess: Session) -> bytes:
        hist = sess.history
        sess.history = []
        data = pickle.dumps(sess)
        sess.history = hist
        return data

    def _restore(self, sess: Session) -> None:
        if not sess.history:
            return
        prev: Session = pickle.loads(sess.history.pop())
        prev.history = sess.history
        self.sessions[sess.session_id] = prev
        # Sync restored levels back to SQLite
        for sub_id, lvl in prev.levels.items():
            self.store.set_level(prev.device_id, prev.topic_id, sub_id, lvl)

    def _set_level(self, sess: Session, sub_id: str, new_level: int) -> dict[str, Any] | None:
        old = sess.levels.get(sub_id, 0)
        new_level = max(0, min(5, new_level))
        if new_level != old:
            sess.levels[sub_id] = new_level
            self.store.set_level(sess.device_id, sess.topic_id, sub_id, new_level)
            return {"sub": sub_id, "from": old, "to": new_level}
        return None

    def _active_probe(self, sess: Session) -> tuple[dict[str, Any], str]:
        topic = self.topics[sess.topic_id]
        if sess.pending:
            return sess.pending["counter"], topic["subskills"][sess.sub_i]["id"]
        if sess.phase == "DIAGNOSE":
            d = topic["diagnostic"][sess.sub_i]
            return d, d["sub_id"]
        if sess.phase == "TEACH":
            sub = topic["subskills"][sess.sub_i]
            return sub["teach"], sub["id"]
        if sess.phase == "TRANSFER":
            sub = topic["subskills"][sess.sub_i]
            return sub["transfer"], sub["id"]
        return topic["wrap"], "wrap"

    def _advance_teach_or_transfer(self, sess: Session) -> None:
        topic = self.topics[sess.topic_id]
        subs = topic["subskills"]
        sess.hints = 0
        sess.clarifies = 0
        sess.pending = None

        if sess.phase == "DIAGNOSE":
            sess.sub_i += 1
            if sess.sub_i >= len(topic["diagnostic"]):
                # Enter TEACH for first sub-skill below level 4, else TRANSFER
                idx = next((i for i, s in enumerate(subs) if sess.levels.get(s["id"], 0) < 4), None)
                if idx is not None:
                    sess.phase = "TEACH"
                    sess.sub_i = idx
                else:
                    sess.phase = "TRANSFER"
                    sess.sub_i = 0
            return

        if sess.phase == "TEACH":
            # Next sub-skill below level 4
            idx = next(
                (i for i in range(sess.sub_i + 1, len(subs)) if sess.levels.get(subs[i]["id"], 0) < 4),
                None,
            )
            if idx is not None:
                sess.sub_i = idx
            else:
                sess.phase = "TRANSFER"
                sess.sub_i = 0
            return

        if sess.phase == "TRANSFER":
            sess.sub_i += 1
            if sess.sub_i >= len(subs):
                sess.phase = "WRAP"
                sess.sub_i = 0
            return

    def _current_question_and_visual(self, sess: Session) -> tuple[str | None, str | None]:
        topic = self.topics[sess.topic_id]
        lang = sess.lang
        if sess.pending:
            vis = topic["subskills"][sess.sub_i].get("visual")
            return sess.pending["counter"]["q"][lang], vis
        if sess.phase == "DIAGNOSE":
            d = topic["diagnostic"][sess.sub_i]
            vis = next((s.get("visual") for s in topic["subskills"] if s["id"] == d["sub_id"]), None)
            return d["q"][lang], vis
        if sess.phase == "TEACH":
            sub = topic["subskills"][sess.sub_i]
            return sub["teach"]["q"][lang], sub.get("visual")
        if sess.phase == "TRANSFER":
            sub = topic["subskills"][sess.sub_i]
            return sub["transfer"]["q"][lang], sub.get("visual")
        if sess.phase == "WRAP":
            return topic["wrap"]["q"][lang], None
        return self.ui["done_message"][lang], None

    def _grade_wrap(self, text: str, wrap: dict[str, Any]) -> bool:
        t = norm(text)
        hits = 0
        for group in wrap.get("must_include", []):
            if any(norm(kw) in t for kw in group):
                hits += 1
        return hits >= 2

    def step(
        self,
        session_id: str,
        transcript: str,
        confidence: float | None = None,
        source: str = "voice",
        replace_last: bool = False,
    ) -> dict[str, Any]:
        sess = self.sessions[session_id]
        if replace_last:
            self._restore(sess)
            sess = self.sessions[session_id]

        # Keep last 1 snapshot for replace_last
        sess.history = [self._snapshot(sess)]
        lang = sess.lang
        topic = self.topics[sess.topic_id]

        if sess.phase == "DONE":
            msg = self.ui["done_message"][lang]
            return {
                "say": self.say_obj(lang, msg),
                "feedback": self.feedback_obj(lang, "right"),
                "verdict": "done",
                "phase": "DONE",
                "hint_level": 0,
                "map": dict(sess.levels),
                "level_up": None,
                "thinking_points": sess.thinking_points,
                "completed": True,
                "visual": None,
                "source": source,
            }

        # Row 12: Noise / low-confidence gate (0 or None = unknown, not low)
        if source not in {"not_sure", "reveal_now"}:
            if (confidence is not None and 0 < confidence < 0.35) or not norm(transcript):
                q_text, vis = self._current_question_and_visual(sess)
                return {
                    "say": self.say_obj(lang, q_text) if q_text else None,
                    "feedback": {
                        "kind": "say_again",
                        "text": self.ui["say_again"][lang],
                        "audio": self.audio_for(lang, self.ui["say_again"][lang]),
                    },
                    "verdict": "noise",
                    "phase": sess.phase,
                    "hint_level": sess.hints,
                    "map": dict(sess.levels),
                    "level_up": None,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": vis,
                    "source": source,
                }

        # Thinking points (engagement signal only, never affects mastery)
        low_txt = norm(transcript)
        if source not in {"not_sure", "reveal_now"} and any(m in low_txt for m in THINKING_MARKERS):
            sess.thinking_points += 1

        # WRAP phase (never modifies mastery — row 15)
        if sess.phase == "WRAP":
            ok = False if source in {"not_sure", "reveal_now"} else self._grade_wrap(transcript, topic["wrap"])
            if not ok and sess.wrap_tries == 0 and source != "reveal_now":
                sess.wrap_tries += 1
                nudge = topic["wrap"]["nudge"][lang]
                return {
                    "say": self.say_obj(lang, nudge),
                    "feedback": self.feedback_obj(lang, "clarify"),
                    "verdict": "partial",
                    "phase": "WRAP",
                    "hint_level": 0,
                    "map": dict(sess.levels),
                    "level_up": None,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": None,
                    "source": source,
                }
            sess.wrap_full = ok
            sess.phase = "DONE"
            self.store.record_sprint_done(sess.sprint_id, sess.wrap_full, sess.hints_used_total, sess.thinking_points)
            self.store.schedule_reviews(sess.device_id, sess.topic_id, sess.levels)
            done_txt = self.ui["done_message"][lang]
            return {
                "say": self.say_obj(lang, done_txt),
                "feedback": self.feedback_obj(lang, "right" if ok else "moving_on"),
                "verdict": "correct" if ok else "partial",
                "phase": "DONE",
                "hint_level": 0,
                "map": dict(sess.levels),
                "level_up": None,
                "thinking_points": sess.thinking_points,
                "completed": True,
                "visual": None,
                "source": source,
            }

        probe, sub_id = self._active_probe(sess)

        # Quick Reveal ("Show Answer") for students in a rush: shows reveal, caps at level 2
        if source == "reveal_now":
            if sess.phase == "TEACH":
                sub = topic["subskills"][sess.sub_i]
                reveal_txt = sub["teach"]["hints"]["reveal"][lang]
                lvl_up = self._set_level(sess, sub_id, max(sess.levels.get(sub_id, 0), 2))
                self._advance_teach_or_transfer(sess)
                next_q, vis = self._current_question_and_visual(sess)
                return {
                    "say": self.say_obj(lang, next_q) if next_q else None,
                    "feedback": {"kind": "hint", "text": reveal_txt, "audio": self.audio_for(lang, reveal_txt)},
                    "verdict": "reveal",
                    "phase": sess.phase,
                    "hint_level": 4,
                    "map": dict(sess.levels),
                    "level_up": lvl_up,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": vis,
                    "source": source,
                }
            source = "not_sure"

        if source == "not_sure":
            verdict, mid = "unclear", None
        else:
            verdict, mid = classify(transcript, probe)
            if verdict == "noise":
                q_text, vis = self._current_question_and_visual(sess)
                return {
                    "say": self.say_obj(lang, q_text) if q_text else None,
                    "feedback": {
                        "kind": "say_again",
                        "text": self.ui["say_again"][lang],
                        "audio": self.audio_for(lang, self.ui["say_again"][lang]),
                    },
                    "verdict": "noise",
                    "phase": sess.phase,
                    "hint_level": sess.hints,
                    "map": dict(sess.levels),
                    "level_up": None,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": vis,
                    "source": source,
                }
            if verdict in {"unclear", "partial"}:
                allowed = [m["id"] for m in probe.get("misconceptions", [])]
                llm_res = judge_unclear_answer(transcript, probe["q"][lang], allowed)
                if llm_res:
                    lv, lmid = llm_res
                    if lv == "correct" and can_llm_upgrade(transcript, probe, lv):
                        verdict, mid = "correct", None
                    elif lv == "misconception" and lmid:
                        verdict, mid = "misconception", lmid

        lvl_up = None
        fb_kind = "right"

        # Pending counter-question resolution (row 10)
        if sess.pending:
            sess.pending = None
            if verdict == "correct" and sess.phase == "TEACH":
                sess.hints = max(sess.hints, 1)
                sess.hints_used_total += 1
                nudge = topic["subskills"][sess.sub_i]["teach"]["hints"]["nudge"][lang]
                vis = topic["subskills"][sess.sub_i].get("visual")
                return {
                    "say": self.say_obj(lang, nudge),
                    "feedback": self.feedback_obj(lang, "right"),
                    "verdict": "correct",
                    "phase": sess.phase,
                    "hint_level": sess.hints,
                    "map": dict(sess.levels),
                    "level_up": None,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": vis,
                    "source": source,
                }
            # In TRANSFER or if counter wasn't answered cleanly, advance without level change (row 14)
            if sess.phase == "TRANSFER":
                self._advance_teach_or_transfer(sess)
                fb_kind = "moving_on"
                q_text, vis = self._current_question_and_visual(sess)
                return {
                    "say": self.say_obj(lang, q_text) if q_text else None,
                    "feedback": self.feedback_obj(lang, fb_kind),
                    "verdict": verdict,
                    "phase": sess.phase,
                    "hint_level": 0,
                    "map": dict(sess.levels),
                    "level_up": None,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": vis,
                    "source": source,
                }
            # In TEACH if counter unclear, fall through to hint ladder below

        # DIAGNOSE transitions (rows 2, 3, 4)
        if sess.phase == "DIAGNOSE":
            cur = sess.levels.get(sub_id, 0)
            if verdict == "correct":
                lvl_up = self._set_level(sess, sub_id, max(cur, 4))
                fb_kind = "right"
            elif verdict == "misconception":
                lvl_up = self._set_level(sess, sub_id, min(max(cur, 1), 2))
                if mid:
                    sess.misconceptions_seen.add(mid)
                fb_kind = "think"
            else:
                lvl_up = self._set_level(sess, sub_id, max(cur, 1))
                fb_kind = "think"
            self._advance_teach_or_transfer(sess)
            q_text, vis = self._current_question_and_visual(sess)
            return {
                "say": self.say_obj(lang, q_text) if q_text else None,
                "feedback": self.feedback_obj(lang, fb_kind),
                "verdict": verdict,
                "phase": sess.phase,
                "hint_level": 0,
                "map": dict(sess.levels),
                "level_up": lvl_up,
                "thinking_points": sess.thinking_points,
                "completed": False,
                "visual": vis,
                "source": source,
            }

        # TEACH transitions (rows 5–11)
        if sess.phase == "TEACH":
            cur = sess.levels.get(sub_id, 0)
            sub = topic["subskills"][sess.sub_i]
            if verdict == "correct":
                if sess.hints == 0:
                    target = max(cur, 4)
                elif sess.hints <= 3:
                    target = max(cur, 3)
                else:
                    target = max(cur, 2)
                lvl_up = self._set_level(sess, sub_id, target)
                self._advance_teach_or_transfer(sess)
                q_text, vis = self._current_question_and_visual(sess)
                return {
                    "say": self.say_obj(lang, q_text) if q_text else None,
                    "feedback": self.feedback_obj(lang, "right"),
                    "verdict": "correct",
                    "phase": sess.phase,
                    "hint_level": 0,
                    "map": dict(sess.levels),
                    "level_up": lvl_up,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": vis,
                    "source": source,
                }

            if verdict == "misconception" and mid:
                if mid not in sess.misconceptions_seen:
                    sess.misconceptions_seen.add(mid)
                    lvl_up = self._set_level(sess, sub_id, min(cur, 2))
                m_obj = next(m for m in probe["misconceptions"] if m["id"] == mid)
                sess.pending = {"mid": mid, "counter": m_obj["counter"]}
                q_text, vis = self._current_question_and_visual(sess)
                return {
                    "say": self.say_obj(lang, q_text) if q_text else None,
                    "feedback": self.feedback_obj(lang, "think"),
                    "verdict": f"misconception:{mid}",
                    "phase": sess.phase,
                    "hint_level": sess.hints,
                    "map": dict(sess.levels),
                    "level_up": lvl_up,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": vis,
                    "source": source,
                }

            if verdict == "partial" and sess.clarifies < 2:
                sess.clarifies += 1
                clarify_txt = self.ui["clarify"][lang]
                return {
                    "say": self.say_obj(lang, clarify_txt),
                    "feedback": self.feedback_obj(lang, "clarify"),
                    "verdict": "partial",
                    "phase": sess.phase,
                    "hint_level": sess.hints,
                    "map": dict(sess.levels),
                    "level_up": None,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": sub.get("visual"),
                    "source": source,
                }

            # Unclear or clarifies exhausted -> hint ladder (1..4)
            if sess.hints >= 4:
                # Reveal already shown and no correct restate -> row 8: no change, advance
                self._advance_teach_or_transfer(sess)
                q_text, vis = self._current_question_and_visual(sess)
                return {
                    "say": self.say_obj(lang, q_text) if q_text else None,
                    "feedback": self.feedback_obj(lang, "moving_on"),
                    "verdict": verdict,
                    "phase": sess.phase,
                    "hint_level": 0,
                    "map": dict(sess.levels),
                    "level_up": None,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": vis,
                    "source": source,
                }

            sess.hints += 1
            sess.hints_used_total += 1
            order = ["nudge", "analogy", "contrast", "reveal"]
            hint_txt = sub["teach"]["hints"][order[sess.hints - 1]][lang]
            return {
                "say": self.say_obj(lang, hint_txt),
                "feedback": self.feedback_obj(lang, "hint"),
                "verdict": verdict,
                "phase": sess.phase,
                "hint_level": sess.hints,
                "map": dict(sess.levels),
                "level_up": None,
                "thinking_points": sess.thinking_points,
                "completed": False,
                "visual": sub.get("visual"),
                "source": source,
            }

        # TRANSFER transitions (rows 13, 14)
        if sess.phase == "TRANSFER":
            if verdict == "correct":
                lvl_up = self._set_level(sess, sub_id, 5)
                self._advance_teach_or_transfer(sess)
                q_text, vis = self._current_question_and_visual(sess)
                return {
                    "say": self.say_obj(lang, q_text) if q_text else None,
                    "feedback": self.feedback_obj(lang, "right"),
                    "verdict": "correct",
                    "phase": sess.phase,
                    "hint_level": 0,
                    "map": dict(sess.levels),
                    "level_up": lvl_up,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": vis,
                    "source": source,
                }
            if verdict == "misconception" and mid:
                m_obj = next(m for m in probe["misconceptions"] if m["id"] == mid)
                sess.pending = {"mid": mid, "counter": m_obj["counter"]}
                q_text, vis = self._current_question_and_visual(sess)
                return {
                    "say": self.say_obj(lang, q_text) if q_text else None,
                    "feedback": self.feedback_obj(lang, "think"),
                    "verdict": f"misconception:{mid}",
                    "phase": sess.phase,
                    "hint_level": 0,
                    "map": dict(sess.levels),
                    "level_up": None,
                    "thinking_points": sess.thinking_points,
                    "completed": False,
                    "visual": vis,
                    "source": source,
                }
            self._advance_teach_or_transfer(sess)
            q_text, vis = self._current_question_and_visual(sess)
            return {
                "say": self.say_obj(lang, q_text) if q_text else None,
                "feedback": self.feedback_obj(lang, "moving_on"),
                "verdict": verdict,
                "phase": sess.phase,
                "hint_level": 0,
                "map": dict(sess.levels),
                "level_up": None,
                "thinking_points": sess.thinking_points,
                "completed": False,
                "visual": vis,
                "source": source,
            }

        return {}
