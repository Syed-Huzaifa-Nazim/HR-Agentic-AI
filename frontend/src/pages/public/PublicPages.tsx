import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  Cpu,
  FileCheck2,
  Lock,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { PublicLayout } from '../../layouts/PublicLayout';
import { Badge, Button, GlassCard, Input, TextArea } from '../../components/ui/Glass';
import { StaggerGrid, StaggerItem } from '../../components/ui/Motion';

export const HomePage: React.FC = () => {
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [previewTab, setPreviewTab] = useState<'strong' | 'thin'>('strong');

  const faqs = [
    {
      q: 'Does ClaimVerify AI make hiring or rejection decisions?',
      a: 'No. The platform outputs advisory bands, competency scores, and an evidence-linked Claim Verification Map. Human recruiters make every hiring decision.',
    },
    {
      q: 'What is the Claim Verification Map?',
      a: 'Every key statement from a candidate’s resume is tracked as UNVERIFIED, VERIFIED, WEAK, or Needs Clarification — always backed by verbatim quotes from the candidate’s own answers.',
    },
    {
      q: 'How is candidate bias minimized?',
      a: 'The AI evaluator receives a redacted profile excluding name, email, phone, gender, age, nationality, university names, and employer names.',
    },
    {
      q: 'Can candidates answer in Roman Urdu or Urdu?',
      a: 'Yes. Evaluators are instructed to assess technical and behavioral content only, never penalizing spelling, grammar, or non-native phrasing.',
    },
  ];

  return (
    <PublicLayout>
      <div className="max-w-6xl mx-auto px-4 pt-10 space-y-20">
        {/* Hero */}
        <section className="grid lg:grid-cols-2 gap-10 items-center">
          <div className="space-y-6">
            <Badge tone="sun" className="shadow-sm">
              <Sparkles className="h-3.5 w-3.5" /> Evidence-Linked First-Round Screening
            </Badge>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-strong leading-[1.12]">
              Verify resume claims with{' '}
              <span className="bg-gradient-to-r from-sky-600 via-cyan-600 to-amber-500 bg-clip-text text-transparent">
                quoted proof
              </span>
              , not guesswork.
            </h1>
            <p className="text-base md:text-lg text-body leading-relaxed">
              Upload a resume and job description. Our adaptive AI interviewer probes real experience and updates a live{' '}
              <strong className="text-strong">Claim Verification Map</strong> after every answer — giving recruiters an
              auditable report in minutes.
            </p>
            <div className="flex flex-wrap gap-3 pt-1">
              <Link to="/signup">
                <Button variant="accent" size="lg">
                  Try Now — Free <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/login">
                <Button variant="primary" size="lg">
                  Get Started
                </Button>
              </Link>
            </div>
            <div className="flex flex-wrap items-center gap-4 text-xs font-medium text-muted pt-1">
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-sky-500" /> Bias-minimized evaluation
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-yellow-400" /> Deterministic scoring
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-emerald-500" /> 100% quote-linked
              </span>
            </div>
          </div>

          {/* Interactive Liquid Glass Claim Map Preview */}
          <GlassCard strong interactive className="space-y-4 border-sky-200/90">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sky-200/70 pb-3">
              <span className="text-sm font-bold text-strong flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-500 animate-pulse" />
                Live Claim Verification Map
              </span>
              <div className="flex items-center gap-1 bg-sky-100/80 p-1 rounded-full border border-sky-200">
                <button
                  type="button"
                  onClick={() => setPreviewTab('strong')}
                  className={`px-2.5 py-0.5 rounded-full text-xs font-semibold transition ${
                    previewTab === 'strong' ? 'bg-white text-sky-900 shadow-sm' : 'text-muted'
                  }`}
                >
                  Supported (86/100)
                </button>
                <button
                  type="button"
                  onClick={() => setPreviewTab('thin')}
                  className={`px-2.5 py-0.5 rounded-full text-xs font-semibold transition ${
                    previewTab === 'thin' ? 'bg-yellow-300 text-slate-950 shadow-sm' : 'text-muted'
                  }`}
                >
                  Thin Claims (38/100)
                </button>
              </div>
            </div>

            <AnimatePresence mode="wait">
              {previewTab === 'strong' ? (
                <motion.div
                  key="strong"
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -8 }}
                  transition={{ duration: 0.22 }}
                  className="space-y-3 text-sm"
                >
                  <div className="p-3.5 rounded-2xl bg-emerald-50/85 border border-emerald-200 space-y-1">
                    <div className="flex justify-between items-center font-semibold text-strong">
                      <span>c1 · Migrated billing to AWS ECS (-30% cost)</span>
                      <Badge tone="success">VERIFIED</Badge>
                    </div>
                    <p className="text-xs italic text-body">
                      "I led the ECS Fargate migration using Terraform, cutting monthly compute spend by 30%."
                    </p>
                  </div>
                  <div className="p-3.5 rounded-2xl bg-sky-50/85 border border-sky-200 space-y-1">
                    <div className="flex justify-between items-center font-semibold text-strong">
                      <span>c2 · Mentored 3 junior engineers</span>
                      <Badge tone="success">VERIFIED</Badge>
                    </div>
                    <p className="text-xs italic text-body">
                      "I ran weekly architecture & PR reviews for 3 juniors, dropping incidents by 40%."
                    </p>
                  </div>
                </motion.div>
              ) : (
                <motion.div
                  key="thin"
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -8 }}
                  transition={{ duration: 0.22 }}
                  className="space-y-3 text-sm"
                >
                  <div className="p-3.5 rounded-2xl bg-yellow-50/90 border border-yellow-300 space-y-1">
                    <div className="flex justify-between items-center font-semibold text-strong">
                      <span>c1 · Managed Kubernetes clusters</span>
                      <Badge tone="sun">WEAK</Badge>
                    </div>
                    <p className="text-xs italic text-body">
                      "The team handled deployments using standard templates."
                    </p>
                  </div>
                  <div className="p-3.5 rounded-2xl bg-red-50/80 border border-red-200 space-y-1">
                    <div className="flex justify-between items-center font-semibold text-strong">
                      <span>c2 · Served 10M ML predictions/day</span>
                      <Badge tone="danger">Needs clarification</Badge>
                    </div>
                    <p className="text-xs text-muted">
                      Prior clarification asked; scale discrepancy surfaced for human follow-up.
                    </p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </GlassCard>
        </section>

        {/* How it works */}
        <section className="space-y-6">
          <div className="text-center space-y-2">
            <Badge tone="info">Workflow</Badge>
            <h2 className="text-2xl md:text-3xl font-bold text-strong">How It Works in 4 Steps</h2>
          </div>
          <StaggerGrid className="grid md:grid-cols-4 gap-4">
            {[
              { step: '01', title: 'Upload Resume & JD', desc: 'Parse PDF/DOCX once into structured claims and redacted evaluation views.' },
              { step: '02', title: 'Generate Plan & Link', desc: 'Prioritize top unverified claims and JD gaps; send a single-use expiring link.' },
              { step: '03', title: 'Adaptive AI Interview', desc: 'Candidate chats with transparent AI disclosure; follow-ups adapt per answer.' },
              { step: '04', title: 'Auditable Report', desc: 'Deterministic Python scoring with verbatim quotes and human decision controls.' },
            ].map((item) => (
              <StaggerItem key={item.step}>
                <GlassCard strong interactive className="h-full space-y-2.5">
                  <span className="inline-flex px-2.5 py-1 rounded-lg text-xs font-mono font-bold bg-gradient-to-r from-sky-500 to-yellow-400 text-slate-950 shadow-sm">
                    {item.step}
                  </span>
                  <h3 className="font-semibold text-strong">{item.title}</h3>
                  <p className="text-sm text-body">{item.desc}</p>
                </GlassCard>
              </StaggerItem>
            ))}
          </StaggerGrid>
        </section>

        {/* Core Features */}
        <section className="space-y-6">
          <div className="text-center space-y-2">
            <Badge tone="sun">Architecture</Badge>
            <h2 className="text-2xl md:text-3xl font-bold text-strong">Built for Trust & Auditability</h2>
          </div>
          <StaggerGrid className="grid md:grid-cols-3 gap-5">
            {[
              { icon: FileCheck2, title: 'Deterministic Claim Rules', desc: 'Python enforces quote integrity and prevents restated resume lines from verifying claims.' },
              { icon: Lock, title: 'Bias-Minimized View', desc: 'Evaluators never see candidate names, gender, age, universities, or employer prestige.' },
              { icon: Cpu, title: 'Token-Aware Budgets', desc: 'Parse once, send compact slices, and track every token across company and interview caps.' },
              { icon: MessageSquareText, title: 'One-Call Turn Engine', desc: 'Evaluation and adaptive next question happen in a single compact call with state persistence.' },
              { icon: ShieldCheck, title: 'Tenant Isolation & RLS', desc: 'Strict per-company scoping at both backend repository and Postgres RLS layers.' },
              { icon: CheckCircle2, title: 'Human-in-the-Loop', desc: 'Advisory scoring bands only — the platform never auto-rejects any candidate.' },
            ].map((f) => {
              const Icon = f.icon;
              return (
                <StaggerItem key={f.title}>
                  <GlassCard interactive className="h-full space-y-3">
                    <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-sky-400/30 to-yellow-300/45 border border-white flex items-center justify-center text-sky-700 dark:text-sky-300">
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="font-semibold text-strong">{f.title}</h3>
                    <p className="text-sm text-body">{f.desc}</p>
                  </GlassCard>
                </StaggerItem>
              );
            })}
          </StaggerGrid>
        </section>

        {/* FAQ */}
        <section className="max-w-3xl mx-auto space-y-4">
          <h2 className="text-2xl font-bold text-strong text-center">Frequently Asked Questions</h2>
          {faqs.map((item, idx) => (
            <GlassCard key={item.q} strong className="p-4">
              <button
                type="button"
                onClick={() => setOpenFaq(openFaq === idx ? null : idx)}
                className="w-full flex items-center justify-between text-left font-semibold text-strong"
              >
                <span>{item.q}</span>
                <ChevronDown className={`h-4 w-4 text-sky-600 transition-transform duration-200 ${openFaq === idx ? 'rotate-180' : ''}`} />
              </button>
              <AnimatePresence initial={false}>
                {openFaq === idx && (
                  <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    exit={{ opacity: 0, height: 0 }}
                    transition={{ duration: 0.22 }}
                    className="overflow-hidden"
                  >
                    <p className="mt-2.5 text-sm text-body">{item.a}</p>
                  </motion.div>
                )}
              </AnimatePresence>
            </GlassCard>
          ))}
        </section>

        {/* Final CTA */}
        <section>
          <GlassCard strong interactive className="text-center py-12 space-y-4 border-sky-300/70">
            <Badge tone="sun">Zero-Cost MVP Ready</Badge>
            <h2 className="text-2xl md:text-3xl font-bold text-strong">Ready to run evidence-linked screening?</h2>
            <p className="text-sm text-body max-w-xl mx-auto">
              Launch on the zero-cost MVP plan with full Claim Verification Maps, token tracking, and auditable reports.
            </p>
            <div className="pt-1">
              <Link to="/signup">
                <Button variant="accent" size="lg">
                  Create Free Workspace <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            </div>
          </GlassCard>
        </section>
      </div>
    </PublicLayout>
  );
};

