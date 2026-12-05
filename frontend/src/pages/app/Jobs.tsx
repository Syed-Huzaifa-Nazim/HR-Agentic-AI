import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { AnimatePresence, motion } from 'framer-motion';
import { Briefcase, Plus, Sparkles, Trash2 } from 'lucide-react';
import { AppLayout } from '../../layouts/AppLayout';
import { jobService } from '../../services/candidateService';
import { useToast } from '../../context/ToastContext';
import { Badge, Button, EmptyState, GlassCard, Input, SkeletonBlock, TextArea } from '../../components/ui/Glass';
import { StaggerGrid, StaggerItem } from '../../components/ui/Motion';

export const JobsPage: React.FC = () => {
  const { pushToast } = useToast();
  const { data, refetch, isLoading } = useQuery({
    queryKey: ['jobs'],
    queryFn: () => jobService.list(),
  });

  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [skillsText, setSkillsText] = useState('');
  const [difficulty, setDifficulty] = useState<'junior' | 'mid' | 'senior'>('mid');
  const [busy, setBusy] = useState(false);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const skills = skillsText.split(',').map((s) => s.trim()).filter(Boolean);
      const job = await jobService.create({ title, description, required_skills: skills, difficulty });
      await jobService.analyze(job.id);
      pushToast('Job created and analyzed', 'success');
      setTitle('');
      setDescription('');
      setSkillsText('');
      setShowForm(false);
      refetch();
    } catch (err: any) {
      pushToast(err.message || 'Failed to create job', 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-strong">Job Positions</h1>
            <p className="text-sm text-muted">Define role requirements and competency weights for screening.</p>
          </div>
          <Button variant={showForm ? 'secondary' : 'accent'} onClick={() => setShowForm((s) => !s)}>
            <Plus className="h-4 w-4" /> {showForm ? 'Cancel' : 'Create Job'}
          </Button>
        </div>

        <AnimatePresence>
          {showForm && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.22 }}
            >
              <GlassCard strong>
                <form onSubmit={handleCreate} className="space-y-4">
                  <div className="grid md:grid-cols-2 gap-4">
                    <Input label="Job Title" required minLength={3} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Senior Backend Engineer" />
                    <div className="flex flex-col gap-1.5">
                      <label className="text-xs font-semibold text-strong">Difficulty</label>
                      <select
                        value={difficulty}
                        onChange={(e) => setDifficulty(e.target.value as any)}
                        className="rounded-[12px] border border-sky-200/80 bg-white/85 px-3.5 py-2.5 text-sm text-strong"
                      >
                        <option value="junior">Junior</option>
                        <option value="mid">Mid</option>
                        <option value="senior">Senior</option>
                      </select>
                    </div>
                  </div>
                  <Input
                    label="Required Skills (comma-separated)"
                    value={skillsText}
                    onChange={(e) => setSkillsText(e.target.value)}
                    placeholder="Python, FastAPI, PostgreSQL, AWS ECS"
                  />
                  <TextArea
                    label="Job Description (min 50 chars)"
                    required
                    minLength={50}
                    rows={4}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Describe core responsibilities, architecture expectations, and impact..."
                  />
                  <Button type="submit" disabled={busy}>
                    {busy ? 'Creating & Analyzing…' : 'Create & Analyze JD'}
                  </Button>
                </form>
              </GlassCard>
            </motion.div>
          )}
        </AnimatePresence>

        {isLoading ? (
          <div className="space-y-3">
            <SkeletonBlock className="h-28" />
            <SkeletonBlock className="h-28" />
          </div>
        ) : (data?.items || []).length === 0 ? (
          <EmptyState
            title="No job positions yet"
            description="Create your first job position so the AI planner can map resume claims against role competencies."
          />
        ) : (
          <StaggerGrid className="grid gap-4">
            {data?.items.map((job) => (
              <StaggerItem key={job.id}>
                <GlassCard strong interactive className="space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="h-8 w-8 rounded-xl bg-gradient-to-br from-sky-400/30 to-yellow-300/40 flex items-center justify-center text-sky-800">
                          <Briefcase className="h-4 w-4" />
                        </span>
                        <h2 className="text-lg font-semibold text-strong">{job.title}</h2>
                        <Badge tone="info">{job.difficulty}</Badge>
                        <Badge tone={job.status === 'open' ? 'sun' : 'neutral'}>{job.status}</Badge>
                      </div>
                      <p className="mt-1.5 text-sm text-body line-clamp-2">{job.description}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={async () => {
                          await jobService.analyze(job.id);
                          pushToast('JD analysis refreshed', 'success');
                          refetch();
                        }}
                      >
                        <Sparkles className="h-3.5 w-3.5 text-amber-500" /> Analyze JD
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={async () => {
                          await jobService.remove(job.id);
                          refetch();
                        }}
                      >
                        <Trash2 className="h-4 w-4 text-red-600" />
                      </Button>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {job.required_skills.map((sk) => (
                      <Badge key={sk} tone="info">{sk}</Badge>
                    ))}
                  </div>
                  {job.jd_analysis?.competencies && (
                    <div className="pt-2.5 border-t border-sky-200/60 flex flex-wrap gap-3 text-xs text-muted">
                      {job.jd_analysis.competencies.map((c) => (
                        <span key={c.name} className="px-2 py-0.5 rounded-md bg-yellow-100/70 text-slate-900 font-medium">
                          {c.name} ({Math.round(c.weight * 100)}%)
                        </span>
                      ))}
                    </div>
                  )}
                </GlassCard>
              </StaggerItem>
            ))}
          </StaggerGrid>
        )}
      </div>
    </AppLayout>
  );
};
