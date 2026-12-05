import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { useDropzone } from 'react-dropzone';
import { motion } from 'framer-motion';
import { FileText, Trash2, UploadCloud } from 'lucide-react';
import { AppLayout } from '../../layouts/AppLayout';
import { candidateService } from '../../services/candidateService';
import { useToast } from '../../context/ToastContext';
import { Badge, Button, GlassCard, SkeletonBlock } from '../../components/ui/Glass';

const STEPS = ['Uploaded', 'Validating', 'Parsing', 'Extracting profile', 'Ready'];

export const CandidateDetailPage: React.FC = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { pushToast } = useToast();
  const [uploadPct, setUploadPct] = useState<number | null>(null);
  const [pollingResumeId, setPollingResumeId] = useState<string | null>(null);
  const [resumeStatus, setResumeStatus] = useState<{ parse_status: string; step: number; error?: string } | null>(null);

  const { data: cand, refetch, isLoading } = useQuery({
    queryKey: ['candidate', id],
    queryFn: () => candidateService.get(id!),
    enabled: Boolean(id),
  });

  useEffect(() => {
    if (!pollingResumeId) return;
    const timer = setInterval(async () => {
      try {
        const st = await candidateService.getResumeStatus(pollingResumeId);
        setResumeStatus(st);
        if (['ready', 'failed', 'needs_ocr'].includes(st.parse_status)) {
          clearInterval(timer);
          setPollingResumeId(null);
          refetch();
        }
      } catch {
        clearInterval(timer);
      }
    }, 1800);
    return () => clearInterval(timer);
  }, [pollingResumeId, refetch]);

  const onDrop = async (accepted: File[]) => {
    const file = accepted[0];
    if (!file || !id) return;
    setUploadPct(0);
    try {
      const res = await candidateService.uploadResume(id, file, setUploadPct);
      pushToast('Resume uploaded — parsing and extracting profile…', 'info');
      setPollingResumeId(res.resume_id);
      setResumeStatus({ parse_status: res.parse_status, step: 1 });
      refetch();
    } catch (err: any) {
      pushToast(err.message || 'Upload failed', 'error');
    } finally {
      setUploadPct(null);
    }
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: false,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
    },
  });

  if (isLoading || !cand) {
    return (
      <AppLayout>
        <SkeletonBlock className="h-44" />
      </AppLayout>
    );
  }

  const readyResume = cand.resumes.find((r) => r.parse_status === 'ready');

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-strong">{cand.full_name}</h1>
            <p className="text-sm text-muted">
              {cand.email || 'No email'} {cand.phone ? `· ${cand.phone}` : ''}
            </p>
          </div>
          <div className="flex items-center gap-2">
            {readyResume && (
              <Link to={`/app/interviews/new?candidateId=${cand.id}&resumeId=${readyResume.id}`}>
                <Button variant="accent">Create Interview</Button>
              </Link>
            )}
            <Button
              variant="danger"
              size="sm"
              onClick={async () => {
                await candidateService.remove(cand.id, true);
                pushToast('Candidate data deleted', 'success');
                navigate('/app/candidates');
              }}
            >
              <Trash2 className="h-4 w-4" /> Delete Data
            </Button>
          </div>
        </div>

        {/* Upload Dropzone */}
        <GlassCard strong className="space-y-4">
          <h2 className="text-base font-semibold text-strong">Resume Upload (PDF / DOCX, max 5 MB)</h2>
          <div
            {...getRootProps()}
            className={`border-2 border-dashed rounded-2xl p-7 text-center cursor-pointer transition duration-200 ${
              isDragActive
                ? 'border-sky-500 bg-sky-100/70 scale-[1.01]'
                : 'border-sky-300/80 bg-gradient-to-br from-sky-50/60 to-yellow-50/50 hover:border-sky-500'
            }`}
          >
            <input {...getInputProps()} />
            <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-sky-400 to-yellow-300 text-slate-950 flex items-center justify-center mx-auto mb-3 shadow-sm">
              <UploadCloud className="h-6 w-6" />
            </div>
            <p className="text-sm font-semibold text-strong">Drag & drop a PDF or DOCX resume here, or click to select</p>
            <p className="text-xs text-muted mt-1">Magic bytes, page count (≤10), and encryption are checked automatically.</p>
          </div>

          {uploadPct !== null && (
            <div className="w-full bg-sky-100 rounded-full h-2.5 overflow-hidden">
              <motion.div
                className="bg-gradient-to-r from-sky-500 to-yellow-400 h-2.5 rounded-full"
                animate={{ width: `${uploadPct}%` }}
              />
            </div>
          )}

          {resumeStatus && (
            <div className="p-3.5 rounded-2xl bg-sky-50/80 border border-sky-200 space-y-2">
              <div className="flex items-center justify-between text-xs font-semibold text-strong">
                <span>Status: {resumeStatus.parse_status}</span>
                <span>Step {resumeStatus.step} / 5</span>
              </div>
              <div className="grid grid-cols-5 gap-1.5">
                {STEPS.map((label, idx) => (
                  <div
                    key={label}
                    className={`text-[11px] font-semibold text-center py-1.5 rounded-lg transition ${
                      idx + 1 <= resumeStatus.step
                        ? 'bg-gradient-to-r from-sky-500 to-cyan-500 text-white shadow-sm'
                        : 'bg-white/75 text-muted'
                    }`}
                  >
                    {label}
                  </div>
                ))}
              </div>
              {resumeStatus.error && <p className="text-xs text-red-600">{resumeStatus.error}</p>}
            </div>
          )}

          {cand.resumes.length > 0 && (
            <div className="space-y-2">
              {cand.resumes.map((r) => (
                <div key={r.id} className="flex flex-wrap items-center justify-between gap-2 text-sm p-3 rounded-xl bg-white/75 border border-sky-100">
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-sky-600" />
                    <span className="font-semibold text-strong">{r.original_filename}</span>
                    <span className="text-xs text-muted">({Math.round(r.size_bytes / 1024)} KB)</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge tone={r.parse_status === 'ready' ? 'success' : r.parse_status === 'failed' || r.parse_status === 'needs_ocr' ? 'danger' : 'info'}>
                      {r.parse_status}
                    </Badge>
                    {r.parse_error && <span className="text-xs text-red-600">{r.parse_error}</span>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </GlassCard>

        {/* Extracted Profile Preview */}
        {cand.profile && (
          <GlassCard strong className="space-y-5">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-strong">Extracted Structured Profile</h2>
              <Badge tone="sun">{cand.profile.total_years_experience ?? 0} yrs exp</Badge>
            </div>
            {cand.profile.headline && <p className="text-sm font-medium text-body">{cand.profile.headline}</p>}

            <div>
              <h3 className="text-xs font-semibold uppercase text-muted mb-2">Skills</h3>
              <div className="flex flex-wrap gap-1.5">
                {(cand.profile.skills || []).map((s) => (
                  <Badge key={s.name} tone="info">{s.name}</Badge>
                ))}
              </div>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase text-muted mb-2">
                Extracted Claims to Verify ({(cand.profile.claims || []).length})
              </h3>
              <div className="space-y-2">
                {(cand.profile.claims || []).map((cl) => (
                  <div key={cl.id} className="p-3 rounded-xl bg-white/75 border border-sky-200/70 text-sm flex items-start justify-between gap-2">
                    <div>
                      <span className="font-mono text-xs font-bold text-sky-700 mr-2">{cl.id}</span>
                      <span className="font-medium text-strong">{cl.statement}</span>
                      <p className="text-xs text-muted mt-0.5">{cl.why_verify}</p>
                    </div>
                    <Badge tone="sun">Imp {cl.importance}/5</Badge>
                  </div>
                ))}
              </div>
            </div>
          </GlassCard>
        )}
      </div>
    </AppLayout>
  );
};