export const FeaturesPage: React.FC = () => (
  <PublicLayout>
    <div className="max-w-5xl mx-auto px-4 pt-12 space-y-8">
      <div className="space-y-2">
        <Badge tone="info">Capabilities</Badge>
        <h1 className="text-3xl font-bold text-strong">Platform Features</h1>
      </div>
      <StaggerGrid className="grid md:grid-cols-2 gap-6">
        {[
          ['Claim Verification Map', 'Tracks every resume claim across UNVERIFIED, VERIFIED, WEAK, and Needs Clarification states with verbatim evidence.'],
          ['Adaptive Screening Chat', 'Single-question turn flow that follows up on vague answers and asks clarifying questions before flagging inconsistencies.'],
          ['Deterministic Scoring', 'Python computes all competency and overall scores directly from rubric evaluations so results are reproducible and auditable.'],
          ['Token Management', '5-scope budget gating, rolling summaries, and shadow cost forecasting built for free-tier sustainability.'],
        ].map(([t, d]) => (
          <StaggerItem key={t}>
            <GlassCard strong interactive className="h-full space-y-2">
              <h2 className="font-semibold text-strong">{t}</h2>
              <p className="text-sm text-body">{d}</p>
            </GlassCard>
          </StaggerItem>
        ))}
      </StaggerGrid>
    </div>
  </PublicLayout>
);

