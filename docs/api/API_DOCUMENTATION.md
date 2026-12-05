# API Documentation

Base URL: `/api` (plus `/health` and `/health/deep`).
Interactive OpenAPI docs available at `/docs` and `/openapi.json` when running FastAPI.

## Error Envelope
All errors return:
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human readable message",
    "details": {},
    "request_id": "uuid"
  }
}
```

## Endpoint Groups
- **Auth (`/api/auth`)**: `POST /complete-registration`, `GET /me`, `POST /logout` (plus `POST /dev-login` in local dev only)
- **Companies & Team (`/api/companies`, `/api/team`)**: `GET /me`, `PATCH /me`, `GET /me/usage`, `GET /team`, `POST /team/invite`, `PATCH /team/{member_id}`
- **Jobs (`/api/jobs`)**: `POST`, `GET`, `GET /{id}`, `PATCH /{id}`, `POST /{id}/analyze`, `DELETE /{id}`
- **Candidates & Resumes (`/api/candidates`, `/api/resumes`)**: CRUD, `POST /upload` (`202`), `GET /{id}/status`, `GET /{id}/download-url`, `POST /{id}/reprocess`, `DELETE /{id}`
- **Interviews (`/api/interviews`)**: `POST` (`202`), `GET`, `GET /{id}`, `POST /{id}/link`, `GET /{id}/claims`, `POST /{id}/cancel`, `PATCH /{id}/decision`, `POST /compare`
- **Candidate Portal (`/api/portal/interview/{token}`)**: `GET`, `POST /consent`, `POST /start`, `GET /state`, `POST /answer`, `POST /end`, `POST /deletion-request`
- **Reports, Dashboard, Notifications**: `GET /api/reports/{interview_id}`, `POST /regenerate`, `GET /export?format=json`, `GET /api/dashboard/summary`, `GET /api/notifications`
- **Platform Admin (`/api/admin`)**: `GET /dashboard`, `GET /companies`, `PATCH /companies/{id}/status`, `GET /users`, `PATCH /users/{id}/status`, `GET /interviews` (metadata only), `GET /analytics`, `GET /token-usage`, `GET /ai-errors`, `GET /system-health`, `GET|PATCH /settings`, `GET /activity`
