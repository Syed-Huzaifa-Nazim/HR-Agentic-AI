import React, { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { AlertTriangle, Copy, RefreshCw } from 'lucide-react';
import { AppLayout } from '../../layouts/AppLayout';
import { interviewService } from '../../services/interviewService';
import { useInterviewPolling } from '../../hooks/useInterviewPolling';
import { ClaimMap } from '../../components/claims/ClaimMap';
import { useToast } from '../../context/ToastContext';
import { Badge, Button, GlassCard } from '../../components/ui/Glass';

export const InterviewMonitorPage: React.FC = () => {
  const { id } = useParams();
  const { pushToast } = useToast();
  const [issuedUrl, setIssuedUrl] = useState<string | null>(null);

  const { data: detail, refetch } = useQuery({
    queryKey: ['interview-detail', id],
    queryFn: () => interviewService.get(id!),
    enabled: Boolean(id),
    refetchInterval: 5000,
  });

  const { data: claimsData } = useInterviewPolling(id, true);

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-strong">
              Interview Monitor — {detail?.candidate?.full_name || 'Loading…'}
            </h1>
            <p className="text-sm text-muted">
              {detail?.job?.title} · Tokens: {(detail?.tokens_used ?? 0).toLocaleString()} / {(detail?.token_budget ?? 60000).toLocaleString()}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={detail?.status === 'report_ready' ? 'success' : detail?.status === 'paused_ai_unavailable' ? 'danger' : 'sun'}>
              {detail?.status || '…'}
            </Badge>
            <Button
              variant="secondary"
              size="sm"
              onClick={async () => {
                const res = await interviewService.issueLink(id!);
                setIssuedUrl(res.url);
                pushToast('New candidate link generated (previous invalidated)', 'info');
              }}
            >
              <RefreshCw className="h-3.5 w-3.5" /> Issue / Rotate Link
            </Button>
            {detail?.status === 'report_ready' && (
              <Link to={`/app/reports/${id}`}>
                <Button variant="accent" size="sm">Open Full Report</Button>
              </Link>
            )}
          </div>
        </div>

        {detail?.status === 'paused_ai_unavailable' && (
          <GlassCard strong className="border-l-4 border-l-red-600 flex items-center gap-3 text-sm text-red-700">
            <AlertTriangle className="h-5 w-5" />
            <span>Interview paused due to temporary AI provider unavailability. Candidate progress is saved.</span>
          </GlassCard>
        )}

        {issuedUrl && (
          <GlassCard strong className="flex items-center justify-between gap-3 text-xs">
            <code className="break-all text-strong">{issuedUrl}</code>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => {
                navigator.clipboard.writeText(issuedUrl);
                pushToast('Link copied', 'success');
              }}
            >
              <Copy className="h-3.5 w-3.5" /> Copy
            </Button>
          </GlassCard>
        )}

        <div className="grid lg:grid-cols-2 gap-6 items-start">
          {/* Left: Transcript */}
          <GlassCard strong className="space-y-4">
            <div className="flex items-center justify-between border-b border-sky-200/70 pb-2">
              <h2 className="text-base font-semibold text-strong">Live Transcript</h2>
              <button onClick={() => refetch()} className="text-xs font-semibold text-sky-700 hover:underline">Refresh</button>
            </div>
            {(detail?.transcript || []).length === 0 ? (
              <p className="text-sm text-muted">Waiting for candidate to accept AI disclosure and start.</p>
            ) : (
              <div className="space-y-3 max-h-[600px] overflow-y-auto pr-1">
                {detail.transcript.map((item: any, idx: number) => (
                  <motion.div
                    key={item.question_id}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: Math.min(idx * 0.04, 0.25) }}
                    className="space-y-2 border-b border-sky-100 pb-3 last:border-0"
                  >
                    <div className="p-3.5 rounded-2xl bg-sky-50/85 border border-sky-200/70 text-sm">
                      <span className="text-[11px] font-bold uppercase text-sky-700">
                        Q{item.seq} · {item.topic || item.question_type}
                      </span>
                      <p className="text-strong mt-0.5">{item.question_text}</p>
                    </div>
                    {item.answer && (
                      <div className="p-3.5 rounded-2xl bg-white/85 border border-yellow-200/80 text-sm">
                        <div className="flex items-center justify-between text-[11px] text-muted mb-1">
                          <span className="font-semibold">Candidate Answer</span>
                          <div className="flex gap-1">
                            {(item.answer.flags || []).map((f: string) => (
                              <Badge key={f} tone="danger">{f}</Badge>
                            ))}
                            {item.answer.answer_score != null && (
                              <Badge tone="sun">Rubric {item.answer.answer_score}/4</Badge>
                            )}
                          </div>
                        </div>
                        <p className="text-body whitespace-pre-wrap">{item.answer.answer_text}</p>
                      </div>
                    )}
                  </motion.div>
                ))}
              </div>
            )}
          </GlassCard>

          {/* Right: Live Claim Verification Map */}
          <ClaimMap claims={claimsData?.claims || []} />
        </div>
      </div>
    </AppLayout>
  );
};
