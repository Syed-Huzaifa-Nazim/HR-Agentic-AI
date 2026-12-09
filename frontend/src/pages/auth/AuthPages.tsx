import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { PublicLayout } from '../../layouts/PublicLayout';
import { Badge, Button, GlassCard, Input } from '../../components/ui/Glass';
import { authService, type PendingInvite } from '../../services/authService';
import { isDevAuthEnabled, supabase } from '../../services/supabaseClient';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [devName, setDevName] = useState('Demo Recruiter');
  const [devRole, setDevRole] = useState<'user' | 'platform_admin'>('user');
  const [loading, setLoading] = useState(false);
  const { refreshMe } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      if (isDevAuthEnabled) {
        const me = await authService.devLogin(email, devName, devRole);
        await refreshMe();
        if (me.memberships.length === 0) {
          navigate('/complete-registration');
        } else if (me.platform_role === 'platform_admin') {
          navigate('/admin');
        } else {
          navigate('/app/dashboard');
        }
        return;
      }
      const { error } = await supabase.auth.signInWithPassword({ email, password });
      if (error) throw error;
      await refreshMe();
      navigate('/app/dashboard');
    } catch (err: any) {
      pushToast(err.message || 'Sign-in failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <PublicLayout>
      <div className="max-w-md mx-auto px-4 pt-12">
        <GlassCard strong className="space-y-5 overflow-hidden">
          <div className="-mx-5 -mt-5 h-1.5 bg-gradient-to-r from-sky-500 via-cyan-400 to-yellow-400 mb-2" />
          <div className="space-y-1">
            {isDevAuthEnabled && <Badge tone="sun">Local Dev Auth Active</Badge>}
            <h1 className="text-2xl font-bold text-strong">Welcome back</h1>
            <p className="text-sm text-muted">Sign in to manage jobs, candidates, and claim maps.</p>
          </div>
          <form onSubmit={handleSubmit} className="space-y-4">
            <Input label="Email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="recruiter@example.com" />
            {isDevAuthEnabled ? (
              <>
                <Input label="Display Name (Local Dev)" value={devName} onChange={(e) => setDevName(e.target.value)} />
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-semibold text-strong">Dev Role</label>
                  <select
                    value={devRole}
                    onChange={(e) => setDevRole(e.target.value as 'user' | 'platform_admin')}
                    className="rounded-[12px] border border-sky-200/80 bg-white/85 px-3.5 py-2.5 text-sm text-strong focus:border-sky-500 focus:outline-none"
                  >
                    <option value="user">Recruiter / Owner</option>
                    <option value="platform_admin">Platform Admin</option>
                  </select>
                </div>
              </>
            ) : (
              <Input label="Password" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} />
            )}
            <Button type="submit" variant="primary" disabled={loading} className="w-full">
              {loading ? 'Signing in…' : 'Sign In'}
            </Button>
          </form>
          <div className="flex items-center justify-between text-xs text-muted">
            <Link to="/forgot-password" className="hover:text-strong hover:underline">Forgot password?</Link>
            <Link to="/signup" className="text-sky-700 font-semibold hover:underline">Create account</Link>
          </div>
        </GlassCard>
      </div>
    </PublicLayout>
  );
};

const ROLE_LABELS: Record<PendingInvite['role'], string> = {
  hr_manager: 'HR Manager',
  recruiter: 'Recruiter',
};

export const SignUpPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const invitedEmail = searchParams.get('invited_email') ?? '';
  const inviteCompanyId = searchParams.get('company_id') ?? '';
  const isInvite = Boolean(invitedEmail && inviteCompanyId);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState(invitedEmail);
  const [password, setPassword] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [doneMessage, setDoneMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const { refreshMe } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      if (isDevAuthEnabled) {
        const me = await authService.devLogin(email, fullName);
        if (me.memberships.length === 0) {
          if (isInvite) {
            await authService.completeRegistration(undefined, inviteCompanyId);
          } else if (companyName.trim()) {
            await authService.completeRegistration(companyName.trim());
          }
        }
        await refreshMe();
        navigate('/app/dashboard');
        return;
      }
      const { error } = await supabase.auth.signUp({
        email,
        password,
        options: { data: { full_name: fullName } },
      });
      if (error) throw error;
      setDoneMessage(
        isInvite
          ? 'Check your email to confirm your account, then sign in to join your team.'
          : 'Check your email to confirm your account, then sign in to create your company.'
      );
    } catch (err: any) {
      pushToast(err.message || 'Sign-up failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <PublicLayout>
      <div className="max-w-md mx-auto px-4 pt-12">
        <GlassCard strong className="space-y-5 overflow-hidden">
          <div className="-mx-5 -mt-5 h-1.5 bg-gradient-to-r from-yellow-400 via-sky-400 to-cyan-500 mb-2" />
          <div className="space-y-1">
            {isDevAuthEnabled && <Badge tone="sun">Local Dev Registration</Badge>}
            <h1 className="text-2xl font-bold text-strong">Create your account</h1>
            <p className="text-sm text-muted">
              {isInvite
                ? 'You have been invited to join a team. Create your account with the invited email to continue.'
                : 'Launch evidence-linked screening for your hiring team.'}
            </p>
          </div>
          {doneMessage ? (
            <p className="text-sm text-emerald-700 font-semibold">{doneMessage}</p>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <Input label="Full Name" required value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Sara Khan" />
              <Input label="Work Email" type="email" required readOnly={isInvite} value={email} onChange={(e) => setEmail(e.target.value)} placeholder="sara@example.com" />
              {isDevAuthEnabled && isInvite ? null : isDevAuthEnabled ? (
                <Input label="Company Name" required value={companyName} onChange={(e) => setCompanyName(e.target.value)} placeholder="Acme Labs" />
              ) : (
                <Input label="Password (min 10 chars)" type="password" minLength={10} required value={password} onChange={(e) => setPassword(e.target.value)} />
              )}
              <Button type="submit" variant="accent" disabled={loading} className="w-full">
                {loading ? 'Creating…' : 'Get Started'}
              </Button>
            </form>
          )}
          <div className="text-xs text-muted text-center">
            Already have an account? <Link to="/login" className="text-sky-700 font-semibold hover:underline">Sign in</Link>
          </div>
        </GlassCard>
      </div>
    </PublicLayout>
  );
};

