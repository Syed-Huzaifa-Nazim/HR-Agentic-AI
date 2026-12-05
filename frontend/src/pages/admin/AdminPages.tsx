import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Bar, BarChart, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { AdminLayout } from '../../layouts/AdminLayout';
import { adminService } from '../../services/adminService';
import { useToast } from '../../context/ToastContext';
import { Badge, Button, GlassCard, Input } from '../../components/ui/Glass';
import { AnimatedNumber, StaggerGrid, StaggerItem } from '../../components/ui/Motion';

export const AdminOverviewPage: React.FC = () => {
  const { data } = useQuery({ queryKey: ['admin-dash'], queryFn: () => adminService.dashboard() });
  const kpis: Array<[string, number | string, boolean?]> = [
    ['Companies', data?.companies ?? 0, true],
    ['Users', data?.users ?? 0, true],
    ['Recruiters', data?.recruiters ?? 0, true],
    ['Candidates', data?.candidates ?? 0, true],
    ['Interviews Total', data?.interviews_total ?? 0, true],
    ['Active Interviews', data?.interviews_active ?? 0, true],
    ['Active Users (7d)', data?.active_users_7d ?? 0, true],
    ['AI Calls Today', data?.ai_calls_today ?? 0, true],
    ['Tokens Today', `${(data?.tokens_today ?? 0).toLocaleString()} / ${(data?.global_daily_token_cap ?? 0).toLocaleString()}`],
    ['Error Rate Today', `${Math.round((data?.error_rate_today ?? 0) * 100)}%`],
    ['Storage Used', `${Math.round((data?.storage_used_bytes ?? 0) / 1024)} KB / 1 GB`],
  ];
  return (
    <AdminLayout>
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-strong">Platform Overview</h1>
        <StaggerGrid className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {kpis.map(([label, val, anim]) => (
            <StaggerItem key={label}>
              <GlassCard strong interactive className="space-y-1.5 h-full">
                <div className="text-xs font-medium text-muted">{label}</div>
                <div className="text-xl font-bold text-strong">
                  {anim && typeof val === 'number' ? <AnimatedNumber value={val} /> : val}
                </div>
              </GlassCard>
            </StaggerItem>
          ))}
        </StaggerGrid>
      </div>
    </AdminLayout>
  );
};

