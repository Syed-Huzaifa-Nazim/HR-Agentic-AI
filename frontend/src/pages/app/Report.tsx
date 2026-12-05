import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Download, Info } from 'lucide-react';
import { PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer } from 'recharts';
import { AppLayout } from '../../layouts/AppLayout';
import { interviewService } from '../../services/interviewService';
import { ClaimMap } from '../../components/claims/ClaimMap';
import { useToast } from '../../context/ToastContext';
import { Badge, Button, GlassCard, ScoreRing, SkeletonBlock, TextArea } from '../../components/ui/Glass';

export const ReportPage: React.FC = () => {
  const { interviewId } = useParams();
  const { pushToast } = useToast();
  const [decision, setDecision] = useState<'advance' | 'hold' | 'decline'>('advance');
  const [notes, setNotes] = useState('');

  const { data: report, isLoading, refetch } = useQuery({
    queryKey: ['report', interviewId],
    queryFn: () => interviewService.getReport(interviewId!),
    enabled: Boolean(interviewId),
  });

  useEffect(() => {
    if (report?.recruiter_decision) setDecision(report.recruiter_decision);
    if (report?.recruiter_notes) setNotes(report.recruiter_notes);
  }, [report]);

  if (isLoading || !report) {
    return (
      <AppLayout>
        <SkeletonBlock className="h-56" />
      </AppLayout>
    );
  }

  const radarData = report.competencies.map((c) => ({
    subject: c.competency,
    score: c.score,
    fullMark: 100,
  }));

  const saveDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await interviewService.decide(interviewId!, decision, notes);
      pushToast('Human recruiter decision saved', 'success');
      refetch();
    } catch (err: any) {
      pushToast(err.message || 'Failed to save decision', 'error');
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        {/* Advisory Banner */}
        <GlassCard strong className="border-l-4 border-l-sky-500 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-start gap-2.5">
            <Info className="h-5 w-5 text-sky-600 mt-0.5" />
            <div>
              <p className="text-sm font-semibold text-strong">{report.advisory_notice}</p>
              <p className="text-xs text-muted">Generated {new Date(report.generated_at).toLocaleString()}</p>
            </div>
          </div>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => {
              const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
              const url = URL.createObjectURL(blob);
              const a = document.createElement('a');
              a.href = url;
              a.download = `report-${interviewId}.json`;
              a.click();
            }}
          >
            <Download className="h-4 w-4" /> Export JSON
          </Button>
        </GlassCard>

        {/* Score Header + Animated Ring + Radar */}
        <div className="grid lg:grid-cols-3 gap-6">
          <GlassCard strong className="space-y-4 flex flex-col items-start">
            <span className="text-xs uppercase font-bold tracking-wider text-muted">Overall Screening Score</span>
            <div className="flex items-center gap-4">
              <ScoreRing score={report.overall_score} />
              <div className="space-y-2">
                <Badge tone={report.overall_score >= 75 ? 'success' : report.overall_score >= 55 ? 'sun' : 'info'}>
                  {report.band}
                </Badge>
              </div>
            </div>
            <p className="text-sm text-body">{report.summary}</p>
          </GlassCard>

          <GlassCard strong className="lg:col-span-2">
            <h2 className="text-base font-semibold text-strong mb-2">Competency Breakdown</h2>
            <div className="grid md:grid-cols-2 gap-4 items-center">
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={radarData}>
                    <PolarGrid />
                    <PolarAngleAxis dataKey="subject" tick={{ fontSize: 11 }} />
                    <Radar name="Score" dataKey="score" stroke="#0ea5e9" fill="#facc15" fillOpacity={0.35} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-2">
                {report.competencies.map((c) => (
                  <div key={c.competency} className="p-3 rounded-xl bg-white/75 border border-sky-100 text-xs space-y-1">
                    <div className="flex items-center justify-between font-semibold text-strong">
                      <span>{c.competency}</span>
                      <span>{c.score}/100 ({Math.round(c.weight * 100)}%)</span>
                    </div>
                    <div className="flex items-center justify-between text-muted">
                      <span>{c.evidence_summary}</span>
                      <Badge tone={c.confidence === 'low' ? 'sun' : 'success'}>{c.confidence} evidence</Badge>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </GlassCard>
        </div>

        {/* Claim Verification Map Snapshot */}
        <ClaimMap claims={report.claims.items} title="Claim Verification Map Snapshot" />

        {/* Evidence-linked Strengths & Improvements */}
        <div className="grid md:grid-cols-2 gap-6">
          <GlassCard strong className="space-y-3">
            <h2 className="text-base font-semibold text-strong">Evidenced Strengths</h2>
            {report.strengths.map((s, idx) => (
              <div key={idx} className="p-3.5 rounded-xl bg-emerald-50/75 border border-emerald-200 text-xs space-y-1">
                <p className="font-semibold text-strong">{s.point}</p>
                {s.quote && <p className="italic text-body">"{s.quote}"</p>}
              </div>
            ))}
          </GlassCard>
          <GlassCard strong className="space-y-3">
            <h2 className="text-base font-semibold text-strong">Areas for Follow-Up</h2>
            {report.improvements.map((s, idx) => (
              <div key={idx} className="p-3.5 rounded-xl bg-yellow-50/85 border border-yellow-300 text-xs space-y-1">
                <p className="font-semibold text-strong">{s.point}</p>
                {s.quote && <p className="italic text-body">"{s.quote}"</p>}
              </div>
            ))}
          </GlassCard>
        </div>

        {/* Limitations & Suggested Next Steps */}
        <GlassCard strong className="grid md:grid-cols-2 gap-6 text-xs">
          <div className="space-y-2">
            <h3 className="text-sm font-semibold text-strong">Suggested Next Steps</h3>
            <ul className="list-disc pl-4 space-y-1 text-body">
              {report.next_steps.map((s, i) => <li key={i}>{s}</li>)}
            </ul>
          </div>
          <div className="space-y-2">
            <h3 className="text-sm font-semibold text-strong">Report Limitations</h3>
            <ul className="list-disc pl-4 space-y-1 text-muted">
              {report.limitations.map((l, i) => <li key={i}>{l}</li>)}
            </ul>
          </div>
        </GlassCard>

        {/* Human Recruiter Decision */}
        <GlassCard strong>
          <form onSubmit={saveDecision} className="space-y-4">
            <h2 className="text-base font-semibold text-strong">Human Recruiter Decision (Stored Separately from AI Output)</h2>
            <div className="grid md:grid-cols-3 gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-semibold text-strong">Decision</label>
                <select
                  value={decision}
                  onChange={(e) => setDecision(e.target.value as any)}
                  className="rounded-[12px] border border-sky-200/80 bg-white/85 px-3.5 py-2.5 text-sm text-strong"
                >
                  <option value="advance">Advance to Human Round</option>
                  <option value="hold">Hold / Further Review</option>
                  <option value="decline">Decline</option>
                </select>
              </div>
              <div className="md:col-span-2">
                <TextArea label="Recruiter Notes" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Add your own evaluation notes…" />
              </div>
            </div>
            <Button type="submit" variant="accent">Save Human Decision</Button>
          </form>
        </GlassCard>
      </div>
    </AppLayout>
  );
};
