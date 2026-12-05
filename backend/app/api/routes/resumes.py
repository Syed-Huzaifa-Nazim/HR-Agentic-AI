from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Request, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import RequestContext, require_roles
from app.core.errors import ConflictError, NotFoundError
from app.core.rate_limit import limiter
from app.database.session import get_db
from app.models.candidate import Resume
from app.services.resume_service import (
    delete_resume,
    get_resume_detail,
    get_resume_status,
    process_resume_pipeline,
    upload_resume,
)
from app.services.storage_service import StorageService
from app.utils.ids import parse_uuid

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.post("/upload", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("10/hour")
async def upload_resume_endpoint(
    request: Request,
    background_tasks: BackgroundTasks,
    candidate_id: str = Form(...),
    file: UploadFile = File(...),
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    cid = parse_uuid(candidate_id, "candidate")
    data = await file.read()
    res = upload_resume(
        db,
        company_id=ctx.company_id,
        user_id=ctx.user_id,
        candidate_id=cid,
        filename=file.filename or "resume.pdf",
        content_type=file.content_type or "",
        data=data,
    )
    rid = parse_uuid(res["resume_id"], "resume")
    background_tasks.add_task(process_resume_pipeline, rid, actor_user_id=ctx.user_id)
    return res


@router.get("/local-download")
def local_download(
    path: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
):
    if not path.startswith(f"{ctx.company_id}/"):
        raise NotFoundError("Resume not found")
    data = StorageService().download_bytes(path)
    return Response(content=data, media_type="application/octet-stream")


@router.get("/{resume_id}")
def get_resume(
    resume_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    rid = parse_uuid(resume_id, "resume")
    return get_resume_detail(db, company_id=ctx.company_id, resume_id=rid)


@router.get("/{resume_id}/status")
def get_resume_status_endpoint(
    resume_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    rid = parse_uuid(resume_id, "resume")
    return get_resume_status(db, company_id=ctx.company_id, resume_id=rid)


@router.get("/{resume_id}/download-url")
def get_resume_download_url(
    resume_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    rid = parse_uuid(resume_id, "resume")
    res = db.scalar(select(Resume).where(Resume.id == rid, Resume.company_id == ctx.company_id))
    if not res:
        raise NotFoundError("Resume not found")
    url = StorageService().create_signed_url(res.storage_path, expires_in=60)
    return {"url": url, "expires_in": 60}


@router.post("/{resume_id}/reprocess", status_code=status.HTTP_202_ACCEPTED)
def reprocess_resume(
    resume_id: str,
    background_tasks: BackgroundTasks,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    rid = parse_uuid(resume_id, "resume")
    res = db.scalar(select(Resume).where(Resume.id == rid, Resume.company_id == ctx.company_id))
    if not res:
        raise NotFoundError("Resume not found")
    if res.parse_status in {"parsing", "extracting"}:
        raise ConflictError("Resume is already processing")
    res.parse_status = "uploaded"
    db.commit()
    background_tasks.add_task(process_resume_pipeline, rid, actor_user_id=ctx.user_id)
    return {"resume_id": str(res.id), "parse_status": res.parse_status}


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume_endpoint(
    resume_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager")),
    db: Session = Depends(get_db),
):
    rid = parse_uuid(resume_id, "resume")
    delete_resume(db, company_id=ctx.company_id, actor_id=ctx.user_id, resume_id=rid)
    return None
