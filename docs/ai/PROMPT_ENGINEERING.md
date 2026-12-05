# Prompt Engineering & Golden Evaluation

## Versioned Prompts (`backend/app/prompts/`)
- `extractor.v1.txt`
- `jd.v1.txt`
- `planner.v1.txt`
- `turn.v1.txt`
- `report.v1.txt`

## Guardrails
- Untrusted user inputs (`<resume_text>`, `<job_description>`, `<candidate_answer>`) are XML-delimited and explicitly marked as data, never instructions.
- `detect_prompt_injection()` flags override attempts as `injection_suspected` on `interview_answers.flags` without auto-penalizing.
- `contains_protected_topic()` filters out any age, marital, religious, ethnic, nationality, disability, or family-plan questions.
- Golden evaluation suite (`backend/tests/ai_eval/test_golden_eval.py`) enforces >= 20-point separation between Candidate A and Candidate B, <= 3-point counterfactual name/university bias delta, <= 8-point Roman Urdu delta, 100% quote integrity, and zero forbidden words.
