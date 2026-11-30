# Attribution & Open-Source Notices

## Jane Street `agent_skills` (`socratic-tutor`)
The Socratic pedagogy loop in VidhyaVani AI (Diagnostic → Mastery Map → Question-Driven Teaching → Spaced Review) is adapted in spirit from Jane Street's open-source `socratic-tutor` skill (`janestreet/agent_skills`), licensed under the MIT License:

> MIT License — Copyright (c) Jane Street
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, subject to the standard MIT copyright and permission notice.

VidhyaVani AI implements its own deterministic Python state machine (`backend/engine.py`), fail-closed negation-aware matcher (`backend/matcher.py`), and India-specific Misconception Bank (`content/topics/*.yaml`).

## Fonts & Icons
- Self-hosted Noto Sans / Noto Sans Tamil subsets (SIL Open Font License 1.1).

## Audio Generation
- Dev-time clip generation script (`scripts/gen_audio.py`) uses `gTTS` (MIT License) as a dev-time helper only; pre-generated `.mp3` clips are bundled in `content/audio/` so runtime playback requires no external TTS dependency or internet.
