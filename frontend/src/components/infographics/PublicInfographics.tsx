import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  Brain,
  CheckCircle2,
  Cpu,
  EyeOff,
  FileSearch,
  GitBranch,
  Layers,
  Lock,
  MessageSquare,
  Scale,
  ShieldCheck,
  Sparkles,
  Target,
  UserCheck,
  XCircle,
} from 'lucide-react';
import { Badge, GlassCard } from '../ui/Glass';

/**
 * 1. Before vs After Visual Comparison Infographic
 */
export const BeforeAfterInfographic: React.FC = () => (
  <GlassCard strong className="p-6 md:p-8 space-y-6">
    <div className="text-center space-y-2">
      <Badge tone="sun">Why Screening Needs Evidence</Badge>
      <h2 className="text-2xl md:text-3xl font-bold text-strong">
        From Black-Box Guesswork to Quoted Proof
      </h2>
    </div>

    <div className="grid lg:grid-cols-11 gap-4 items-center">
      {/* Traditional */}
      <div className="lg:col-span-5 rounded-2xl p-5 bg-slate-100/80 dark:bg-slate-900/60 border border-slate-300/70 space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
            Traditional Screening
          </span>
          <XCircle className="h-4 w-4 text-red-500" />
        </div>
        {[
          ['Keyword Bingo', 'Resumes ranked by buzzwords, not real depth'],
          ['Generic Q&A', 'Static scripts miss inflated or vague claims'],
          ['Opaque Score', '"72/100 Fit" with zero verbatim proof'],
          ['Unchecked Bias', 'Names, universities & prestige leak into scoring'],
        ].map(([title, sub]) => (
          <div key={title} className="p-2.5 rounded-xl bg-white/80 dark:bg-slate-800/70 border border-slate-200/80 text-xs">
            <p className="font-semibold text-strong">{title}</p>
            <p className="text-muted">{sub}</p>
          </div>
        ))}
      </div>

      {/* Animated Flow Arrow */}
      <div className="lg:col-span-1 flex lg:flex-col items-center justify-center gap-2 py-2">
        <motion.div
          animate={{ x: [0, 5, 0] }}
          transition={{ duration: 1.8, repeat: Infinity, ease: 'easeInOut' }}
          className="h-10 w-10 rounded-full bg-gradient-to-br from-sky-500 to-yellow-400 text-slate-950 flex items-center justify-center shadow-md"
        >
          <ArrowRight className="h-5 w-5 lg:rotate-0 rotate-90" />
        </motion.div>
        <span className="text-[10px] font-bold uppercase tracking-wider text-sky-700 dark:text-sky-300">
          Upgraded
        </span>
      </div>

      {/* ClaimVerify AI */}
      <div className="lg:col-span-5 rounded-2xl p-5 bg-gradient-to-br from-sky-50/90 via-white/85 to-yellow-50/90 dark:from-sky-950/60 dark:to-slate-900/70 border border-sky-300/80 space-y-3 shadow-sm">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold uppercase tracking-wider text-sky-800 dark:text-sky-300">
            ClaimVerify AI
          </span>
          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
        </div>
        {[
          ['Claim Extraction', 'Top 15 resume claims extracted once into structured targets'],
          ['Adaptive Follow-Ups', 'Vague answers trigger specific probes; conflicts ask to clarify'],
          ['100% Quote-Linked', 'Every verified badge links directly to a real candidate quote'],
          ['Redacted View', 'PII, schools & employer names scrubbed before evaluation'],
        ].map(([title, sub]) => (
          <div key={title} className="p-2.5 rounded-xl bg-white/90 dark:bg-slate-800/80 border border-sky-200/80 text-xs">
            <p className="font-semibold text-strong">{title}</p>
            <p className="text-body">{sub}</p>
          </div>
        ))}
      </div>
    </div>
  </GlassCard>
);

/**
 * 2. Connected 4-Stage Visual Pipeline Infographic
 */
