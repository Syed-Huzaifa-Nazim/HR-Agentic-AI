import React, { useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { AlertTriangle, CheckCircle2, ChevronDown, Circle, FileSearch, HelpCircle } from 'lucide-react';
import type { ClaimItem, ClaimStatus } from '../../types/api';
import { Badge, GlassCard } from '../ui/Glass';

export const ClaimStatusBadge: React.FC<{ status: ClaimStatus; displayStatus?: string }> = ({
  status,
  displayStatus,
}) => {
  if (status === 'VERIFIED') {
    return (
      <Badge tone="success">
        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
        VERIFIED
      </Badge>
    );
  }
  if (status === 'WEAK') {
    return (
      <Badge tone="sun">
        <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
        WEAK
      </Badge>
    );
  }
  if (status === 'CONTRADICTION') {
    return (
      <Badge tone="danger">
        <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />
        {displayStatus || 'Needs clarification'}
      </Badge>
    );
  }
  return (
    <Badge tone="info">
      <Circle className="h-3.5 w-3.5" aria-hidden="true" />
      UNVERIFIED
    </Badge>
  );
};

export const ClaimMap: React.FC<{ claims: ClaimItem[]; title?: string }> = ({
  claims,
  title = 'Live Claim Verification Map',
}) => {
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const counts = {
    VERIFIED: claims.filter((c) => c.status === 'VERIFIED').length,
    WEAK: claims.filter((c) => c.status === 'WEAK').length,
    CONTRADICTION: claims.filter((c) => c.status === 'CONTRADICTION').length,
    UNVERIFIED: claims.filter((c) => c.status === 'UNVERIFIED').length,
  };

  return (
    <GlassCard strong className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-sky-200/70">
        <h2 className="text-base font-semibold text-strong flex items-center gap-2">
          <span className="h-7 w-7 rounded-lg bg-gradient-to-br from-sky-400 to-yellow-300 flex items-center justify-center text-slate-950 shadow-sm">
            <FileSearch className="h-4 w-4" />
          </span>
          {title}
        </h2>
        <div className="flex flex-wrap gap-1.5 text-xs">
          <Badge tone="success">{counts.VERIFIED} Verified</Badge>
          <Badge tone="sun">{counts.WEAK} Weak</Badge>
          <Badge tone="danger">{counts.CONTRADICTION} Needs clarification</Badge>
          <Badge tone="info">{counts.UNVERIFIED} Unverified</Badge>
        </div>
      </div>

      {claims.length === 0 ? (
        <p className="text-sm text-muted">No resume claims extracted yet.</p>
      ) : (
        <div className="space-y-3">
          {claims.map((claim, idx) => {
            const expanded = selectedId === claim.id;
            const latestEv = claim.evidence?.[claim.evidence.length - 1];
            return (
              <motion.div
                key={claim.id}
                layout
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.28, delay: Math.min(idx * 0.04, 0.3) }}
                className="rounded-[16px] border border-sky-200/80 bg-white/75 dark:bg-slate-900/60 p-4 space-y-2.5 shadow-sm hover:border-sky-400/70 transition"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono font-bold px-2 py-0.5 rounded-md bg-sky-100 text-sky-900 border border-sky-200">
                        {claim.key || claim.claim_key}
                      </span>
                      {claim.category && (
                        <span className="text-[11px] uppercase tracking-wider font-semibold text-muted">
                          {claim.category}
                        </span>
                      )}
                    </div>
                    <p className="text-sm font-semibold text-strong">{claim.statement}</p>
                  </div>
                  <ClaimStatusBadge status={claim.status} displayStatus={claim.display_status} />
                </div>

                {(claim.reason || claim.status_reason) && (
                  <p className="text-xs text-body">{claim.reason || claim.status_reason}</p>
                )}

                {latestEv && (
                  <blockquote className="border-l-2 border-yellow-400 bg-yellow-50/60 dark:bg-yellow-900/20 rounded-r-lg px-3 py-1.5 text-xs italic text-strong">
                    "{latestEv.quote}"
                  </blockquote>
                )}

                {claim.evidence && claim.evidence.length > 0 && (
                  <div>
                    <button
                      type="button"
                      onClick={() => setSelectedId(expanded ? null : claim.id)}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-sky-700 dark:text-sky-300 hover:underline"
                    >
                      <span>{expanded ? 'Hide evidence trail' : `View evidence trail (${claim.evidence.length})`}</span>
                      <ChevronDown className={`h-3.5 w-3.5 transition-transform ${expanded ? 'rotate-180' : ''}`} />
                    </button>
                    <AnimatePresence initial={false}>
                      {expanded && (
                        <motion.div
                          initial={{ opacity: 0, height: 0 }}
                          animate={{ opacity: 1, height: 'auto' }}
                          exit={{ opacity: 0, height: 0 }}
                          transition={{ duration: 0.22 }}
                          className="overflow-hidden"
                        >
                          <div className="mt-2.5 space-y-2 border-t border-sky-200/60 pt-2.5">
                            {claim.evidence.map((ev) => (
                              <div
                                key={ev.id}
                                className="text-xs space-y-1.5 bg-sky-50/75 dark:bg-slate-800/70 p-2.5 rounded-xl border border-sky-200/60"
                              >
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                  <span className="font-bold uppercase text-[10px] tracking-wider text-sky-800 dark:text-sky-300">
                                    {ev.effect}
                                  </span>
                                  <div className="flex flex-wrap gap-1">
                                    {ev.signals.map((s) => (
                                      <span
                                        key={s}
                                        className="px-2 py-0.5 rounded-full bg-yellow-200/80 text-slate-900 font-medium text-[10px]"
                                      >
                                        {s}
                                      </span>
                                    ))}
                                  </div>
                                </div>
                                <p className="italic text-strong">"{ev.quote}"</p>
                                {ev.explanation && <p className="text-muted">{ev.explanation}</p>}
                              </div>
                            ))}
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                )}
              </motion.div>
            );
          })}
        </div>
      )}
    </GlassCard>
  );
};