export const AdminCompaniesPage: React.FC = () => {
  const { pushToast } = useToast();
  const [q, setQ] = useState('');
  const { data, refetch } = useQuery({
    queryKey: ['admin-companies', q],
    queryFn: () => adminService.companies({ q: q || undefined }),
  });

  const toggleStatus = async (id: string, current: string) => {
    const next = current === 'active' ? 'suspended' : 'active';
    const reason = window.prompt(`Reason to mark company ${next}:`, 'Admin review');
    if (!reason || reason.trim().length < 3) return;
    try {
      await adminService.setCompanyStatus(id, next, reason.trim());
      pushToast(`Company ${next}`, 'success');
      refetch();
    } catch (err: any) {
      pushToast(err.message, 'error');
    }
  };

  return (
    <AdminLayout>
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-bold text-strong">Companies</h1>
          <div className="w-64">
            <Input placeholder="Search company…" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
        </div>
        <GlassCard strong className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-sky-200 text-xs text-muted">
                <th className="py-2.5">Name</th>
                <th>Plan</th>
                <th>Status</th>
                <th>Members</th>
                <th>Interviews</th>
                <th>Monthly Tokens</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {(data?.items || []).map((c: any) => (
                <tr key={c.id} className="border-b border-sky-100 last:border-0">
                  <td className="py-2.5 font-semibold text-strong">{c.name}</td>
                  <td><Badge tone="sun">{c.plan}</Badge></td>
                  <td><Badge tone={c.status === 'active' ? 'success' : 'danger'}>{c.status}</Badge></td>
                  <td>{c.members_count}</td>
                  <td>{c.interviews_count}</td>
                  <td>{c.monthly_tokens_used.toLocaleString()} / {c.monthly_token_budget.toLocaleString()}</td>
                  <td>
                    <Button size="sm" variant={c.status === 'active' ? 'danger' : 'secondary'} onClick={() => toggleStatus(c.id, c.status)}>
                      {c.status === 'active' ? 'Suspend' : 'Activate'}
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </GlassCard>
      </div>
    </AdminLayout>
  );
};

export const AdminUsersPage: React.FC = () => {
  const { pushToast } = useToast();
  const [q, setQ] = useState('');
  const { data, refetch } = useQuery({
    queryKey: ['admin-users', q],
    queryFn: () => adminService.users({ q: q || undefined }),
  });

  const toggleUser = async (id: string, current: string) => {
    const next = current === 'active' ? 'suspended' : 'active';
    const reason = window.prompt(`Reason to mark user ${next}:`, 'Policy action');
    if (!reason || reason.trim().length < 3) return;
    try {
      await adminService.setUserStatus(id, next, reason.trim());
      pushToast(`User ${next}`, 'success');
      refetch();
    } catch (err: any) {
      pushToast(err.message, 'error');
    }
  };

  return (
    <AdminLayout>
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-bold text-strong">Users</h1>
          <div className="w-64">
            <Input placeholder="Search email or name…" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
        </div>
        <GlassCard strong className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-sky-200 text-xs text-muted">
                <th className="py-2.5">User</th>
                <th>Company</th>
                <th>Role</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {(data?.items || []).map((u: any) => (
                <tr key={u.id} className="border-b border-sky-100 last:border-0">
                  <td className="py-2.5">
                    <div className="font-semibold text-strong">{u.full_name}</div>
                    <div className="text-xs text-muted">{u.email}</div>
                  </td>
                  <td>{u.company_name || '—'}</td>
                  <td>
                    <Badge tone={u.platform_role === 'platform_admin' ? 'sun' : 'info'}>
                      {u.platform_role === 'platform_admin' ? 'platform_admin' : u.company_role || '—'}
                    </Badge>
                  </td>
                  <td><Badge tone={u.status === 'active' ? 'success' : 'danger'}>{u.status}</Badge></td>
                  <td>
                    <Button size="sm" variant={u.status === 'active' ? 'danger' : 'secondary'} onClick={() => toggleUser(u.id, u.status)}>
                      {u.status === 'active' ? 'Suspend' : 'Activate'}
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </GlassCard>
      </div>
    </AdminLayout>
  );
};

export const AdminAnalyticsPage: React.FC = () => {
  const { data } = useQuery({ queryKey: ['admin-analytics'], queryFn: () => adminService.analytics() });
  return (
    <AdminLayout>
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-strong">Platform Analytics</h1>
        <div className="grid md:grid-cols-3 gap-4">
          <GlassCard strong><div className="text-xs text-muted">Completion Rate</div><div className="text-2xl font-bold text-strong">{Math.round((data?.completion_rate ?? 0) * 100)}%</div></GlassCard>
          <GlassCard strong><div className="text-xs text-muted">Average Score</div><div className="text-2xl font-bold text-strong">{data?.avg_score ?? 0}/100</div></GlassCard>
          <GlassCard strong><div className="text-xs text-muted">Reports Generated</div><div className="text-2xl font-bold text-strong">{data?.funnel?.reports_generated ?? 0}</div></GlassCard>
        </div>
        <GlassCard strong className="space-y-2">
          <h2 className="text-base font-semibold text-strong">Interviews Per Day</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data?.interviews_by_day || []}>
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Line type="monotone" dataKey="count" stroke="#0ea5e9" strokeWidth={3} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>
    </AdminLayout>
  );
};

export const AdminAiUsagePage: React.FC = () => {
  const { data } = useQuery({ queryKey: ['admin-tokens'], queryFn: () => adminService.tokenUsage() });
  const { data: errs } = useQuery({ queryKey: ['admin-ai-errors'], queryFn: () => adminService.aiErrors() });
  return (
    <AdminLayout>
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-strong">AI & Token Usage</h1>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <GlassCard strong><div className="text-xs text-muted">Total Tokens (30d)</div><div className="text-xl font-bold text-strong">{(data?.total_tokens ?? 0).toLocaleString()}</div></GlassCard>
          <GlassCard strong><div className="text-xs text-muted">Today vs Cap</div><div className="text-xl font-bold text-strong">{(data?.today_tokens ?? 0).toLocaleString()} / {(data?.global_daily_cap ?? 0).toLocaleString()}</div></GlassCard>
          <GlassCard strong><div className="text-xs text-muted">Shadow Cost (USD)</div><div className="text-xl font-bold text-strong">${data?.shadow_cost_usd ?? 0}</div></GlassCard>
          <GlassCard strong><div className="text-xs text-muted">p95 Latency</div><div className="text-xl font-bold text-strong">{data?.p95_latency_ms ?? 0} ms</div></GlassCard>
        </div>
        <GlassCard strong className="space-y-2">
          <h2 className="text-base font-semibold text-strong">Tokens by Operation</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.by_operation || []}>
                <XAxis dataKey="operation" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="tokens" fill="#0ea5e9" radius={[10, 10, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
        <GlassCard strong className="space-y-2">
          <h2 className="text-base font-semibold text-strong">Recent AI Errors</h2>
          {(errs?.recent || []).length === 0 ? (
            <p className="text-sm text-muted">No provider errors recorded.</p>
          ) : (
            errs.recent.map((e: any) => (
              <div key={e.id} className="text-xs flex justify-between py-1 border-b border-sky-100">
                <span>{e.operation} · {e.provider} ({e.error_code})</span>
                <span className="text-muted">{new Date(e.created_at).toLocaleString()}</span>
              </div>
            ))
          )}
        </GlassCard>
      </div>
    </AdminLayout>
  );
};

export const AdminSystemHealthPage: React.FC = () => {
  const { data, refetch } = useQuery({ queryKey: ['admin-health'], queryFn: () => adminService.systemHealth() });
  return (
    <AdminLayout>
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-bold text-strong">System Health</h1>
          <Button size="sm" variant="secondary" onClick={() => refetch()}>Re-check</Button>
        </div>
        <GlassCard strong className="space-y-3 text-sm">
          <div>Version: <strong>{data?.version}</strong></div>
          <div>Database: <Badge tone={data?.db === 'ok' ? 'success' : 'danger'}>{data?.db}</Badge></div>
          <div>Storage: <Badge tone="success">{data?.storage}</Badge> ({Math.round((data?.storage_used_bytes ?? 0) / 1024)} KB used)</div>
          <div>Active AI Providers: {(data?.ai_providers || []).join(', ') || 'None'}</div>
        </GlassCard>
      </div>
    </AdminLayout>
  );
};

export const AdminSettingsPage: React.FC = () => {
  const { pushToast } = useToast();
  const { data, refetch } = useQuery({ queryKey: ['admin-settings'], queryFn: () => adminService.settings() });
  const [globalCap, setGlobalCap] = useState<string>('');

  return (
    <AdminLayout>
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-strong">Platform Settings & Kill Switches</h1>
        <GlassCard strong className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-semibold text-strong">Global AI Enabled</p>
              <p className="text-xs text-muted">Kill switch immediately pauses all AI calls platform-wide.</p>
            </div>
            <Button
              variant={data?.ai_enabled ? 'danger' : 'accent'}
              size="sm"
              onClick={async () => {
                await adminService.updateSettings({ ai_enabled: !data?.ai_enabled });
                pushToast(`AI ${!data?.ai_enabled ? 'enabled' : 'disabled'}`, 'info');
                refetch();
              }}
            >
              {data?.ai_enabled ? 'Disable AI (Kill Switch)' : 'Enable AI'}
            </Button>
          </div>

          <div className="flex items-center justify-between border-t border-sky-200/70 pt-4">
            <div>
              <p className="font-semibold text-strong">Open New Registrations</p>
              <p className="text-xs text-muted">Controls whether new companies can register.</p>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={async () => {
                await adminService.updateSettings({ registration_open: !data?.registration_open });
                refetch();
              }}
            >
              {data?.registration_open ? 'Close Registration' : 'Open Registration'}
            </Button>
          </div>

          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await adminService.updateSettings({ global_daily_token_cap: Number(globalCap) });
              pushToast('Global daily cap updated', 'success');
              setGlobalCap('');
              refetch();
            }}
            className="flex gap-2 items-end border-t border-sky-200/70 pt-4"
          >
            <div className="flex-1">
              <Input
                label={`Global Daily Token Cap (current: ${data?.global_daily_token_cap ?? 400000})`}
                type="number"
                min={10000}
                required
                value={globalCap}
                onChange={(e) => setGlobalCap(e.target.value)}
              />
            </div>
            <Button type="submit">Update Cap</Button>
          </form>
        </GlassCard>
      </div>
    </AdminLayout>
  );
};

export const AdminActivityPage: React.FC = () => {
  const { data } = useQuery({ queryKey: ['admin-activity'], queryFn: () => adminService.activity() });
  return (
    <AdminLayout>
      <div className="space-y-4">
        <h1 className="text-2xl font-bold text-strong">Platform Audit Log</h1>
        <GlassCard strong className="space-y-2">
          {(data?.items || []).map((l: any) => (
            <div key={l.id} className="text-xs flex flex-wrap justify-between gap-2 py-2 border-b border-sky-100 last:border-0">
              <span className="font-mono font-semibold text-strong">{l.action}</span>
              <span className="text-muted">{l.actor_type} · {new Date(l.created_at).toLocaleString()}</span>
            </div>
          ))}
        </GlassCard>
      </div>
    </AdminLayout>
  );
};
