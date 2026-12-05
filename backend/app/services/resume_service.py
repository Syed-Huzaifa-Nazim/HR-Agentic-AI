from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.profile_extractor import extract_candidate_profile
from app.core.config import get_settings
from app.core.errors import AIUnavailableError, BudgetExceededError, ConflictError, ForbiddenError, NotFoundError
from app.database.session import SessionLocal
from app.models.candidate import Candidate, CandidateProfile, Resume
from app.models.core import Company
from app.models.ledger import ActivityLog
from app.services.resume_parser import parse_resume_bytes
from app.services.storage_service import StorageService
from app.services.token_usage_manager import check_budgets, estimate_call_tokens, log_token_usage
from app.utils.file_validation import validate_resume_upload

logger = logging.getLogger(__name__)


def upload_resume(
    db: Session,
    *,
    company_id: uuid.UUID,
    user_id: uuid.UUID,
    candidate_id: uuid.UUID,
    filename: str,
    content_type: str,
    data: bytes,
) -> Dict[str, Any]:
    settings = get_settings()
    cand = db.scalar(
        select(Candidate).where(
            Candidate.id == candidate_id,
            Candidate.company_id == company_id,
            Candidate.deleted_at.is_(None),
        )
    )
    if not cand:
        raise NotFoundError("Candidate not found")

    company = db.get(Company, company_id)
    current_count = int(db.scalar(select(func.count(Resume.id)).where(Resume.company_id == company_id)) or 0)
    if company and current_count >= company.max_resumes:
        raise ForbiddenError("Company resume upload cap reached", code="RESUME_LIMIT_REACHED")

    validated = validate_resume_upload(
        data,
        filename,
        content_type,
        max_upload_mb=settings.MAX_UPLOAD_MB,
        max_pdf_pages=settings.MAX_PDF_PAGES,
    )

    dup = db.scalar(
        select(Resume).where(Resume.candidate_id == candidate_id, Resume.sha256 == validated.sha256)
    )
    if dup:
        raise ConflictError("This exact resume has already been uploaded for this candidate", code="DUPLICATE_RESUME")

    resume_id = uuid.uuid4()
    storage_path = f"{company_id}/{candidate_id}/{resume_id}.{validated.ext}"
    StorageService(settings).upload_bytes(storage_path, data, validated.mime_type)

    resume = Resume(
        id=resume_id,
        company_id=company_id,
        candidate_id=candidate_id,
        storage_path=storage_path,
        original_filename=validated.safe_filename,
        mime_type=validated.mime_type,
        size_bytes=validated.size_bytes,
        sha256=validated.sha256,
        parse_status="uploaded",
    )
    db.add(resume)
    db.add(
        ActivityLog(
            company_id=company_id,
            actor_id=user_id,
            actor_type="user",
            action="resume.uploaded",
            entity_type="resume",
            entity_id=resume.id,
            metadata_json={"candidate_id": str(candidate_id), "size_bytes": validated.size_bytes},
        )
    )
    db.commit()
    return {"resume_id": str(resume.id), "parse_status": resume.parse_status}


