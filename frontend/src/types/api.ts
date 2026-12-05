export type PlatformRole = 'user' | 'platform_admin';
export type CompanyRole = 'owner' | 'hr_manager' | 'recruiter';
export type ClaimStatus = 'UNVERIFIED' | 'VERIFIED' | 'WEAK' | 'CONTRADICTION';

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
    request_id?: string;
  };
}

export interface Membership {
  member_id: string;
  company_id: string;
  company_name: string;
  company_status: string;
  role: CompanyRole;
}

export interface AuthMeResponse {
  user: {
    id: string;
    email: string | null;
    full_name: string | null;
  };
  platform_role: PlatformRole;
  status: string;
  memberships: Membership[];
  active_company_id: string | null;
}

export interface JobPosition {
  id: string;
  title: string;
  description: string;
  required_skills: string[];
  difficulty: 'junior' | 'mid' | 'senior';
  jd_analysis?: {
    required_skills: string[];
    nice_to_have: string[];
    competencies: { name: string; weight: number; description: string }[];
    experience_level: string;
    summary: string;
  } | null;
  status: 'open' | 'archived';
  created_at: string;
  updated_at: string;
}

export interface CandidateListItem {
  id: string;
  full_name: string;
  email?: string | null;
  phone?: string | null;
  status: string;
  latest_resume_id?: string | null;
  latest_resume_status?: string | null;
  latest_interview_id?: string | null;
  latest_interview_status?: string | null;
  created_at: string;
}

export interface CandidateDetail {
  id: string;
  full_name: string;
  email?: string | null;
  phone?: string | null;
  status: string;
  created_at: string;
  resumes: {
    id: string;
    original_filename: string;
    size_bytes: number;
    parse_status: string;
    parse_error?: string | null;
    token_estimate?: number | null;
    created_at: string;
  }[];
  profile?: {
    headline?: string;
    total_years_experience?: number;
    skills?: { name: string; normalized?: string; evidence_refs?: string[] }[];
    experience?: { id: string; title: string; company: string; start: string; end: string; summary: string; achievements: string[] }[];
    projects?: { id: string; name: string; role: string; tech: string[]; summary: string }[];
    education?: { degree: string; field: string; institution: string; year: string }[];
    claims?: { id: string; statement: string; category: string; importance: number; why_verify: string }[];
    gaps_flags?: { type: string; detail: string }[];
  } | null;
  interviews: {
    id: string;
    job_id: string;
    status: string;
    recruiter_decision?: string | null;
    created_at: string;
  }[];
}

export interface ClaimEvidenceItem {
  id: string;
  quote: string;
  effect: 'supports' | 'weakens' | 'contradicts';
  signals: string[];
  explanation?: string | null;
  created_at?: string;
}

export interface ClaimItem {
  id: string;
  key?: string;
  claim_key?: string;
  statement: string;
  category?: string;
  importance?: number;
  status: ClaimStatus;
  display_status: string;
  reason?: string | null;
  status_reason?: string | null;
  needs_clarification?: boolean;
  evidence: ClaimEvidenceItem[];
}

export interface InterviewSummaryItem {
  id: string;
  status: string;
  candidate_id: string;
  candidate_name: string;
  job_id: string;
  job_title: string;
  overall_score?: number | null;
  band?: string | null;
  recruiter_decision?: string | null;
  tokens_used: number;
  created_at: string;
}

export interface InterviewReportDTO {
  interview_id: string;
  overall_score: number;
  band: string;
  advisory_notice: string;
  summary: string;
  generated_at: string;
  recruiter_decision?: 'advance' | 'hold' | 'decline' | null;
  recruiter_notes?: string | null;
  competencies: {
    competency: string;
    score: number;
    weight: number;
    confidence: 'low' | 'medium' | 'high';
    answer_ids: string[];
    evidence_summary: string;
  }[];
  claims: {
    verified: number;
    weak: number;
    contradiction: number;
    unverified: number;
    items: ClaimItem[];
  };
  strengths: { point: string; answer_id: string; quote: string }[];
  improvements: { point: string; answer_id: string; quote: string }[];
  next_steps: string[];
  limitations: string[];
  transcript_refs: { seq: number; question_id: string; answer_id: string | null }[];
}

export interface DashboardSummary {
  total_candidates: number;
  interviews_total: number;
  pending: number;
  in_progress: number;
  completed: number;
  avg_score: number | null;
  claim_status_distribution: Record<ClaimStatus, number>;
  recent_activity: { id: number; action: string; entity_type?: string | null; entity_id?: string | null; created_at: string }[];
}
