import React from 'react';
import { motion } from 'framer-motion';

export const GlassCard: React.FC<{
  children: React.ReactNode;
  className?: string;
  strong?: boolean;
  interactive?: boolean;
}> = ({ children, className = '', strong = false, interactive = false }) => (
  <div
    className={`${strong ? 'glass-strong' : 'glass'} ${
      interactive ? 'liquid-hover liquid-sheen' : ''
    } p-5 ${className}`}
  >
    {children}
  </div>
);

export const Button: React.FC<
  React.ButtonHTMLAttributes<HTMLButtonElement> & {
    variant?: 'primary' | 'accent' | 'secondary' | 'danger' | 'ghost';
    size?: 'sm' | 'md' | 'lg';
  }
> = ({ variant = 'primary', size = 'md', className = '', children, ...rest }) => {
  const base =
    'inline-flex items-center justify-center gap-2 font-semibold rounded-[12px] transition duration-200 ease-out active:scale-[0.98] focus:outline-none focus:ring-2 focus:ring-sky-500/60 disabled:opacity-50 disabled:cursor-not-allowed liquid-sheen';
  const variants = {
    primary:
      'bg-gradient-to-r from-sky-500 via-sky-600 to-cyan-500 hover:from-sky-600 hover:to-cyan-600 text-white shadow-md shadow-sky-500/25',
    accent:
      'bg-gradient-to-r from-yellow-300 via-amber-300 to-yellow-400 hover:from-yellow-400 hover:to-amber-400 text-slate-950 shadow-md shadow-amber-400/25 border border-yellow-200',
    secondary:
      'glass-strong hover:bg-white/95 dark:hover:bg-slate-800/90 text-strong border border-sky-200/80 dark:border-sky-500/30',
    danger: 'bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-700 hover:to-rose-700 text-white shadow-sm',
    ghost: 'hover:bg-sky-100/70 dark:hover:bg-sky-900/40 text-body',
  };
  const sizes = {
    sm: 'px-3.5 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-6 py-3 text-base',
  };
  return (
    <button className={`${base} ${variants[variant]} ${sizes[size]} ${className}`} {...rest}>
      {children}
    </button>
  );
};

export const Badge: React.FC<{
  children: React.ReactNode;
  tone?: 'neutral' | 'success' | 'warning' | 'danger' | 'info' | 'sun';
  className?: string;
}> = ({ children, tone = 'neutral', className = '' }) => {
  const tones = {
    neutral: 'bg-slate-100/85 text-slate-800 border-slate-300/80 dark:bg-slate-800/80 dark:text-slate-200 dark:border-slate-700',
    success: 'bg-emerald-100/90 text-emerald-950 border-emerald-300',
    warning: 'bg-amber-100/90 text-amber-950 border-amber-300',
    danger: 'bg-red-50/95 text-red-900 border-red-300',
    info: 'bg-sky-100/90 text-sky-950 border-sky-300',
    sun: 'bg-yellow-200/90 text-slate-950 border-yellow-400',
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 text-xs font-semibold rounded-full border backdrop-blur-sm ${tones[tone]} ${className}`}
    >
      {children}
    </span>
  );
};

export const Input: React.FC<
  React.InputHTMLAttributes<HTMLInputElement> & { label?: string; error?: string }
> = ({ label, error, className = '', id, ...rest }) => {
  const inputId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined);
  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label htmlFor={inputId} className="text-xs font-semibold text-strong">
          {label}
        </label>
      )}
      <input
        id={inputId}
        className={`w-full rounded-[12px] border border-sky-200/80 dark:border-sky-700/50 bg-white/85 dark:bg-slate-900/75 px-3.5 py-2.5 text-sm text-strong placeholder:text-muted shadow-inner focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-400/35 transition ${className}`}
        {...rest}
      />
      {error && <span className="text-xs text-red-600">{error}</span>}
    </div>
  );
};

export const TextArea: React.FC<
  React.TextareaHTMLAttributes<HTMLTextAreaElement> & { label?: string; error?: string }
> = ({ label, error, className = '', id, ...rest }) => {
  const inputId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined);
  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label htmlFor={inputId} className="text-xs font-semibold text-strong">
          {label}
        </label>
      )}
      <textarea
        id={inputId}
        className={`w-full rounded-[12px] border border-sky-200/80 dark:border-sky-700/50 bg-white/85 dark:bg-slate-900/75 px-3.5 py-2.5 text-sm text-strong placeholder:text-muted shadow-inner focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-400/35 transition ${className}`}
        {...rest}
      />
      {error && <span className="text-xs text-red-600">{error}</span>}
    </div>
  );
};

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <GlassCard strong className="text-center py-12 space-y-3">
    <div className="mx-auto h-12 w-12 rounded-2xl bg-gradient-to-br from-sky-100 to-yellow-100 border border-white flex items-center justify-center shadow-sm">
      <div className="h-4 w-4 rounded-full bg-gradient-to-tr from-sky-500 to-yellow-400" />
    </div>
    <h3 className="text-base font-semibold text-strong">{title}</h3>
    <p className="text-sm text-muted max-w-md mx-auto">{description}</p>
    {action && <div className="pt-2">{action}</div>}
  </GlassCard>
);

export const SkeletonBlock: React.FC<{ className?: string }> = ({ className = 'h-24 w-full' }) => (
  <div className={`glass-strong animate-pulse bg-sky-100/50 ${className}`} />
);

export const ScoreRing: React.FC<{ score: number; size?: number }> = ({ score, size = 112 }) => {
  const stroke = 10;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const pct = Math.max(0, Math.min(100, score));
  const offset = circumference - (pct / 100) * circumference;

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <defs>
          <linearGradient id="scoreYellowBlue" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#0ea5e9" />
            <stop offset="100%" stopColor="#facc15" />
          </linearGradient>
        </defs>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="rgba(148, 163, 184, 0.25)"
          strokeWidth={stroke}
        />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="url(#scoreYellowBlue)"
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: offset }}
          transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-bold text-strong">{Math.round(pct)}</span>
        <span className="text-[10px] font-semibold uppercase tracking-wider text-muted">/ 100</span>
      </div>
    </div>
  );
};
