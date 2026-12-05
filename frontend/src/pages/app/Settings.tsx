import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { AppLayout } from '../../layouts/AppLayout';
import { companySettingsService } from '../../services/adminService';
import { useToast } from '../../context/ToastContext';
import { Badge, Button, GlassCard, Input } from '../../components/ui/Glass';

export const SettingsPage: React.FC = () => {
  const { pushToast } = useToast();
  const [newName, setNewName] = useState('');
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<'recruiter' | 'hr_manager'>('recruiter');
  const [inviteLink, setInviteLink] = useState('');

  const { data: company, refetch: refetchComp } = useQuery({
    queryKey: ['company-me'],
    queryFn: () => companySettingsService.me(),
  });
  const { data: team, refetch: refetchTeam } = useQuery({
    queryKey: ['company-team'],
    queryFn: () => companySettingsService.team(),
  });
  const { data: usage } = useQuery({
    queryKey: ['company-usage'],
    queryFn: () => companySettingsService.usage(),
  });

  const pct = Math.min(
    100,
    Math.round(((company?.usage_summary?.monthly_tokens_used ?? 0) / (company?.limits?.monthly_token_budget ?? 300000)) * 100)
  );

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-strong">Company Settings & Usage</h1>
          <p className="text-sm text-muted">Manage workspace name, team roles, and monthly AI token allowance.</p>
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          <GlassCard strong className="space-y-4">
            <h2 className="text-base font-semibold text-strong">Workspace Profile</h2>
            <p className="text-sm text-body">
              Current name: <strong>{company?.name}</strong> · Plan: <Badge tone="sun">{company?.plan}</Badge>
            </p>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                try {
                  await companySettingsService.updateName(newName);
                  pushToast('Company name updated', 'success');
                  setNewName('');
                  refetchComp();
                } catch (err: any) {
                  pushToast(err.message, 'error');
                }
              }}
              className="flex gap-2 items-end"
            >
              <div className="flex-1">
                <Input label="Rename Company" minLength={2} required value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="New company name" />
              </div>
              <Button type="submit">Save</Button>
            </form>
          </GlassCard>

          <GlassCard strong className="space-y-3">
            <h2 className="text-base font-semibold text-strong">Monthly AI Token Allowance</h2>
            <div className="text-2xl font-bold bg-gradient-to-r from-sky-600 to-amber-500 bg-clip-text text-transparent">
              {(company?.usage_summary?.monthly_tokens_used ?? 0).toLocaleString()} / {(company?.limits?.monthly_token_budget ?? 300000).toLocaleString()} tokens
            </div>
            <div className="w-full h-2.5 rounded-full bg-sky-100 overflow-hidden">
              <div className="h-2.5 rounded-full bg-gradient-to-r from-sky-500 to-yellow-400 transition-all" style={{ width: `${pct}%` }} />
            </div>
            <p className="text-xs text-muted">
              Resumes uploaded: {company?.usage_summary?.resumes_uploaded ?? 0} / {company?.limits?.max_resumes ?? 100} ·
              Total AI calls (30d): {usage?.total_calls ?? 0} · Shadow cost: ${usage?.shadow_cost_usd ?? 0}
            </p>
          </GlassCard>
        </div>

        <GlassCard strong className="space-y-4">
          <h2 className="text-base font-semibold text-strong">Team Members</h2>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              try {
                const res = await companySettingsService.invite(inviteEmail, inviteRole);
                setInviteLink(res.invite_link);
                setInviteEmail('');
                pushToast('Invite created', 'success');
                refetchTeam();
              } catch (err: any) {
                pushToast(err.message, 'error');
              }
            }}
            className="grid md:grid-cols-3 gap-3 items-end"
          >
            <Input label="Colleague Email" type="email" required value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} placeholder="colleague@example.com" />
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-semibold text-strong">Role</label>
              <select value={inviteRole} onChange={(e) => setInviteRole(e.target.value as any)} className="rounded-[12px] border border-sky-200/80 bg-white/85 px-3.5 py-2.5 text-sm text-strong">
                <option value="recruiter">Recruiter</option>
                <option value="hr_manager">HR Manager</option>
              </select>
            </div>
            <Button type="submit" variant="accent">Create Invite Link</Button>
          </form>

          {inviteLink && (
            <div className="p-3 rounded-xl bg-sky-50 border border-sky-200 text-xs text-strong break-all">
              Shareable invite link: <code>{inviteLink}</code>
            </div>
          )}

          <div className="space-y-2">
            {(team?.items || []).map((m: any) => (
              <div key={m.id} className="flex items-center justify-between p-3 rounded-xl bg-white/75 border border-sky-100 text-sm">
                <div>
                  <p className="font-semibold text-strong">{m.full_name || m.email}</p>
                  <p className="text-xs text-muted">{m.email}</p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge tone="info">{m.role}</Badge>
                  <Badge tone={m.status === 'active' ? 'success' : 'danger'}>{m.status}</Badge>
                </div>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>
    </AppLayout>
  );
};
