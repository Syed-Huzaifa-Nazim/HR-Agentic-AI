import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { AppLayout } from '../../layouts/AppLayout';
import { interviewService } from '../../services/interviewService';
import { useToast } from '../../context/ToastContext';
import { Badge, Button, GlassCard } from '../../components/ui/Glass';
import { StaggerGrid, StaggerItem } from '../../components/ui/Motion';

export const ComparePage: React.FC = () => {
  const { pushToast } = useToast();
  const [selected, setSelected] = useState<string[]>([]);
  const [result, setResult] = useState<any>(null);

  const { data } = useQuery({
    queryKey: ['interviews-compare'],
    queryFn: () => interviewService.list(),
  });

  const finished = (data?.items || []).filter((i) => i.status === 'report_ready');

  const toggle = (id: string) => {
    setSelected((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 4 ? [...prev, id] : prev
    );
  };

  const runCompare = async () => {
    try {
      const res = await interviewService.compare(selected);
      setResult(res);
    } catch (err: any) {
      pushToast(err.message || 'Select 2-4 interviews for the same job', 'error');
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-strong">Compare Candidates</h1>
            <p className="text-sm text-muted">Select 2 to 4 completed interviews for the same job position.</p>
          </div>
          <Button variant="accent" disabled={selected.length < 2} onClick={runCompare}>
            Compare Selected ({selected.length})
          </Button>
        </div>

        <GlassCard strong className="space-y-2">
          {finished.length === 0 ? (
            <p className="text-sm text-muted">No completed reports available to compare yet.</p>
          ) : (
            finished.map((iv) => (
              <label
                key={iv.id}
                className="flex items-center justify-between p-3 rounded-xl bg-white/75 border border-sky-100 hover:border-sky-300 cursor-pointer text-sm transition"
              >
                <div className="flex items-center gap-3">
                  <input
                    type="checkbox"
                    className="accent-sky-600 h-4 w-4"
                    checked={selected.includes(iv.id)}
                    onChange={() => toggle(iv.id)}
                  />
                  <span className="font-semibold text-strong">{iv.candidate_name}</span>
                  <span className="text-xs text-muted">({iv.job_title})</span>
                </div>
                <Badge tone="sun">{iv.overall_score ?? '—'}/100</Badge>
              </label>
            ))
          )}
        </GlassCard>

        {result && (
          <StaggerGrid className="grid md:grid-cols-2 lg:grid-cols-4 gap-4">
            {result.candidates.map((c: any) => (
              <StaggerItem key={c.interview_id}>
                <GlassCard strong interactive className="space-y-3 h-full">
                  <div>
                    <h2 className="font-semibold text-strong">{c.candidate_name}</h2>
                    <p className="text-2xl font-bold bg-gradient-to-r from-sky-600 to-amber-500 bg-clip-text text-transparent">
                      {c.overall_score ?? '—'}/100
                    </p>
                    <p className="text-xs text-muted">{c.band}</p>
                  </div>
                  <div className="space-y-1 text-xs">
                    <div className="flex justify-between"><span>Verified claims</span><strong>{c.claims_summary.verified}</strong></div>
                    <div className="flex justify-between"><span>Weak claims</span><strong>{c.claims_summary.weak}</strong></div>
                    <div className="flex justify-between"><span>Needs clarification</span><strong>{c.claims_summary.contradiction}</strong></div>
                  </div>
                  <div className="border-t border-sky-200/70 pt-2 space-y-1 text-xs">
                    {(c.competencies || []).map((comp: any) => (
                      <div key={comp.competency} className="flex justify-between">
                        <span className="truncate">{comp.competency}</span>
                        <strong>{comp.score}</strong>
                      </div>
                    ))}
                  </div>
                </GlassCard>
              </StaggerItem>
            ))}
          </StaggerGrid>
        )}
      </div>
    </AppLayout>
  );
};
