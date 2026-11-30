"""Fail-closed, negation-aware, code-mixed matcher for VidhyaVani AI."""

from __future__ import annotations

import itertools
import re
import unicodedata
from typing import Any

from rapidfuzz import fuzz

NEG_WORDS = frozenset({
    "not", "no", "never", "dont", "doesnt", "didnt", "isnt", "wasnt",
    "werent", "arent", "cant", "couldnt", "wouldnt", "shouldnt", "wont",
    "neither", "nor", "none", "nothing", "without", "hardly", "zero",
    "नहीं", "नही", "मत", "ना", "nahi", "nahin", "nhi", "mat",
    "இல்லை", "இல்ல", "முடியாது", "வேண்டாம்", "அல்ல", "கூடாது",
    "illa", "illai", "mudiyaadhu", "mudiyadhu", "vendaam",
    "ಇಲ್ಲ", "ಅಲ್ಲ", "ಬೇಡ", "ಆಗಲ್ಲ", "ಸಾಧ್ಯವಿಲ್ಲ", "illa", "alla", "beda", "aagalla",
})

# Colloquial & formal Tamil / Kannada negative verb suffixes
NEG_SUFFIXES = ("ாது", "வில்லை", "யல", "ரல", "மாட்ட", "ಇಲ್ಲ", "ಅಲ್ಲ", "ಆಗಲ್ಲ")

SELF_CORRECTION_MARKERS = (
    "no wait", "i mean", "illa illa", "nahi nahi", "illa beda",
    "wait", "actually", "sorry",
)

FILLERS = frozenset({
    "um", "uh", "uhh", "hmm", "hm", "er", "ah", "like",
    "matlab", "yani", "வந்து", "அதாவது", "அப்பறம்", "vandhu", "adhaavadhu",
    "ಅಂದ್ರೆ", "ಆಮೇಲೆ", "andre",
})

# Tamil vowel-length folding: long -> short for ASR variance
TAMIL_FOLD_MAP = str.maketrans({
    "ே": "ெ",
    "ோ": "ொ",
    "ூ": "ு",
    "ீ": "ி",
    "ா": "ா",
})


def fold_tamil(text: str) -> str:
    """Fold long Tamil vowel signs to short equivalents for ASR tolerance."""
    return text.translate(TAMIL_FOLD_MAP)


def norm(text: str | None) -> str:
    """Normalize text: NFC, lowercase, strip apostrophes/punctuation, keep Indic scripts."""
    t = unicodedata.normalize("NFC", (text or "").lower())
    t = t.replace("’", "'").replace("'", "")
    t = re.sub(r"[^\w\s\u0900-\u097F\u0B80-\u0BFF\u0C80-\u0CFF]", " ", t)
    t = fold_tamil(t)
    return re.sub(r"\s+", " ", t).strip()


def _apply_self_correction(raw_norm: str) -> str:
    """Keep only the segment after the rightmost whole-token self-correction marker.

    A trailing marker (e.g. 'parallel actually') keeps the earlier words.
    """
    best_end = -1
    padded = f" {raw_norm} "
    for marker in SELF_CORRECTION_MARKERS:
        pat = re.compile(rf"(?<!\S){re.escape(marker)}(?!\S)")
        for m in pat.finditer(raw_norm):
            after = raw_norm[m.end():].strip()
            if after and m.end() > best_end:
                best_end = m.end()
    if best_end != -1:
        return raw_norm[best_end:].strip()
    # If a marker appeared only at the very end with nothing after it, strip the trailing marker
    for marker in SELF_CORRECTION_MARKERS:
        if padded.endswith(f" {marker} "):
            return raw_norm[: len(raw_norm) - len(marker)].strip()
    return raw_norm


def tokens(text: str | None) -> list[str]:
    """Normalize, apply self-correction, remove fillers, and collapse consecutive stutters."""
    t = norm(text)
    if not t:
        return []
    t = _apply_self_correction(t)
    if not t:
        return []
    raw_toks = [w for w in t.split() if w not in FILLERS]
    collapsed: list[str] = []
    for w in raw_toks:
        if not collapsed or collapsed[-1] != w:
            collapsed.append(w)
    return collapsed


def is_neg(word: str) -> bool:
    """Return True if word is a negator or carries a Tamil negative verb suffix."""
    if word in NEG_WORDS:
        return True
    if len(word) >= 4 and word.endswith(NEG_SUFFIXES):
        return True
    return False


def _has_tamil(text: str) -> bool:
    return any("\u0B80" <= ch <= "\u0BFF" for ch in text)


def _token_matches_alt(tok: str, alt_tok: str, fuzzy: set[str]) -> bool:
    if tok == alt_tok:
        return True
    # Prefix matching for Tamil agglutinative forms (>= 3 code points)
    if _has_tamil(alt_tok) and len(alt_tok) >= 3 and tok.startswith(alt_tok):
        return True
    # Whitelist fuzzy matching only for Latin keywords >= 6 chars
    if (
        not _has_tamil(alt_tok)
        and alt_tok in fuzzy
        and len(alt_tok) >= 6
        and len(tok) >= 6
        and tok.isascii()
        and alt_tok.isascii()
        and fuzz.ratio(alt_tok, tok) >= 85
    ):
        return True
    return False


