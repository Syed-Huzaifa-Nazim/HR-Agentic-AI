import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { MessageSquare, Plus } from 'lucide-react';
import { AppLayout } from '../../layouts/AppLayout';
import { interviewService } from '../../services/interviewService';
import { Badge, Button, EmptyState, GlassCard, SkeletonBlock } from '../../components/ui/Glass';
import { StaggerGrid, StaggerItem } from '../../components/ui/Motion';

export const InterviewsPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['interviews'],
    queryFn: () => interviewService.list(),
  });

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-strong">Interviews</h1>
            <p className="text-sm text-muted">Monitor live claim verification or inspect finished screening reports.</p>
          </div>
          <Link to="/app/interviews/new">
            <Button variant="accent"><Plus className="h-4 w-4" /> New Interview</Button>
          </Link>
        </div>

        {isLoading ? (
          <div className="space-y-3">
            <SkeletonBlock className="h-20" />
            <SkeletonBlock className="h-20" />
          </div>
        ) : (data?.items || []).length === 0 ? (
          <EmptyState
            title="No interviews yet"
            description="Create an interview for a candidate with a parsed resume to generate a candidate portal link."
            action={<Link to="/app/interviews/new"><Button variant="accent">Create Interview</Button></Link>}
          />
        ) : (
          <StaggerGrid className="grid gap-3">
            {data?.items.map((iv) => (
              <StaggerItem key={iv.id}>
                <GlassCard strong interactive className="flex flex-wrap items-center justify-between gap-4">
                  <div className="flex items-center gap-3.5">
                    <div className="h-11 w-11 rounded-2xl bg-gradient-to-br from-sky-400 to-yellow-300 text-slate-950 flex items-center justify-center shadow-sm">
                      <MessageSquare className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="font-semibold text-strong">{iv.candidate_name}</p>
                      <p className="text-xs text-muted">{iv.job_title} · {iv.tokens_used.toLocaleString()} tokens</p>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={iv.status === 'report_ready' ? 'success' : iv.status === 'paused_ai_unavailable' ? 'danger' : 'info'}>
                      {iv.status}
                    </Badge>
                    {iv.overall_score != null && <Badge tone="sun">{iv.overall_score}/100</Badge>}
                    <Link to={`/app/interviews/${iv.id}`}>
                      <Button variant="secondary" size="sm">Monitor & Claims</Button>
                    </Link>
                    {iv.status === 'report_ready' && (
                      <Link to={`/app/reports/${iv.id}`}>
                        <Button size="sm">View Report</Button>
                      </Link>
                    )}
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
