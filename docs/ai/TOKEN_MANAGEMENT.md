# Token Management

## Optimizations
- **Parse Once:** Full resume text (capped at 6,000 tokens section-aware) is sent to an LLM exactly once.
- **JD Hash Cache:** Job descriptions are SHA-256 hashed; repeated analyses cost 0 LLM tokens.
- **Merged Turn Call:** Generation and rubric evaluation happen in a single LLM call (~2,200 input / ~300 output tokens).
- **Zero-Token Rolling Summary:** Older turns are compressed deterministically from per-turn `note` fields.
- **Priority Context Trimming:** `context_builder.py` guarantees turn prompts fit under 3,000 input tokens without dropping the system prompt, directive, or current candidate answer.

## 5-Scope Budget Gates (`services/token_usage_manager.py`)
1. Global kill switch (`platform_settings.ai_enabled`)
2. Global daily cap (`400,000` default)
3. Company monthly cap (`300,000` default; 80% & 100% notifications; 10% grace for finishing active interviews)
4. Per-user daily cap (`150,000`)
5. Per-interview cap (`60,000` default -> forces `WRAP_UP` and marks report "limited evidence")