def positions(toks: list[str], alts: list[str], fuzzy: set[str]) -> list[tuple[int, int]]:
    """Find all (start_idx, end_idx) spans where any alternative matches in toks."""
    out: list[tuple[int, int]] = []
    for alt in alts:
        a = norm(alt).split()
        if not a:
            continue
        n = len(a)
        for i in range(len(toks) - n + 1):
            seg = toks[i : i + n]
            if all(_token_matches_alt(seg[k], a[k], fuzzy) for k in range(n)):
                out.append((i, i + n - 1))
    return out


def find_pattern(toks: list[str], pat: dict[str, Any], fuzzy: set[str]) -> tuple[int, int] | None:
    """Match either a {phrase: [...]} or {all: [[alts], ...], window: N} pattern."""
    if "phrase" in pat:
        phrase_str = " ".join(str(x) for x in pat["phrase"])
        spans = positions(toks, [phrase_str], fuzzy)
        return spans[0] if spans else None
    groups = [positions(toks, g, fuzzy) for g in pat["all"]]
    if not all(groups):
        return None
    window = pat.get("window", 6)
    best: tuple[int, int] | None = None
    for combo in itertools.product(*groups):
        lo = min(c[0] for c in combo)
        hi = max(c[1] for c in combo)
        if hi - lo <= window and (best is None or (hi - lo) < (best[1] - best[0])):
            best = (lo, hi)
    return best


def negated(toks: list[str], span: tuple[int, int]) -> bool:
    """Return True if any negator appears within ±3 tokens of span."""
    lo = max(0, span[0] - 3)
    hi = min(len(toks), span[1] + 4)
    return any(is_neg(w) for w in toks[lo:hi])


def _match_pattern_list(
    toks: list[str],
    patterns: list[dict[str, Any]],
    fuzzy: set[str],
) -> tuple[bool, bool]:
    """Return (positive_hit, negated_hit) across a list of patterns.

    Patterns with `neg: true` are satisfied *only* when a negator IS in scope.
    Normal patterns are satisfied when no negator is in scope.
    """
    pos_hit = False
    neg_hit = False
    for pat in patterns:
        sp = find_pattern(toks, pat, fuzzy)
        if sp is None:
            continue
        has_neg = negated(toks, sp)
        if pat.get("neg"):
            if has_neg:
                pos_hit = True
            else:
                neg_hit = True
        else:
            if has_neg:
                neg_hit = True
            else:
                pos_hit = True
    return pos_hit, neg_hit


def classify(text: str | None, probe: dict[str, Any]) -> tuple[str, str | None]:
    """Classify a student utterance against a probe dict.

    Returns (verdict, misconception_id) where verdict is one of:
    'noise', 'correct', 'misconception', 'partial', 'unclear'.
    """
    toks = tokens(text)
    if not toks:
        return "noise", None

    fz = {norm(x) for x in probe.get("fuzzy_terms", [])}

    # Check misconceptions first
    mis_hits: list[str] = []
    for m in probe.get("misconceptions", []):
        m_pos, _ = _match_pattern_list(toks, m.get("patterns", []), fz)
        if m_pos:
            mis_hits.append(m["id"])

    # Check correct patterns
    ok, okn = _match_pattern_list(toks, probe.get("correct", []), fz)

    # Short answers (<= 3 tokens): patterns checked first; consult `exact` only if patterns didn't match
    if len(toks) <= 3 and not ok and not okn:
        exact_set = {norm(x) for x in probe.get("exact", []) if norm(x)}
        core = [w for w in toks if not is_neg(w)]
        has_neg = len(core) < len(toks)
        core_str = " ".join(core)
        exact_hit = False
        if core_str and core_str in exact_set:
            exact_hit = True
        elif len(core) == 1:
            w = core[0]
            for ex in exact_set:
                if _token_matches_alt(w, ex, fz):
                    exact_hit = True
                    break
        if exact_hit:
            if has_neg:
                okn = True
            else:
                ok = True

    if mis_hits and ok:
        return "partial", None
    if mis_hits:
        return "misconception", mis_hits[0]
    if ok and okn:
        return "partial", None
    if ok:
        return "correct", None
    if okn:
        return "partial", None
    return "unclear", None


def can_llm_upgrade(text: str | None, probe: dict[str, Any], llm_verdict: str) -> bool:
    """Subordinate LLM veto: allow upgrade to 'correct' ONLY if rules found no misconception and no negation."""
    if llm_verdict != "correct":
        return False
    toks = tokens(text)
    if not toks:
        return False
    fz = {norm(x) for x in probe.get("fuzzy_terms", [])}
    for m in probe.get("misconceptions", []):
        m_pos, _ = _match_pattern_list(toks, m.get("patterns", []), fz)
        if m_pos:
            return False
    # Any negator anywhere in short text or in matched correct span vetoes upgrade
    if any(is_neg(w) for w in toks):
        return False
    return True
