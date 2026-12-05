import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { AnimatePresence, motion } from 'framer-motion';
import { Plus, Search, User } from 'lucide-react';
import { AppLayout } from '../../layouts/AppLayout';
import { candidateService } from '../../services/candidateService';
import { useToast } from '../../context/ToastContext';
import { Badge, Button, EmptyState, GlassCard, Input, SkeletonBlock } from '../../components/ui/Glass';
import { StaggerGrid, StaggerItem } from '../../components/ui/Motion';

export const CandidatesPage: React.FC = () => {
  const { pushToast } = useToast();
  const [q, setQ] = useState('');
  const [showAdd, setShowAdd] = useState(false);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [busy, setBusy] = useState(false);

  const { data, refetch, isLoading } = useQuery({
    queryKey: ['candidates', q],
    queryFn: () => candidateService.list({ q: q || undefined }),
  });

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await candidateService.create({ full_name: fullName, email: email || undefined, phone: phone || undefined });
      pushToast('Candidate added', 'success');
      setFullName('');
      setEmail('');
      setPhone('');
      setShowAdd(false);
      refetch();
    } catch (err: any) {
      pushToast(err.message || 'Failed to add candidate', 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-strong">Candidates</h1>
            <p className="text-sm text-muted">Add candidates, upload PDF/DOCX resumes, and inspect extracted claims.</p>
          </div>
          <Button variant={showAdd ? 'secondary' : 'accent'} onClick={() => setShowAdd((s) => !s)}>
            <Plus className="h-4 w-4" /> {showAdd ? 'Cancel' : 'Add Candidate'}
          </Button>
        </div>

        <AnimatePresence>
          {showAdd && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.22 }}
            >
              <GlassCard strong>
                <form onSubmit={handleAdd} className="grid md:grid-cols-3 gap-4 items-end">
                  <Input label="Full Name" required minLength={2} value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Alex Mercer" />
                  <Input label="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="alex@example.com" />
                  <Input label="Phone" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+1-555-0123" />
                  <div className="md:col-span-3">
                    <Button type="submit" disabled={busy}>{busy ? 'Saving…' : 'Save Candidate'}</Button>
                  </div>
                </form>
              </GlassCard>
            </motion.div>
          )}
        </AnimatePresence>

        <div className="relative max-w-sm">
          <Search className="h-4 w-4 text-sky-600 absolute left-3.5 top-3" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search by name or email…"
            className="w-full pl-10 pr-4 py-2.5 rounded-[14px] glass-strong text-sm text-strong focus:outline-none focus:ring-2 focus:ring-sky-400"
          />
        </div>

        {isLoading ? (
          <div className="space-y-3">
            <SkeletonBlock className="h-20" />
            <SkeletonBlock className="h-20" />
          </div>
        ) : (data?.items || []).length === 0 ? (
          <EmptyState title="No candidates yet" description="Add a candidate and upload their PDF or DOCX resume to extract claims." />
        ) : (
          <StaggerGrid className="grid gap-3">
            {data?.items.map((c) => (
              <StaggerItem key={c.id}>
                <Link to={`/app/candidates/${c.id}`}>
                  <GlassCard strong interactive className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-3.5">
                      <div className="h-11 w-11 rounded-2xl bg-gradient-to-br from-sky-400 to-yellow-300 text-slate-950 flex items-center justify-center shadow-sm">
                        <User className="h-5 w-5" />
                      </div>
                      <div>
                        <p className="font-semibold text-strong">{c.full_name}</p>
                        <p className="text-xs text-muted">{c.email || 'No email'}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge tone={c.latest_resume_status === 'ready' ? 'success' : 'sun'}>
                        Resume: {c.latest_resume_status || 'none'}
                      </Badge>
                      {c.latest_interview_status && (
                        <Badge tone="info">Interview: {c.latest_interview_status}</Badge>
                      )}
                    </div>
                  </GlassCard>
                </Link>
              </StaggerItem>
            ))}
          </StaggerGrid>
        )}
      </div>
    </AppLayout>
  );
};