export const WorkflowPipelineInfographic: React.FC = () => {
  const stages = [
    {
      num: '01',
      title: 'Parse Once',
      metric: '≤ 6K tokens',
      icon: FileSearch,
      pill: 'Magic-byte & OCR check',
      desc: 'PDF/DOCX parsed in Python; experience & gaps computed deterministically.',
    },
    {
      num: '02',
      title: 'Plan & Link',
      metric: '4–8 areas',
      icon: Target,
      pill: '256-bit single-use token',
      desc: 'Prioritizes top-3 claims + JD gaps; issues SHA-256 expiring link.',
    },
    {
      num: '03',
      title: 'Adaptive Probe',
      metric: '1 call / turn',
      icon: MessageSquare,
      pill: 'Live Claim Map (3s)',
      desc: 'AI disclosure consent gate -> adaptive follow-ups -> quote verification.',
    },
    {
      num: '04',
      title: 'Human Decision',
      metric: '100% cited',
      icon: UserCheck,
      pill: 'Advisory bands only',
      desc: 'Deterministic competency scores + evidence trail; recruiter decides.',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="text-center space-y-2">
        <Badge tone="info">End-to-End Pipeline</Badge>
        <h2 className="text-2xl md:text-3xl font-bold text-strong">
          How Every Screening Runs in 4 Visual Stages
        </h2>
      </div>

      <div className="relative">
        {/* Animated horizontal SVG connector on desktop */}
        <svg
          className="hidden lg:block absolute top-14 left-12 right-12 w-[calc(100%-6rem)] h-6 pointer-events-none"
          viewBox="0 0 1000 24"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="pipeGrad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#0ea5e9" />
              <stop offset="50%" stopColor="#facc15" />
              <stop offset="100%" stopColor="#0284c7" />
            </linearGradient>
          </defs>
          <line x1="0" y1="12" x2="1000" y2="12" stroke="rgba(14,165,233,0.22)" strokeWidth="3" />
          <motion.line
            x1="0"
            y1="12"
            x2="1000"
            y2="12"
            stroke="url(#pipeGrad)"
            strokeWidth="3"
            strokeDasharray="14 10"
            animate={{ strokeDashoffset: [0, -48] }}
            transition={{ duration: 2.2, repeat: Infinity, ease: 'linear' }}
          />
        </svg>

        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-4 relative z-10">
          {stages.map((s, idx) => {
            const Icon = s.icon;
            return (
              <motion.div
                key={s.num}
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.2 }}
                transition={{ duration: 0.35, delay: idx * 0.08 }}
              >
                <GlassCard strong interactive className="h-full flex flex-col justify-between space-y-4">
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="h-11 w-11 rounded-2xl bg-gradient-to-br from-sky-400 to-yellow-300 text-slate-950 flex items-center justify-center shadow-md">
                        <Icon className="h-5 w-5" />
                      </span>
                      <span className="px-2.5 py-1 rounded-full text-xs font-mono font-bold bg-sky-100 text-sky-900 border border-sky-200">
                        {s.num} · {s.metric}
                      </span>
                    </div>
                    <h3 className="text-base font-bold text-strong">{s.title}</h3>
                    <p className="text-xs text-body leading-relaxed">{s.desc}</p>
                  </div>
                  <div className="pt-2 border-t border-sky-200/60">
                    <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-sky-800 dark:text-sky-300">
                      <Sparkles className="h-3 w-3 text-amber-500" />
                      {s.pill}
                    </span>
                  </div>
                </GlassCard>
              </motion.div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

/**
 * 3. Deterministic Claim Rules Visual Flowchart Infographic
 */
export const ClaimRulesInfographic: React.FC = () => {
  const [activeRule, setActiveRule] = useState<'verified' | 'weak' | 'clarify'>('verified');

  const ruleDetails = {
    verified: {
      badge: 'VERIFIED',
      tone: 'success' as const,
      title: 'Requires 3 Deterministic Checks in Python',
      checks: [
        'Verbatim substring quote confirmed inside candidate answer',
        'At least 2 distinct signals (e.g., concrete_numbers + named_tools + own_role_stated)',
        'Anti-restatement check: Jaccard overlap with resume sentence < 0.80',
      ],
    },
    weak: {
      badge: 'WEAK',
      tone: 'sun' as const,
      title: 'Automatic Downgrade Guardrail',
      checks: [
        'Triggered if answer is vague, generic, or omits concrete tools/metrics',
        'Triggered automatically if candidate merely repeats resume text verbatim',
        'Controller automatically schedules up to 2 adaptive follow-ups for specifics',
      ],
    },
    clarify: {
      badge: 'Needs clarification',
      tone: 'danger' as const,
      title: 'Two-Step Fairness Protection',
      checks: [
        'A single weak answer NEVER triggers a contradiction status',
        'First discrepancy sets needs_clarification=true & forces a polite CLARIFY turn',
        'Only marked inconsistent if discrepancy remains after clarification — never labeled "dishonest"',
      ],
    },
  };

  const active = ruleDetails[activeRule];

  return (
    <GlassCard strong className="p-6 md:p-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <Badge tone="sun">Signature Innovation</Badge>
          <h2 className="text-2xl font-bold text-strong">How Python Enforces Claim Truth</h2>
          <p className="text-xs text-muted">The LLM proposes; deterministic Python code verifies quotes, signals, and rules.</p>
        </div>
        <div className="flex flex-wrap gap-1.5 bg-sky-100/80 p-1.5 rounded-full border border-sky-200">
          {(
            [
              ['verified', 'Verified Path'],
              ['weak', 'Downgrade Path'],
              ['clarify', 'Clarification Guard'],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setActiveRule(key)}
              className={`px-3 py-1 rounded-full text-xs font-semibold transition ${
                activeRule === key
                  ? 'bg-gradient-to-r from-sky-500 to-cyan-500 text-white shadow-sm'
                  : 'text-body hover:text-strong'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Visual Gate Diagram */}
      <div className="grid md:grid-cols-4 gap-3 items-stretch">
        {[
          { icon: Brain, label: '1. LLM Proposal', val: 'Proposes status + signals' },
          { icon: FileSearch, label: '2. Quote Check', val: 'quote ⊂ answer_text' },
          { icon: GitBranch, label: '3. Signal & Overlap', val: '≥ 2 signals & Jaccard < 0.8' },
          { icon: ShieldCheck, label: '4. Final State', val: active.badge },
        ].map((step, i) => {
          const Icon = step.icon;
          const isLast = i === 3;
          return (
            <div
              key={step.label}
              className={`p-4 rounded-2xl border flex flex-col justify-between gap-2 ${
                isLast
                  ? 'bg-gradient-to-br from-sky-100/90 to-yellow-100/90 border-sky-300'
                  : 'bg-white/80 dark:bg-slate-900/50 border-sky-200/70'
              }`}
            >
              <div className="flex items-center justify-between">
                <Icon className="h-4 w-4 text-sky-700" />
                <span className="text-[10px] font-bold uppercase text-muted">Gate {i + 1}</span>
              </div>
              <div className="text-xs font-bold text-strong">{step.label}</div>
              <div className="text-xs text-body font-medium">{step.val}</div>
            </div>
          );
        })}
      </div>

      <motion.div
        key={activeRule}
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
        className="p-4 rounded-2xl bg-white/80 dark:bg-slate-900/50 border border-sky-200 space-y-2.5"
      >
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-strong">{active.title}</h3>
          <Badge tone={active.tone}>{active.badge}</Badge>
        </div>
        <ul className="grid md:grid-cols-3 gap-2.5 text-xs text-body">
          {active.checks.map((c) => (
            <li key={c} className="p-2.5 rounded-xl bg-sky-50/80 dark:bg-slate-800/60 border border-sky-100">
              {c}
            </li>
          ))}
        </ul>
      </motion.div>
    </GlassCard>
  );
};

/**
 * 4. Token Optimization & Budget Economy Infographic
 */
export const TokenEconomyInfographic: React.FC = () => {
  const breakdown = [
    { label: 'Resume Extraction (1x)', tokens: 6000, pct: 11 },
    { label: 'JD Analysis (Cached)', tokens: 3400, pct: 6 },
    { label: 'Interview Plan', tokens: 4200, pct: 8 },
    { label: '12 Adaptive Turns (Compact Slice)', tokens: 30000, pct: 57 },
    { label: 'Final Narrative Report', tokens: 6300, pct: 12 },
  ];

  return (
    <GlassCard strong className="p-6 md:p-8 space-y-6">
      <div className="grid lg:grid-cols-2 gap-8 items-center">
        <div className="space-y-4">
          <Badge tone="info">Token-Aware Architecture</Badge>
          <h2 className="text-2xl font-bold text-strong">
            62% Fewer Tokens via Compact Turn Slices
          </h2>
          <p className="text-sm text-body">
            Instead of re-sending full resumes and entire chat histories on every turn (<code className="font-mono text-sky-700">O(n²)</code>),
            ClaimVerify AI parses once and sends deterministic rolling summaries + active claims (<code className="font-mono text-sky-700">O(n)</code>).
          </p>
          <div className="grid grid-cols-2 gap-3 pt-1">
            <div className="p-3.5 rounded-2xl bg-sky-50/90 border border-sky-200">
              <div className="text-xs text-muted font-medium">Per Completed Interview</div>
              <div className="text-2xl font-bold text-sky-700">~53K tokens</div>
            </div>
            <div className="p-3.5 rounded-2xl bg-yellow-50/95 border border-yellow-300">
              <div className="text-xs text-muted font-medium">5-Scope Budget Gates</div>
              <div className="text-2xl font-bold text-slate-900">100% Guarded</div>
            </div>
          </div>
        </div>

        <div className="space-y-3">
          <div className="flex items-center justify-between text-xs font-semibold text-muted">
            <span>Token Budget Allocation Across Interview Lifecycle</span>
            <span>~53,000 total</span>
          </div>
          {breakdown.map((row, idx) => (
            <div key={row.label} className="space-y-1">
              <div className="flex justify-between text-xs font-semibold text-strong">
                <span>{row.label}</span>
                <span>~{row.tokens.toLocaleString()} tok</span>
              </div>
              <div className="h-2.5 w-full rounded-full bg-sky-100 overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  whileInView={{ width: `${Math.max(12, row.pct * 1.4)}%` }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.7, delay: idx * 0.08 }}
                  className="h-2.5 rounded-full bg-gradient-to-r from-sky-500 to-yellow-400"
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </GlassCard>
  );
};

/**
 * 5. Bias-Minimized Redaction Shield Infographic
 */
export const BiasShieldInfographic: React.FC = () => (
  <GlassCard strong className="p-6 md:p-8 space-y-6">
    <div className="text-center space-y-2">
      <Badge tone="sun">Responsible AI by Design</Badge>
      <h2 className="text-2xl font-bold text-strong">Bias-Minimized Evaluation Shield</h2>
      <p className="text-xs text-muted max-w-2xl mx-auto">
        Recruiters see full candidate details for coordination; the AI evaluator receives a scrubbed profile focused strictly on skills and verified actions.
      </p>
    </div>

    <div className="grid md:grid-cols-3 gap-4 items-center">
      <div className="p-4 rounded-2xl bg-white/80 dark:bg-slate-900/50 border border-slate-200 space-y-2">
        <div className="text-xs font-bold uppercase text-muted">Full Candidate Record</div>
        <div className="flex flex-wrap gap-1.5 text-xs">
          {['Name', 'Email & Phone', 'University Prestige', 'Employer Brand', 'Pronouns'].map((item) => (
            <span key={item} className="px-2 py-1 rounded-lg bg-red-50 text-red-800 border border-red-200 line-through">
              {item}
            </span>
          ))}
        </div>
      </div>

      <div className="flex flex-col items-center justify-center gap-2 text-center py-2">
        <div className="h-14 w-14 rounded-2xl bg-gradient-to-br from-sky-500 to-yellow-400 text-slate-950 flex items-center justify-center shadow-lg">
          <EyeOff className="h-6 w-6" />
        </div>
        <span className="text-xs font-bold text-strong">Redactor + Blocklist</span>
        <span className="text-[11px] text-muted">Protected topics filtered before prompt & post-check</span>
      </div>

      <div className="p-4 rounded-2xl bg-gradient-to-br from-sky-50/90 to-yellow-50/90 dark:from-sky-950/60 dark:to-slate-900/60 border border-sky-300 space-y-2">
        <div className="text-xs font-bold uppercase text-sky-800 dark:text-sky-300">AI Evaluator View</div>
        <div className="flex flex-wrap gap-1.5 text-xs">
          {['Normalized Skills', 'Years Experience', 'Company A / B', 'Degree Level', 'English & Roman Urdu Content'].map((item) => (
            <span key={item} className="px-2 py-1 rounded-lg bg-white text-sky-900 border border-sky-200 font-medium">
              {item}
            </span>
          ))}
        </div>
      </div>
    </div>
  </GlassCard>
);

export const KeyNumbersStrip: React.FC = () => {
  const items = [
    { big: '1 Call / Turn', sub: 'Merged generation + rubric scoring', Icon: Cpu },
    { big: '≤ 3 Seconds', sub: 'Live Claim Map refresh cadence', Icon: Layers },
    { big: '100% Quoted', sub: 'Every score linked to candidate words', Icon: Scale },
    { big: '0 Auto-Rejects', sub: 'Human recruiter holds final decision', Icon: Lock },
  ];
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      {items.map(({ big, sub, Icon }) => (
        <GlassCard key={big} strong interactive className="text-center space-y-1.5 py-5">
          <div className="mx-auto h-9 w-9 rounded-xl bg-gradient-to-br from-sky-400/30 to-yellow-300/45 flex items-center justify-center text-sky-800 dark:text-sky-300">
            <Icon className="h-4 w-4" />
          </div>
          <div className="text-lg font-bold text-strong">{big}</div>
          <div className="text-xs text-muted">{sub}</div>
        </GlassCard>
      ))}
    </div>
  );
};
