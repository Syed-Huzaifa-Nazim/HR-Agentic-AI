import React from 'react';
import { ShieldCheck } from 'lucide-react';
import { LiquidBackdrop, PageTransition } from '../components/ui/Motion';

export const CandidateLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className="min-h-screen flex flex-col relative">
    <LiquidBackdrop />
    <header className="px-4 pt-4">
      <div className="max-w-3xl mx-auto glass-strong px-5 py-3.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 font-semibold text-strong text-sm">
          <span className="h-8 w-8 rounded-xl bg-gradient-to-br from-sky-400 to-yellow-300 flex items-center justify-center text-slate-950 shadow-sm">
            <ShieldCheck className="h-4 w-4" />
          </span>
          <span>AI Screening Portal</span>
        </div>
        <span className="text-xs px-3 py-1 rounded-full bg-gradient-to-r from-sky-100 to-yellow-100 text-slate-900 border border-sky-200 font-semibold">
          You're speaking with an AI interviewer
        </span>
      </div>
    </header>
    <main className="flex-1 px-4 py-6 max-w-3xl w-full mx-auto">
      <PageTransition>{children}</PageTransition>
    </main>
  </div>
);