export const HowItWorksPage: React.FC = () => (
  <PublicLayout>
    <div className="max-w-4xl mx-auto px-4 pt-12 space-y-6">
      <h1 className="text-3xl font-bold text-strong">How ClaimVerify AI Works</h1>
      <GlassCard strong className="space-y-4 text-sm text-body leading-relaxed">
        <p>1. <strong className="text-strong">Parse Once:</strong> Resumes (PDF/DOCX) are validated via magic bytes, parsed in Python, and extracted once into structured claims plus a bias-minimized redacted profile.</p>
        <p>2. <strong className="text-strong">Plan & Link:</strong> The planner ensures your top unverified claims and job description gaps are covered, then issues a single-use SHA-256-hashed candidate portal link.</p>
        <p>3. <strong className="text-strong">Conduct & Verify:</strong> Candidates accept transparent AI disclosure, answer one question at a time, and every answer updates the Claim Verification Map under deterministic Python rules.</p>
        <p>4. <strong className="text-strong">Audit & Decide:</strong> Recruiters review competency scores, low-evidence flags, and verbatim quotes before recording their own human hiring decision.</p>
      </GlassCard>
    </div>
  </PublicLayout>
);

export const PricingPage: React.FC = () => (
  <PublicLayout>
    <div className="max-w-5xl mx-auto px-4 pt-12 space-y-8">
      <div className="text-center space-y-2">
        <Badge tone="sun">Transparent Quotas</Badge>
        <h1 className="text-3xl font-bold text-strong">Simple, Transparent Plans</h1>
        <p className="text-sm text-muted">MVP runs at $0/month. Paid tiers are coming soon.</p>
      </div>
      <StaggerGrid className="grid md:grid-cols-3 gap-6">
        {[
          { name: 'Free MVP', price: '$0', desc: '300K monthly tokens, up to 100 resumes, full Claim Verification Map.', cta: 'Get Started', active: true },
          { name: 'Growth', price: 'Coming Soon', desc: 'Zero-retention LLM tier, team workflows, PDF exports, higher quotas.', cta: 'Coming Soon', active: false },
          { name: 'Enterprise', price: 'Coming Soon', desc: 'SSO/SAML, ATS integrations, custom rubrics, self-hosted model support.', cta: 'Coming Soon', active: false },
        ].map((p) => (
          <StaggerItem key={p.name}>
            <GlassCard strong interactive className={`h-full flex flex-col justify-between space-y-5 ${p.active ? 'ring-2 ring-sky-400/70' : ''}`}>
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-strong text-lg">{p.name}</h2>
                  {p.active && <Badge tone="sun">Active</Badge>}
                </div>
                <p className="text-3xl font-bold bg-gradient-to-r from-sky-600 to-amber-500 bg-clip-text text-transparent">{p.price}</p>
                <p className="text-sm text-body">{p.desc}</p>
              </div>
              {p.active ? (
                <Link to="/signup"><Button variant="accent" className="w-full">{p.cta}</Button></Link>
              ) : (
                <Button variant="secondary" disabled className="w-full">{p.cta}</Button>
              )}
            </GlassCard>
          </StaggerItem>
        ))}
      </StaggerGrid>
    </div>
  </PublicLayout>
);

