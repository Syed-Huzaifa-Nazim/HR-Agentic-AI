# Frontend — ClaimVerify AI React SPA

## Purpose
Glassmorphism web application hosting the public marketing site, recruiter workspace (jobs, candidates, resume upload, live claim monitor, reports, comparison), candidate interview portal (`/interview/:token`), and separate Platform Admin console (`/admin/*`).

## Folder Structure
- `src/components/` — Reusable UI primitives (`ui/`), `claims/ClaimMap.tsx`
- `src/context/` — `AuthContext`, `ToastContext`, `ThemeContext`
- `src/hooks/` — `useInterviewPolling`, `useCountdown`
- `src/layouts/` — `PublicLayout`, `AppLayout`, `CandidateLayout`, `AdminLayout`
- `src/pages/` — `public/`, `auth/`, `app/`, `portal/`, `admin/`
- `src/services/` — `apiClient.ts`, `supabaseClient.ts`, domain service wrappers
- `src/styles/` — `globals.css` with glassmorphism tokens and dark mode
- `src/types/` — API DTO TypeScript interfaces

## Technologies
React 18, TypeScript, Vite, Tailwind CSS, React Router v6, TanStack Query, Axios, Recharts, Lucide Icons, React Dropzone, Supabase JS, Vitest.

## Installation
```powershell
npm install
```

## How to Run
```powershell
npm run dev
npm run build
npm test
```

## Environment Variables
See `.env.example`: `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_DEV_AUTH`.

## Dependencies
Managed in `package.json`.

## Development Guidelines
- Never store secret keys in `VITE_*` variables.
- Never render untrusted AI or candidate text via `dangerouslySetInnerHTML`.
- Maintain WCAG AA contrast using `.glass-strong` behind dense text.

## Troubleshooting
- **404 on page refresh in Vercel:** `vercel.json` rewrites all routes to `/index.html`.
- **PowerShell script policy:** use `npm.cmd` on Windows if `npm.ps1` is blocked.
