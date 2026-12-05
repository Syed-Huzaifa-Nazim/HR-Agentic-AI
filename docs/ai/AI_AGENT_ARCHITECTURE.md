# AI Agent Architecture

## Components
1. **Profile Extractor (`agents/profile_extractor.py`)**: One-time extraction of structured skills, experience, projects, education, and up to 15 ranked claims. Python computes `years_experience` and employment gaps (`>= 6 months`).
2. **Redactor (`agents/redactor.py`)**: Removes name, email, phone, pronouns, institution names, and replaces employers with `Company A/B/...` before evaluation calls.
3. **JD Analyzer (`agents/jd_agent.py`)**: Normalizes competency weights to `1.0` and computes candidate skill gaps.
4. **Interview Planner (`agents/planner.py`)**: Enforces 4–8 assessment areas, warm-up first, top-3 claims covered, biggest JD gap covered, protected-topic filtering, and turn caps.
5. **Interviewer-Evaluator (`agents/interviewer_evaluator.py`)**: Single merged LLM call per turn; validates rubric quotes exist verbatim in the answer, flags `injection_suspected`, and filters protected topics.
6. **Claim Verification Engine (`agents/claim_engine.py`)**: Pure Python deterministic rules:
   - `VERIFIED` requires verified substring quote + `>= 2` distinct signals + non-vague answer + Jaccard overlap with resume statement `< 0.8`.
   - `CONTRADICTION` requires verified resume & answer quotes + explanation + `clarification_count >= 1`; otherwise keeps `WEAK` and sets `needs_clarification=true`.
7. **Interview Controller (`agents/controller.py`)**: Deterministic finite-state machine governing `WARMUP`, `TOPIC`, `FOLLOW_UP`, `CLARIFY`, `NEXT_TOPIC`, `WRAP_UP`.
8. **Report Generator (`agents/reporter.py`)**: Deterministic Python competency scoring (`25 * weighted mean` of 0–4 answers), confidence bands (`low < 2`, `medium 2–3`, `high >= 4`), and verified narrative citations.
