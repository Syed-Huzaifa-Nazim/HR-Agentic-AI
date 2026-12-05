import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Clock, Send, ShieldCheck } from 'lucide-react';
import { CandidateLayout } from '../../layouts/CandidateLayout';
import { portalService } from '../../services/interviewService';
import { useCountdown } from '../../hooks/useInterviewPolling';
import { useToast } from '../../context/ToastContext';
import { Badge, Button, GlassCard, TextArea } from '../../components/ui/Glass';

export const PortalPage: React.FC = () => {
  const { token } = useParams();
  const { pushToast } = useToast();

  const [info, setInfo] = useState<any>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [phase, setPhase] = useState<'loading' | 'consent' | 'chat' | 'complete'>('loading');
  const [messages, setMessages] = useState<{ role: 'interviewer' | 'candidate'; text: string }[]>([]);
  const [currentQ, setCurrentQ] = useState<{ id: string; seq: number; text: string } | null>(null);
  const [progress, setProgress] = useState<{ answered: number; estimated_total: number; remaining_seconds: number }>({
    answered: 0,
    estimated_total: 8,
    remaining_seconds: 900,
  });
  const [answer, setAnswer] = useState('');
  const [sending, setSending] = useState(false);
  const [aiPaused, setAiPaused] = useState(false);
  const [delSent, setDelSent] = useState(false);

  const { formatted: timerFormatted } = useCountdown(progress.remaining_seconds);

  useEffect(() => {
    if (!token) return;
    (async () => {
      try {
        const data = await portalService.getInfo(token);
        setInfo(data);
        if (['completed', 'report_ready'].includes(data.status)) {
          setPhase('complete');
          return;
        }
        if (data.requires_consent) {
          setPhase('consent');
          return;
        }
        const st = await portalService.state(token);
        if (st.completed) {
          setPhase('complete');
        } else if (st.current_question) {
          setMessages(st.transcript_tail || []);
          setCurrentQ(st.current_question);
          setProgress(st.progress);
          setPhase('chat');
        } else {
          setPhase('consent');
        }
      } catch (err: any) {
        setErrorMsg(err.message || 'This interview link is invalid or expired.');
      }
    })();
  }, [token]);

  const handleConsentAndStart = async () => {
    if (!token) return;
    setSending(true);
    try {
      await portalService.consent(token);
      const started = await portalService.start(token);
      const q = started.question || started.current_question;
      setCurrentQ(q);
      setMessages(started.transcript_tail || [{ role: 'interviewer', text: q.text }]);
      setProgress(started.progress);
      setPhase('chat');
    } catch (err: any) {
      pushToast(err.message || 'Could not start interview', 'error');
    } finally {
      setSending(false);
    }
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !currentQ || !answer.trim() || sending) return;
    const textToSend = answer.trim();
    const clientMsgId = `msg-${currentQ.id}-${Date.now()}`;
    setSending(true);
    setAiPaused(false);
    try {
      setMessages((m) => [...m, { role: 'candidate', text: textToSend }]);
      setAnswer('');
      const res = await portalService.answer(token, currentQ.id, textToSend, clientMsgId);
      if (res.completed) {
        setPhase('complete');
      } else {
        setCurrentQ(res.next_question);
        setProgress(res.progress);
        setMessages((m) => [...m, { role: 'interviewer', text: res.next_question.text }]);
      }
    } catch (err: any) {
      if (err.code === 'AI_UNAVAILABLE') {
        setAiPaused(true);
        pushToast('The interviewer needs a short pause. Your progress is saved.', 'warning');
      } else {
        pushToast(err.message || 'Failed to submit answer', 'error');
      }
    } finally {
      setSending(false);
    }
  };

  if (errorMsg) {
    return (
      <CandidateLayout>
        <GlassCard strong className="text-center space-y-3 py-10">
          <h1 className="text-xl font-bold text-strong">Interview Link Unavailable</h1>
          <p className="text-sm text-body">{errorMsg}</p>
          <p className="text-xs text-muted">Please contact your recruiter to request a fresh interview link.</p>
        </GlassCard>
      </CandidateLayout>
    );
  }

  if (phase === 'loading') {
    return (
      <CandidateLayout>
        <GlassCard strong>Loading your interview session…</GlassCard>
      </CandidateLayout>
    );
  }

  if (phase === 'consent') {
    return (
      <CandidateLayout>
        <GlassCard strong className="space-y-5 overflow-hidden">
          <div className="-mx-5 -mt-5 h-1.5 bg-gradient-to-r from-sky-500 via-cyan-400 to-yellow-400 mb-2" />
          <div className="space-y-1.5">
            <Badge tone="sun">{info?.company_name}</Badge>
            <h1 className="text-2xl font-bold text-strong">
              Welcome, {info?.candidate_first_name} — {info?.job_title}
            </h1>
            <p className="text-sm text-muted">
              Estimated duration: {info?.duration_min} minutes · ~{info?.estimated_questions} questions · English or Roman Urdu accepted
            </p>
          </div>
          <div className="p-4 rounded-2xl bg-sky-50/85 border border-sky-200 text-sm text-strong space-y-2">
            <div className="flex items-center gap-2 font-semibold text-sky-900">
              <ShieldCheck className="h-4 w-4 text-sky-600" /> AI Screening Disclosure & Consent
            </div>
            <p className="text-body">{info?.ai_disclosure_text}</p>
          </div>
          <Button onClick={handleConsentAndStart} variant="accent" disabled={sending} size="lg" className="w-full">
            {sending ? 'Preparing First Question…' : 'I Understand & Consent — Start Interview'}
          </Button>
        </GlassCard>
      </CandidateLayout>
    );
  }

  if (phase === 'complete') {
    return (
      <CandidateLayout>
        <GlassCard strong className="text-center space-y-4 py-10">
          <Badge tone="success">Interview Completed</Badge>
          <h1 className="text-2xl font-bold text-strong">Thank you for your time!</h1>
          <p className="text-sm text-body max-w-md mx-auto">
            Your responses have been recorded for the hiring team at <strong>{info?.company_name}</strong>. A human recruiter will review everything and follow up.
          </p>
          {!delSent ? (
            <button
              onClick={async () => {
                if (!token) return;
                await portalService.requestDeletion(token, 'Candidate requested data deletion after session.');
                setDelSent(true);
              }}
              className="text-xs text-muted underline hover:text-strong"
            >
              Request data deletion
            </button>
          ) : (
            <p className="text-xs text-emerald-700 font-semibold">Deletion request notified to the hiring team.</p>
          )}
        </GlassCard>
      </CandidateLayout>
    );
  }

  const pct = Math.min(100, Math.round(((progress.answered + 1) / Math.max(1, progress.estimated_total)) * 100));

  return (
    <CandidateLayout>
      <div className="space-y-4">
        <GlassCard strong className="space-y-2.5 py-3.5 px-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-xs font-semibold text-strong">
              {info?.company_name} · {info?.job_title}
            </div>
            <div className="flex items-center gap-3 text-xs">
              <Badge tone="sun">
                Question {Math.min(progress.answered + 1, progress.estimated_total)} of ~{progress.estimated_total}
              </Badge>
              <span className="flex items-center gap-1 font-mono font-semibold text-strong">
                <Clock className="h-3.5 w-3.5 text-sky-600" /> {timerFormatted}
              </span>
            </div>
          </div>
          <div className="w-full h-1.5 rounded-full bg-sky-100 overflow-hidden">
            <div className="h-1.5 rounded-full bg-gradient-to-r from-sky-500 to-yellow-400 transition-all duration-300" style={{ width: `${pct}%` }} />
          </div>
        </GlassCard>

        {aiPaused && (
          <GlassCard strong className="border-l-4 border-l-amber-500 text-xs text-amber-900">
            The interviewer needs a short pause due to high demand. Your progress is saved — please try submitting again in a moment.
          </GlassCard>
        )}

        <GlassCard strong className="space-y-3 max-h-[460px] overflow-y-auto">
          {messages.map((m, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.22 }}
              className={`p-3.5 rounded-2xl text-sm max-w-[88%] whitespace-pre-wrap shadow-sm ${
                m.role === 'interviewer'
                  ? 'bg-sky-50/95 text-strong mr-auto border border-sky-200'
                  : 'bg-gradient-to-r from-sky-500 to-cyan-500 text-white ml-auto'
              }`}
            >
              {m.text}
            </motion.div>
          ))}
          {sending && (
            <div className="p-3 rounded-2xl bg-yellow-50/90 border border-yellow-200 text-xs font-medium text-slate-800 w-48 flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-sky-500 animate-ping" />
              Interviewer is reviewing…
            </div>
          )}
        </GlassCard>

        <GlassCard strong>
          <form onSubmit={handleSend} className="space-y-3">
            <TextArea
              rows={3}
              maxLength={2000}
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Write your response with specific tools, your personal role, and measurable outcomes (English or Roman Urdu)…"
              aria-label="Interview answer"
            />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs text-muted">{answer.length} / 2,000 characters</span>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={async () => {
                    if (!token) return;
                    await portalService.endEarly(token, 'Candidate ended session');
                    setPhase('complete');
                  }}
                >
                  End Early
                </Button>
                <Button type="submit" variant="accent" disabled={sending || !answer.trim()}>
                  <Send className="h-4 w-4" /> Send Answer
                </Button>
              </div>
            </div>
          </form>
        </GlassCard>
      </div>
    </CandidateLayout>
  );
};