export const CompleteRegistrationPage: React.FC = () => {
  const [companyName, setCompanyName] = useState('');
  const [loading, setLoading] = useState(false);
  const [invites, setInvites] = useState<PendingInvite[]>([]);
  const { refreshMe } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  useEffect(() => {
    let active = true;
    authService
      .pendingInvites()
      .then((items) => {
        if (active) setInvites(items);
      })
      .catch(() => {
        // Invites are optional; fall back to the normal "create company" form.
      });
    return () => {
      active = false;
    };
  }, []);

  const finish = async () => {
    await refreshMe();
    navigate('/app/dashboard');
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await authService.completeRegistration(companyName);
      await finish();
    } catch (err: any) {
      pushToast(err.message || 'Could not create company', 'error');
    } finally {
      setLoading(false);
    }
  };

  const acceptInvite = async (invite: PendingInvite) => {
    setLoading(true);
    try {
      await authService.completeRegistration(undefined, invite.company_id);
      await finish();
    } catch (err: any) {
      pushToast(err.message || 'Could not join team', 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <PublicLayout>
      <div className="max-w-md mx-auto px-4 pt-12 space-y-4">
        {invites.length > 0 && (
          <GlassCard strong className="space-y-3">
            <h1 className="text-2xl font-bold text-strong">You have been invited</h1>
            <p className="text-sm text-muted">Join an existing team instead of creating a new workspace.</p>
            {invites.map((invite) => (
              <div key={invite.company_id} className="flex items-center justify-between gap-3">
                <div className="text-sm text-strong">
                  <span className="font-semibold">{invite.company_name}</span>
                  <span className="text-muted"> as {ROLE_LABELS[invite.role] ?? invite.role}</span>
                </div>
                <Button type="button" variant="primary" size="sm" disabled={loading} onClick={() => acceptInvite(invite)}>
                  Join Team
                </Button>
              </div>
            ))}
          </GlassCard>
        )}
        <GlassCard strong className="space-y-4">
          <h2 className="text-2xl font-bold text-strong">Create your company</h2>
          <p className="text-sm text-muted">Finish setup by naming your workspace.</p>
          <form onSubmit={submit} className="space-y-4">
            <Input label="Company Name" required minLength={2} maxLength={80} value={companyName} onChange={(e) => setCompanyName(e.target.value)} placeholder="Acme Recruiting" />
            <Button type="submit" variant="accent" disabled={loading} className="w-full">
              {loading ? 'Creating…' : 'Continue to Dashboard'}
            </Button>
          </form>
        </GlassCard>
      </div>
    </PublicLayout>
  );
};

export const ForgotPasswordPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const { pushToast } = useToast();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (!isDevAuthEnabled) {
        const { error } = await supabase.auth.resetPasswordForEmail(email, {
          redirectTo: ${window.location.origin}/reset-password,
        });
        if (error) throw error;
      }
      setSent(true);
    } catch (err: any) {
      pushToast(err.message || 'Reset failed', 'error');
    }
  };

  return (
    <PublicLayout>
      <div className="max-w-md mx-auto px-4 pt-12">
        <GlassCard strong className="space-y-4">
          <h1 className="text-2xl font-bold text-strong">Reset password</h1>
          {sent ? (
            <p className="text-sm text-emerald-700 font-medium">If an account matches that email, a reset link has been sent.</p>
          ) : (
            <form onSubmit={submit} className="space-y-4">
              <Input label="Email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
              <Button type="submit" className="w-full">Send Reset Link</Button>
            </form>
          )}
        </GlassCard>
      </div>
    </PublicLayout>
  );
};

export const ResetPasswordPage: React.FC = () => {
  const [password, setPassword] = useState('');
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (!isDevAuthEnabled) {
        const { error } = await supabase.auth.updateUser({ password });
        if (error) throw error;
      }
      pushToast('Password updated. Please sign in.', 'success');
      navigate('/login');
    } catch (err: any) {
      pushToast(err.message || 'Failed to update password', 'error');
    }
  };

  return (
    <PublicLayout>
      <div className="max-w-md mx-auto px-4 pt-12">
        <GlassCard strong className="space-y-4">
          <h1 className="text-2xl font-bold text-strong">Set new password</h1>
          <form onSubmit={submit} className="space-y-4">
            <Input label="New Password" type="password" minLength={10} required value={password} onChange={(e) => setPassword(e.target.value)} />
            <Button type="submit" className="w-full">Update Password</Button>
          </form>
        </GlassCard>
      </div>
    </PublicLayout>
  );
};
