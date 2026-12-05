from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from app.agents.providers.base import AIProvider, AIResult, Msg
from app.schemas.ai.jd import JDAnalysisOutput
from app.schemas.ai.plan import InterviewPlanOutput
from app.schemas.ai.profile import CandidateProfileExtraction
from app.schemas.ai.report import ReportNarrativeOutput
from app.schemas.ai.turn import TurnOutput
from app.utils.tokenizers import count_tokens


class FakeAIProvider(AIProvider):
    """Deterministic local AI provider for automated tests and zero-key offline demos."""

    name = "fake"
    default_model = "fake-deterministic-v1"

    def complete_json(
        self,
        *,
        system: str,
        messages: List[Msg],
        schema: type[BaseModel],
        max_output_tokens: int,
        temperature: float,
        timeout_s: int,
        model_override: Optional[str] = None,
    ) -> AIResult:
        start = time.perf_counter()
        prompt_text = "\n".join(m["content"] for m in messages)
        if schema is CandidateProfileExtraction:
            data = self._extract_profile(prompt_text)
        elif schema is JDAnalysisOutput:
            data = self._analyze_jd(prompt_text)
        elif schema is InterviewPlanOutput:
            data = self._plan_interview(prompt_text)
        elif schema is TurnOutput:
            data = self._evaluate_turn(prompt_text)
        elif schema is ReportNarrativeOutput:
            data = self._write_report(prompt_text)
        else:
            data = {}

        raw_text = json.dumps(data)
        in_tok = count_tokens(system + "\n" + prompt_text)
        out_tok = count_tokens(raw_text)
        return AIResult(
            data=data,
            raw_text=raw_text,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated=False,
            model=model_override or self.default_model,
            latency_ms=max(5, int((time.perf_counter() - start) * 1000)),
            provider=self.name,
        )

    def count_tokens(self, text: str) -> Optional[int]:
        return count_tokens(text)

    def _extract_between(self, text: str, tag: str) -> str:
        m = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.S)
        return m.group(1).strip() if m else text

    def _extract_profile(self, prompt_text: str) -> Dict[str, Any]:
        resume = self._extract_between(prompt_text, "resume_text")
        lines = [ln.strip(" -•\t") for ln in resume.splitlines() if ln.strip()]

        known_skills = [
            "Python", "FastAPI", "PostgreSQL", "Docker", "AWS", "AWS ECS", "Kubernetes",
            "React", "TypeScript", "SQL", "Redis", "PyTorch", "TensorFlow", "Terraform",
            "CI/CD", "Git", "GraphQL", "REST", "Microservices", "Machine Learning",
        ]
        lower_res = resume.lower()
        skills = []
        for sk in known_skills:
            if sk.lower() in lower_res:
                skills.append({"name": sk, "evidence_refs": ["exp:1"], "self_rated": "expert" if f"expert in {sk.lower()}" in lower_res else None})
        if not skills:
            skills = [{"name": "Software Engineering", "evidence_refs": ["exp:1"], "self_rated": None}]

        # Extract numeric/action claims from resume lines
        claims = []
        for ln in lines:
            if len(ln) < 12 or len(ln) > 220:
                continue
            if any(k in ln.lower() for k in ["%", "led", "built", "migrated", "expert", "mentored", "serving", "improved", "reduced", "architected", "managed"]):
                cat = "metric" if "%" in ln or re.search(r"\d+[kKmM+]?", ln) else ("leadership" if any(w in ln.lower() for w in ["led", "mentored", "managed"]) else "skill")
                imp = 5 if ("%" in ln or "led" in ln.lower()) else 4
                claims.append({
                    "id": f"c{len(claims) + 1}",
                    "statement": ln,
                    "category": cat,
                    "importance": imp,
                    "source_ref": "exp:1",
                    "why_verify": "Requires specific personal contribution, tools, and measurable outcomes",
                })
            if len(claims) >= 12:
                break
        if not claims:
            claims = [{
                "id": "c1",
                "statement": lines[0][:140] if lines else "Software development experience",
                "category": "role",
                "importance": 4,
                "source_ref": "exp:1",
                "why_verify": "Verify hands-on technical depth",
            }]

        # Detect potential PII entities (lines with University/Institute/College or top name line)
        pii_entities = []
        for ln in lines[:4]:
            if "@" not in ln and not re.search(r"\d{3,}", ln) and len(ln.split()) <= 5:
                pii_entities.append(ln)
        for m in re.findall(r"\b[A-Z][A-Za-z&.\s]{2,35}(?:University|Institute|College|Tech|Corp|Inc|Labs)\b", resume):
            pii_entities.append(m.strip())

        years = re.findall(r"(20\d{2}|19\d{2})\s*[-–]\s*(20\d{2}|present|current)", resume, re.I)
        exp_list = []
        for idx, (st, en) in enumerate(years[:4], start=1):
            exp_list.append({
                "id": f"exp:{idx}",
                "title": "Software Engineer" if idx == 1 else "Developer",
                "company": f"Org {idx}",
                "start": f"{st}-01",
                "end": "present" if en.lower() in {"present", "current"} else f"{en}-12",
                "summary": lines[min(idx, len(lines) - 1)][:160] if lines else "",
                "achievements": [c["statement"] for c in claims[:2]],
            })
        if not exp_list:
            exp_list = [{
                "id": "exp:1",
                "title": "Engineer",
                "company": "Previous Employer",
                "start": "2021-01",
                "end": "present",
                "summary": " ".join(lines[:3])[:200],
                "achievements": [c["statement"] for c in claims[:2]],
            }]

        edu = []
        for m in re.finditer(r"(B\.?S\.?|M\.?S\.?|Bachelor|Master)[^\n]{0,80}", resume, re.I):
            edu.append({"degree": m.group(1), "field": "Computer Science", "institution": "University", "year": "2020"})
            break

        return {
            "headline": lines[1][:100] if len(lines) > 1 else "Technical Candidate",
            "skills": skills,
            "experience": exp_list,
            "projects": [{"id": "proj:1", "name": "Core Platform Project", "role": "Contributor", "tech": [s["name"] for s in skills[:4]], "summary": claims[0]["statement"], "outcomes": []}],
            "education": edu,
            "claims": claims,
            "gaps_flags": [],
            "pii_entities": list(dict.fromkeys(pii_entities)),
        }

    def _analyze_jd(self, prompt_text: str) -> Dict[str, Any]:
        jd = self._extract_between(prompt_text, "job_description")
        lower = jd.lower()
        found = [s for s in ["Python", "FastAPI", "PostgreSQL", "AWS", "Docker", "Kubernetes", "React", "TypeScript", "SQL", "System Design"] if s.lower() in lower]
        if not found:
            found = ["Problem Solving", "Backend Engineering", "System Architecture"]
        level = "senior" if "senior" in lower else ("junior" if "junior" in lower else "mid")
        return {
            "required_skills": found[:6],
            "nice_to_have": found[6:10],
            "competencies": [
                {"name": "Technical Depth", "weight": 0.40, "description": "Hands-on engineering depth and tool mastery"},
                {"name": "Ownership & Impact", "weight": 0.30, "description": "Personal contribution and measurable outcomes"},
                {"name": "System Problem Solving", "weight": 0.30, "description": "Trade-offs, debugging, and architecture"},
            ],
            "experience_level": level,
            "summary": jd[:220],
        }

    def _plan_interview(self, prompt_text: str) -> Dict[str, Any]:
        claim_ids = re.findall(r"\b(c\d+)\|", prompt_text)
        if not claim_ids:
            claim_ids = ["c1", "c2", "c3"]
        areas = [
            {
                "topic": "Background Warm-Up",
                "competency": "Ownership & Impact",
                "linked_claim_ids": [],
                "question_type": "warmup",
                "question_seeds": ["Could you briefly walk me through your recent engineering work and what you enjoy building most?"],
                "min_turns": 1,
                "max_turns": 1,
                "rationale": "Build rapport before deep technical probing",
            },
            {
                "topic": "Primary Experience & Claim Verification",
                "competency": "Ownership & Impact",
                "linked_claim_ids": claim_ids[:2],
                "question_type": "project",
                "question_seeds": ["Tell me specifically about your own role, tools used, and measurable outcome on your key project."],
                "min_turns": 1,
                "max_turns": 3,
                "rationale": "Verify high-importance resume claims",
            },
            {
                "topic": "Core Technical Depth",
                "competency": "Technical Depth",
                "linked_claim_ids": claim_ids[1:3] or claim_ids[:1],
                "question_type": "technical",
                "question_seeds": ["How do you design, test, and troubleshoot production services in your core stack?"],
                "min_turns": 1,
                "max_turns": 3,
                "rationale": "Assess hands-on stack proficiency",
            },
            {
                "topic": "Architecture & Trade-Offs",
                "competency": "System Problem Solving",
                "linked_claim_ids": claim_ids[2:4] or claim_ids[:1],
                "question_type": "situational",
                "question_seeds": ["Describe a hard technical trade-off or production bottleneck you resolved."],
                "min_turns": 1,
                "max_turns": 2,
                "rationale": "Check system reasoning and consistency",
            },
        ]
        return {
            "areas": areas,
            "opening_message": "Welcome! Thanks for taking time for this screening conversation. To start off, could you briefly walk me through your most recent technical role and the systems you worked on?",
        }

    def _evaluate_turn(self, prompt_text: str) -> Dict[str, Any]:
        answer = self._extract_between(prompt_text, "candidate_answer")
        directive_m = re.search(r"directive=([A-Z_]+)", prompt_text)
        directive = directive_m.group(1) if directive_m else "NEXT_TOPIC"
        claim_m = re.search(r"claim=(c\d+)", prompt_text)
        active_claim = claim_m.group(1) if claim_m else None
        if not active_claim:
            found_claims = re.findall(r"^(c\d+)\|", prompt_text, re.M)
            active_claim = found_claims[0] if found_claims else None

        lower = answer.lower()
        words = answer.split()

        # Detect signals (supports both English and Roman Urdu technical phrasing)
        has_numbers = bool(re.search(r"\d+(%|\s*(ms|s|mb|gb|x|requests|req|users|engineers|juniors|hours|days|percent|lakh|crore))|\$\d+|\d+/\d+", lower))
        has_tools = any(t in lower for t in [
            "python", "fastapi", "postgres", "postgresql", "aws", "ecs", "fargate", "docker",
            "kubernetes", "k8s", "redis", "terraform", "alb", "cloudwatch", "pytest", "asyncio",
            "sql", "react", "typescript", "pytorch", "grpc", "kafka", "nginx", "ci/cd",
        ])
        has_own_role = any(p in lower for p in [
            "i built", "i led", "i migrated", "i designed", "i wrote", "i implemented",
            "i mentored", "i reviewed", "i reduced", "i profiled", "i configured", "i owned",
            "my responsibility", "maine ", "mene ", "mera role", "khud ",
        ])
        has_tradeoff = any(t in lower for t in [
            "tradeoff", "trade-off", "versus", "instead of", "bottleneck", "latency",
            "rollback", "downside", "chose", "because", "kyunke", "islie", "lekin",
        ])
        has_outcome = any(o in lower for o in [
            "reduced", "improved", "saved", "cut", "zero downtime", "latency dropped",
            "faster", "cost", "kam ki", "behtar", "throughput", "uptime",
        ])

        signals: List[str] = []
        if has_numbers:
            signals.append("concrete_numbers")
        if has_tools:
            signals.append("named_tools")
        if has_own_role:
            signals.append("own_role_stated")
        if has_tradeoff:
            signals.append("tradeoff_discussed")
        if has_outcome:
            signals.append("outcome_described")

        is_vague_phrase = any(v in lower for v in ["best practices", "the team handled", "we just did", "not sure", "i forgot", "everyone helped", "just standard"])
        is_contradiction_cue = any(c in lower for c in ["actually i didn't", "actually we never", "not 10m", "only 100", "someone else did it", "i wasn't really involved"])

        # Pick a clean verbatim substring quote from answer
        clean_quote = answer[:120].strip()
        sentences = [s.strip() for s in re.split(r"[.!?]\s+", answer) if len(s.strip()) >= 8]
        if sentences:
            clean_quote = sentences[0][:140].strip()

        if len(words) < 6:
            quality = "non_answer" if len(words) <= 2 else "vague"
            base_score = 1
        elif len(signals) >= 3 and not is_contradiction_cue:
            quality = "strong"
            base_score = 4
        elif len(signals) >= 2 and not is_vague_phrase and not is_contradiction_cue:
            quality = "adequate"
            base_score = 3
        elif is_vague_phrase or len(signals) <= 1:
            quality = "vague"
            base_score = 1 if is_vague_phrase else 2
        else:
            quality = "adequate"
            base_score = 2

        rubric = {
            "specificity": {"score": min(4, base_score + (1 if has_numbers and base_score < 4 else 0)), "quote": clean_quote},
            "depth": {"score": min(4, base_score + (1 if has_tools and has_tradeoff and base_score < 4 else 0)), "quote": clean_quote},
            "ownership": {"score": 4 if has_own_role and not is_vague_phrase else (1 if is_vague_phrase else 2), "quote": clean_quote},
            "impact": {"score": 4 if (has_outcome and has_numbers) else (2 if has_outcome else 1), "quote": clean_quote},
            "consistency": {"score": 1 if is_contradiction_cue else min(4, max(2, base_score)), "quote": clean_quote},
            "clarity": {"score": min(4, max(2, base_score)), "quote": clean_quote},
        }

        claim_updates = []
        if active_claim:
            if is_contradiction_cue:
                claim_updates.append({
                    "claim_id": active_claim,
                    "proposed_status": "CONTRADICTION",
                    "signals": signals,
                    "evidence_quote": clean_quote,
                    "resume_quote": active_claim,
                    "explanation": "Answer conflicts with the scale or role described in the resume.",
                })
            elif len(signals) >= 2 and quality in {"strong", "adequate"}:
                claim_updates.append({
                    "claim_id": active_claim,
                    "proposed_status": "VERIFIED",
                    "signals": signals,
                    "evidence_quote": clean_quote,
                    "resume_quote": "",
                    "explanation": "Candidate provided concrete tools, personal role, and specific details.",
                })
            else:
                claim_updates.append({
                    "claim_id": active_claim,
                    "proposed_status": "WEAK",
                    "signals": signals,
                    "evidence_quote": clean_quote,
                    "resume_quote": "",
                    "explanation": "Response lacked specific tools, personal ownership, or concrete metrics.",
                })

        if directive == "CLARIFY":
            next_msg = "Thanks for sharing that. Just to make sure I understood accurately, could you clarify your exact personal contribution and the numbers involved compared to what is listed on your resume?"
            suggested = "NEXT_TOPIC"
        elif quality in {"vague", "non_answer"}:
            next_msg = "Thank you. Could you walk me through one specific example, including the exact tools you personally used and the measurable result?"
            suggested = "FOLLOW_UP"
        elif directive == "WRAP_UP":
            next_msg = "Thank you for walking me through your experience today. That covers all our questions—the hiring team will review everything and follow up."
            suggested = "WRAP_UP"
        else:
            next_msg = "That makes sense, thank you for the context. Moving to our next area: how did you approach technical trade-offs, testing, and reliability in your core production work?"
            suggested = "NEXT_TOPIC"

        return {
            "evaluation": {
                "answer_quality": quality,
                "rubric": rubric,
                "note": f"Quality={quality}; signals={','.join(signals[:3]) or 'none'}."[:200],
            },
            "claim_updates": claim_updates,
            "suggested_next": suggested,
            "next_message": next_msg,
        }

    def _write_report(self, prompt_text: str) -> Dict[str, Any]:
        # Parse answer_id|quote pairs supplied in the compact report prompt
        refs = re.findall(r"answer_id=([0-9a-fA-F-]+)\s*\|\s*score=([0-9.]+)\s*\|\s*quote=([^\n]+)", prompt_text)
        strengths = []
        improvements = []
        for aid, sc_str, quote in refs:
            sc = float(sc_str)
            clean_q = quote.strip()[:140]
            if sc >= 2.5 and len(strengths) < 3:
                strengths.append({
                    "point": "Demonstrated concrete hands-on ownership and specific technical execution.",
                    "answer_id": aid,
                    "quote": clean_q,
                })
            elif sc < 2.5 and len(improvements) < 3:
                improvements.append({
                    "point": "Answer would benefit from deeper technical specifics, metrics, or clearer personal role.",
                    "answer_id": aid,
                    "quote": clean_q,
                })
        if not strengths and refs:
            strengths.append({
                "point": "Engaged with the screening questions directly.",
                "answer_id": refs[0][0],
                "quote": refs[0][2].strip()[:140],
            })
        if not improvements:
            if refs:
                improvements.append({
                    "point": "Explore additional architecture edge cases in the next human round.",
                    "answer_id": refs[-1][0],
                    "quote": refs[-1][2].strip()[:140],
                })
            else:
                improvements.append({
                    "point": "Limited interview evidence was collected; conduct a structured human follow-up.",
                    "answer_id": "",
                    "quote": "",
                })
        return {
            "summary": "This advisory screening report summarizes competency scores and verified resume claims based strictly on the candidate's recorded responses.",
            "strengths": strengths,
            "improvements": improvements,
            "next_steps": [
                "Review the Claim Verification Map and highlighted answer excerpts.",
                "Use any items marked Needs clarification as focused prompts in a human follow-up interview.",
            ],
        }
