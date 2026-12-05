import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Briefcase, CheckCircle2, Clock, Plus, Sparkles, Users } from 'lucide-react';
import { AppLayout } from '../../layouts/AppLayout';
import { interviewService } from '../../services/interviewService';
import { Badge, Button, GlassCard, SkeletonBlock } from '../../components/ui/Glass';
import { AnimatedNumber, StaggerGrid, StaggerItem } from '../../components/ui/Motion';

export const DashboardPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: () => interviewService.dashboard(),
  });

  const claimData = data
    ? [
        { name: 'Verified', value: data.claim_status_distribution.VERIFIED, color: '#0ea5e9' },
        { name: 'Weak', value: data.claim_status_distribution.WEAK, color: '#facc15' },
        { name: 'Clarify', value: data.claim_status_distribution.CONTRADICTION, color: '#ef4444' },
        { name: 'Unverified', value: data.claim_status_distribution.UNVERIFIED, color: '#94a3b8' },
      ]
    : [];

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-strong">Recruiter Dashboard</h1>
            <p className="text-sm text-muted">Overview of candidates, live screenings, and claim verification outcomes.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link to="/app/jobs">
              <Button variant="secondary" size="sm"><Briefcase className="h-4 w-4" /> New Job</Button>
            </Link>
            <Link to="/app/candidates">
              <Button variant="secondary" size="sm"><Users className="h-4 w-4" /> Add Candidate</Button>
            </Link>
            <Link to="/app/interviews/new">
              <Button variant="accent" size="sm"><Plus className="h-4 w-4" /> New Interview</Button>
            </Link>
          </div>
        </div>

        {isLoading ? (
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
            {[1, 2, 3, 4, 5].map((i) => <SkeletonBlock key={i} className="h-24" />)}
          </div>
        ) : (
          <>
            <StaggerGrid className="grid grid-cols-2 lg:grid-cols-5 gap-4">
              {[
                { label: 'Candidates', val: data?.total_candidates ?? 0, icon: Users, accent: 'from-sky-400/30 to-cyan-300/30' },
                { label: 'Total Interviews', val: data?.interviews_total ?? 0, icon: Briefcase, accent: 'from-sky-400/25 to-yellow-300/30' },
                { label: 'Pending', val: data?.pending ?? 0, icon: Clock, accent: 'from-yellow-300/40 to-amber-200/30' },
                { label: 'Completed', val: data?.completed ?? 0, icon: CheckCircle2, accent: 'from-emerald-300/30 to-sky-300/30' },
                { label: 'Avg Score', val: data?.avg_score, icon: Sparkles, accent: 'from-yellow-300/45 to-sky-400/30', isScore: true },
              ].map((kpi) => {
                const Icon = kpi.icon;
                return (
                  <StaggerItem key={kpi.label}>
                    <GlassCard strong interactive className="space-y-2 h-full">
                      <div className="flex items-center justify-between text-xs font-medium text-muted">
                        <span>{kpi.label}</span>
                        <span className={`h-7 w-7 rounded-lg bg-gradient-to-br ${kpi.accent} flex items-center justify-center text-strong`}>
                          <Icon className="h-3.5 w-3.5" />
                        </span>
                      </div>
                      <div className="text-2xl font-bold text-strong">
                        {kpi.isScore ? (
                          kpi.val != null ? <AnimatedNumber value={kpi.val} suffix="/100" /> : '—'
                        ) : (
                          <AnimatedNumber value={Number(kpi.val ?? 0)} />
                        )}
                      </div>
                    </GlassCard>
                  </StaggerItem>
                );
              })}
            </StaggerGrid>

            <div className="grid lg:grid-cols-2 gap-6">
              <GlassCard strong className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold text-strong">Claim Verification Distribution</h2>
                  <Badge tone="info">Live</Badge>
                </div>
                <div className="h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={claimData}>
                      <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="value" radius={[10, 10, 0, 0]}>
                        {claimData.map((entry) => (
                          <Cell key={entry.name} fill={entry.color} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </GlassCard>

              <GlassCard strong className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold text-strong">Recent Activity</h2>
                  <Badge tone="sun">Audit</Badge>
                </div>
                {(data?.recent_activity || []).length === 0 ? (
                  <p className="text-sm text-muted">No activity recorded yet. Create a job or add a candidate to begin.</p>
                ) : (
                  <div className="space-y-2">
                    {data?.recent_activity.map((act) => (
                      <div
                        key={act.id}
                        className="flex items-center justify-between text-xs p-2.5 rounded-xl bg-white/65 dark:bg-slate-900/40 border border-sky-100"
                      >
                        <span className="font-semibold text-strong">{act.action}</span>
                        <Badge tone="info">{new Date(act.created_at).toLocaleString()}</Badge>
                      </div>
                    ))}
                  </div>
                )}
              </GlassCard>
            </div>
          </>
        )}
      </div>
    </AppLayout>
  );
};