def process_resume_pipeline(
    resume_id: uuid.UUID,
    *,
    actor_user_id: Optional[uuid.UUID] = None,
    db_override: Optional[Session] = None,
) -> None:
    """Parse resume bytes and extract structured CandidateProfile (safe for BackgroundTasks)."""
    own_session = db_override is None
    db = db_override or SessionLocal()
    try:
        resume = db.get(Resume, resume_id)
        if not resume:
            return
        cand = db.get(Candidate, resume.candidate_id)
        if not cand:
            return

        resume.parse_status = "parsing"
        resume.parse_error = None
        db.commit()

        raw_bytes = StorageService().download_bytes(resume.storage_path)
        ext = resume.storage_path.rsplit(".", 1)[-1].lower()
        parsed = parse_resume_bytes(raw_bytes, ext)

        if parsed.needs_ocr:
            resume.parse_status = "needs_ocr"
            resume.parse_error = "Scanned or image-only PDF detected (< 200 readable characters). Please upload a text-based PDF or DOCX."
            resume.raw_text = parsed.clean_text
            resume.token_estimate = 0
            db.commit()
            return

        resume.raw_text = parsed.clean_text
        resume.token_estimate = parsed.token_estimate
        resume.parse_status = "extracting"
        db.commit()

        est = estimate_call_tokens("extraction", parsed.truncated_text)
        check_budgets(db, company_id=resume.company_id, user_id=actor_user_id, needed_tokens=est)

        # AI call happens outside long DB transaction; we commit only after completion
        candidate_pii = {
            "full_name": cand.full_name,
            "email": cand.email or "",
            "phone": cand.phone or "",
        }
        profile_json, redacted_json, ai_res, prompt_version = extract_candidate_profile(
            clean_resume_text=parsed.truncated_text,
            candidate_pii=candidate_pii,
        )

        # Upsert candidate profile (replace if reprocessing)
        existing_prof = db.scalar(select(CandidateProfile).where(CandidateProfile.resume_id == resume.id))
        if existing_prof:
            existing_prof.profile_json = profile_json
            existing_prof.redacted_profile_json = redacted_json
            existing_prof.model = ai_res.model
            existing_prof.prompt_version = prompt_version
        else:
            db.add(
                CandidateProfile(
                    company_id=resume.company_id,
                    candidate_id=resume.candidate_id,
                    resume_id=resume.id,
                    profile_json=profile_json,
                    redacted_profile_json=redacted_json,
                    model=ai_res.model,
                    prompt_version=prompt_version,
                )
            )

        log_token_usage(
            db,
            company_id=resume.company_id,
            user_id=actor_user_id,
            interview_id=None,
            operation="extraction",
            provider=ai_res.provider,
            model=ai_res.model,
            input_tokens=ai_res.input_tokens or parsed.token_estimate,
            output_tokens=ai_res.output_tokens or 500,
            estimated=ai_res.estimated,
            latency_ms=ai_res.latency_ms,
            success=True,
        )

        resume.parse_status = "ready"
        cand.status = "profile_ready"
        db.commit()

    except (BudgetExceededError, AIUnavailableError) as exc:
        logger.warning("Resume extraction blocked/failed", extra={"extra_fields": {"resume_id": str(resume_id), "code": exc.code}})
        res = db.get(Resume, resume_id)
        if res:
            res.parse_status = "failed"
            res.parse_error = exc.message
            log_token_usage(
                db,
                company_id=res.company_id,
                user_id=actor_user_id,
                interview_id=None,
                operation="extraction",
                provider="router",
                model="",
                input_tokens=0,
                output_tokens=0,
                estimated=True,
                latency_ms=0,
                success=False,
                error_code=exc.code,
            )
            db.commit()
    except Exception as exc:
        logger.exception("Resume pipeline unexpected failure")
        res = db.get(Resume, resume_id)
        if res:
            res.parse_status = "failed"
            res.parse_error = f"Parsing failed: {type(exc).__name__}"
            db.commit()
    finally:
        if own_session:
            db.close()


def get_resume_detail(db: Session, *, company_id: uuid.UUID, resume_id: uuid.UUID) -> Dict[str, Any]:
    res = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.company_id == company_id))
    if not res:
        raise NotFoundError("Resume not found")
    prof = db.scalar(select(CandidateProfile).where(CandidateProfile.resume_id == res.id))
    return {
        "id": str(res.id),
        "candidate_id": str(res.candidate_id),
        "original_filename": res.original_filename,
        "mime_type": res.mime_type,
        "size_bytes": res.size_bytes,
        "parse_status": res.parse_status,
        "parse_error": res.parse_error,
        "token_estimate": res.token_estimate,
        "created_at": res.created_at.isoformat(),
        "profile": prof.profile_json if prof else None,
        "redacted_profile": prof.redacted_profile_json if prof else None,
    }


def get_resume_status(db: Session, *, company_id: uuid.UUID, resume_id: uuid.UUID) -> Dict[str, Any]:
    res = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.company_id == company_id))
    if not res:
        raise NotFoundError("Resume not found")
    step_map = {
        "uploaded": 1,
        "validating": 2,
        "parsing": 3,
        "extracting": 4,
        "ready": 5,
        "failed": 5,
        "needs_ocr": 5,
    }
    return {
        "resume_id": str(res.id),
        "parse_status": res.parse_status,
        "step": step_map.get(res.parse_status, 1),
        "error": res.parse_error,
    }


def delete_resume(db: Session, *, company_id: uuid.UUID, actor_id: uuid.UUID, resume_id: uuid.UUID) -> None:
    res = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.company_id == company_id))
    if not res:
        raise NotFoundError("Resume not found")
    StorageService().delete_object(res.storage_path)
    db.delete(res)
    db.add(
        ActivityLog(
            company_id=company_id,
            actor_id=actor_id,
            actor_type="user",
            action="resume.deleted",
            entity_type="resume",
            entity_id=resume_id,
        )
    )
    db.commit()


def sweep_stale_resumes(db: Session) -> int:
    """Mark any resumes stuck in parsing/extracting from a previous crash as failed."""
    rows = db.scalars(select(Resume).where(Resume.parse_status.in_(["parsing", "extracting"]))).all()
    for r in rows:
        r.parse_status = "failed"
        r.parse_error = "Processing interrupted by server restart. Please retry."
    if rows:
        db.commit()
    return len(rows)