export const AboutPage: React.FC = () => (
  <PublicLayout>
    <div className="max-w-4xl mx-auto px-4 pt-12 space-y-4">
      <h1 className="text-3xl font-bold text-strong">About ClaimVerify AI</h1>
      <GlassCard strong className="space-y-3 text-sm text-body leading-relaxed">
        <p>ClaimVerify AI was built to make first-round technical and behavioral screening fairer, faster, and strictly grounded in evidence.</p>
        <p>Instead of opaque black-box AI scores, every rating and claim status links directly to the candidate’s own words — empowering human recruiters to make confident, informed decisions.</p>
      </GlassCard>
    </div>
  </PublicLayout>
);

export const ContactPage: React.FC = () => {
  const [sent, setSent] = useState(false);
  return (
    <PublicLayout>
      <div className="max-w-xl mx-auto px-4 pt-12 space-y-6">
        <h1 className="text-3xl font-bold text-strong">Contact Us</h1>
        <GlassCard strong className="space-y-4">
          {sent ? (
            <p className="text-sm text-emerald-700 font-semibold">Thank you! Your inquiry has been noted for our team.</p>
          ) : (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                setSent(true);
              }}
              className="space-y-4"
            >
              <Input label="Name" required placeholder="Your name" />
              <Input label="Work Email" type="email" required placeholder="you@company.com" />
              <TextArea label="Message" rows={4} required placeholder="Tell us about your hiring workflow..." />
              <Button variant="primary" type="submit">Send Message</Button>
            </form>
          )}
        </GlassCard>
      </div>
    </PublicLayout>
  );
};

export const LegalPage: React.FC<{ kind: 'privacy' | 'terms' }> = ({ kind }) => (
  <PublicLayout>
    <div className="max-w-4xl mx-auto px-4 pt-12 space-y-4">
      <h1 className="text-3xl font-bold text-strong">
        {kind === 'privacy' ? 'Privacy Policy (Draft — Legal Review Required)' : 'Terms of Service (Draft — Legal Review Required)'}
      </h1>
      <GlassCard strong className="space-y-3 text-sm text-body">
        <p className="font-semibold text-amber-700">Notice: Placeholder policy text — legal review required before commercial launch.</p>
        <p>Candidates are explicitly informed before starting an AI-assisted screening interview and may request data deletion via the candidate portal at any time.</p>
        <p>All scores and Claim Verification Map statuses are advisory aids; human recruiters make all employment decisions.</p>
      </GlassCard>
    </div>
  </PublicLayout>
);
