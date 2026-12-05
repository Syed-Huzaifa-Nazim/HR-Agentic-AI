import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Check, Copy, ExternalLink } from 'lucide-react';
import { AppLayout } from '../../layouts/AppLayout';
import { candidateService, jobService } from '../../services/candidateService';
import { interviewService } from '../../services/interviewService';
import { useToast } from '../../context/ToastContext';
import { Badge, Button, GlassCard, Input } from '../../components/ui/Glass';

export const InterviewSetupPage: React.FC = () => {
  const [params] = useSearchParams();
  const { pushToast } = useToast();

  const [candidateId, setCandidateId] = useState(params.get('candidateId') || '');
  const [resumeId, setResumeId] = useState(params.get('resumeId') || '');
  const [jobId, setJobId] = useState('');
  const [difficulty, setDifficulty] = useState<'junior' | 'mid' | 'senior'>('mid');
  const [durationMin, setDurationMin] = useState(15);
  const [numQuestions, setNumQuestions] = useState(8);
  const [language, setLanguage] = useState<'en' | 'roman_urdu' | 'urdu'>('en');
  const [typeMix, setTypeMix] = useState<'mixed' | 'technical' | 'behavioral'>('mixed');
  const [expiryDays, setExpiryDays] = useState(7);

  const [createdId, setCreatedId] = useState<string | null>(null);
  const [issuedLink, setIssuedLink] = useState<{ url: string; token: string; expires_at: string } | null>(null);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);

  const { data: cands } = useQuery({ queryKey: ['candidates-all'], queryFn: () => candidateService.list() });
  const { data: jobs } = useQuery({ queryKey: ['jobs-all'], queryFn: () => jobService.list() });
  const { data: candDetail } = useQuery({
    queryKey: ['candidate', candidateId],
    queryFn: () => candidateService.get(candidateId),
    enabled: Boolean(candidateId),
  });

  const readyResumes = (candDetail?.resumes || []).filter((r) => r.parse_status === 'ready');

  const handleCreateAndIssue = async (e: React.FormEvent) => {
    e.preventDefault();
    const chosenResume = resumeId || readyResumes[0]?.id;
    if (!candidateId || !chosenResume || !jobId) {
      pushToast('Please select a candidate (with a ready resume) and a job position.', 'warning');
      return;
    }
    setBusy(true);
    try {
      const iv = await interviewService.create({
        candidate_id: candidateId,
        resume_id: chosenResume,
        job_id: jobId,
        config: {
          duration_min: durationMin,
          num_questions: numQuestions,
          difficulty,
          language,
          type_mix: typeMix,
          link_expiry_days: expiryDays,
        },
      });
      setCreatedId(iv.interview_id);
      const link = await interviewService.issueLink(iv.interview_id, expiryDays);
      setIssuedLink(link);
      pushToast('Interview planned and candidate link generated', 'success');
    } catch (err: any) {
      pushToast(err.message || 'Failed to create interview', 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppLayout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-strong">Interview Setup Wizard</h1>
          <p className="text-sm text-muted">Match a parsed candidate resume with a job description and issue a secure portal link.</p>
        </div>

        {issuedLink ? (
          <GlassCard strong className="space-y-4">
            <Badge tone="sun">Ready for Candidate</Badge>
            <h2 className="text-lg font-semibold text-strong">Single-Use Candidate Portal Link</h2>
            <p className="text-xs text-muted">
              Shown once for security. Expires {new Date(issuedLink.expires_at).toLocaleDateString()}.
            </p>
            <div className="flex items-center gap-2 p-3.5 rounded-xl bg-white/85 border border-sky-200">
              <code className="text-xs break-all flex-1 text-strong">{issuedLink.url}</code>
              <Button
                size="sm"
                variant="secondary"
                onClick={() => {
                  navigator.clipboard.writeText(issuedLink.url);
                  setCopied(true);
                  setTimeout(() => setCopied(false), 2000);
                }}
              >
                {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                {copied ? 'Copied' : 'Copy'}
              </Button>
            </div>
            <div className="flex flex-wrap gap-3">
              <a href={`/interview/${issuedLink.token}`} target="_blank" rel="noreferrer">
                <Button variant="accent" size="sm">
                  <ExternalLink className="h-4 w-4" /> Open Candidate Portal
                </Button>
              </a>
              <Link to={`/app/interviews/${createdId}`}>
                <Button size="sm">Go to Live Monitor</Button>
              </Link>
            </div>
          </GlassCard>
        ) : (
          <GlassCard strong>
            <form onSubmit={handleCreateAndIssue} className="space-y-5">
              <div className="grid md:grid-cols-2 gap-4">
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-semibold text-strong">1. Candidate</label>
                  <select
                    required
                    value={candidateId}
                    onChange={(e) => {
                      setCandidateId(e.target.value);
                      setResumeId('');
                    }}
                    className="rounded-[12px] border border-sky-200/80 bg-white/85 px-3.5 py-2.5 text-sm text-strong"
                  >
                    <option value="">Select candidate…</option>
                    {(cands?.items || []).map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.full_name} ({c.latest_resume_status || 'no resume'})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-semibold text-strong">2. Job Position</label>
                  <select
                    required
                    value={jobId}
                    onChange={(e) => setJobId(e.target.value)}
                    className="rounded-[12px] border border-sky-200/80 bg-white/85 px-3.5 py-2.5 text-sm text-strong"
                  >
                    <option value="">Select job…</option>
                    {(jobs?.items || []).map((j) => (
                      <option key={j.id} value={j.id}>{j.title}</option>
                    ))}
                  </select>
                </div>
              </div>

              {candidateId && (
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-semibold text-strong">Parsed Resume</label>
                  <select
                    value={resumeId || readyResumes[0]?.id || ''}
                    onChange={(e) => setResumeId(e.target.value)}
                    className="rounded-[12px] border border-sky-200/80 bg-white/85 px-3.5 py-2.5 text-sm text-strong"
                  >
                    {readyResumes.length === 0 ? (
                      <option value="">No parsed ready resume found for this candidate</option>
                    ) : (
                      readyResumes.map((r) => (
                        <option key={r.id} value={r.id}>{r.original_filename}</option>
                      ))
                    )}
                  </select>
                </div>
              )}

              <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-semibold text-strong">Difficulty</label>
                  <select value={difficulty} onChange={(e) => setDifficulty(e.target.value as any)} className="rounded-[12px] border border-sky-200/80 bg-white/85 px-3.5 py-2.5 text-sm text-strong">
                    <option value="junior">Junior</option>
                    <option value="mid">Mid</option>
                    <option value="senior">Senior</option>
                  </select>
                </div>
                <Input label="Duration (min)" type="number" min={10} max={30} value={durationMin} onChange={(e) => setDurationMin(Number(e.target.value))} />
                <Input label="Questions (5-12)" type="number" min={5} max={12} value={numQuestions} onChange={(e) => setNumQuestions(Number(e.target.value))} />
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-semibold text-strong">Language</label>
                  <select value={language} onChange={(e) => setLanguage(e.target.value as any)} className="rounded-[12px] border border-sky-200/80 bg-white/85 px-3.5 py-2.5 text-sm text-strong">
                    <option value="en">English (Roman Urdu accepted)</option>
                    <option value="roman_urdu">Roman Urdu</option>
                    <option value="urdu">Urdu</option>
                  </select>
                </div>
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-semibold text-strong">Type Mix</label>
                  <select value={typeMix} onChange={(e) => setTypeMix(e.target.value as any)} className="rounded-[12px] border border-sky-200/80 bg-white/85 px-3.5 py-2.5 text-sm text-strong">
                    <option value="mixed">Mixed</option>
                    <option value="technical">Technical</option>
                    <option value="behavioral">Behavioral</option>
                  </select>
                </div>
                <Input label="Link Expiry (days)" type="number" min={1} max={14} value={expiryDays} onChange={(e) => setExpiryDays(Number(e.target.value))} />
              </div>

              <Button type="submit" variant="accent" disabled={busy}>
                {busy ? 'Generating Plan & Link…' : 'Generate Plan & Issue Candidate Link'}
              </Button>
            </form>
          </GlassCard>
        )}
      </div>
    </AppLayout>
  );
};
