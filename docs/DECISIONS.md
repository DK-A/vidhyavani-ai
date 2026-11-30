# Architectural & Implementation Decisions

1. **No `reference/` directory present in workspace:** Implemented `backend/matcher.py`, `backend/content.py`, `scripts/check_content.py`, `scripts/no_fakes.sh`, `content/ui.yaml`, `content/topics/circuits.yaml`, and `tests/` directly from Master Spec v6 (`03_AGENT_IMPLEMENTATION_PLAN.md`).
2. **UI deferred to last:** Per user instruction, backend, content, tests, voice hooks/audio pipeline, and Docker config are built first; UI screens and styling will be built after the user provides the UI design spec.
3. **Quick Reveal ("Show Answer") support:** Added an explicit `reveal_now` / `show_answer` action alongside `not_sure` so a student in a rush is never trapped, while capping mastery at `max(L, 2)` (never Level 3/4/5) to preserve mastery integrity.
4. **Explore Mode (optional keyed daily doubt):** Kept isolated from graded mastery (0 mastery points, 0 DB persistence) and only active as an ungraded exploration helper when `LLM_API_KEY` is configured (or 4-step generic inquiry fallback when keyless).
