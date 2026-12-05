import React from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Activity,
  ArrowLeft,
  BarChart3,
  Building2,
  Cpu,
  HeartPulse,
  LayoutDashboard,
  Settings,
  ShieldAlert,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { LiquidBackdrop, PageTransition } from '../components/ui/Motion';

export const AdminLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { me } = useAuth();
  const location = useLocation();
  const items = [
    { to: '/admin', label: 'Overview', icon: LayoutDashboard, end: true },
    { to: '/admin/companies', label: 'Companies', icon: Building2 },
    { to: '/admin/users', label: 'Users', icon: Users },
    { to: '/admin/analytics', label: 'Analytics', icon: BarChart3 },
    { to: '/admin/ai-usage', label: 'AI & Tokens', icon: Cpu },
    { to: '/admin/system', label: 'System Health', icon: HeartPulse },
    { to: '/admin/settings', label: 'Settings', icon: Settings },
    { to: '/admin/activity', label: 'Activity Log', icon: Activity },
  ];

  return (
    <div className="min-h-screen flex flex-col relative">
      <LiquidBackdrop />
      <div className="bg-gradient-to-r from-sky-700 via-sky-600 to-amber-400 text-white text-xs font-semibold px-4 py-2 flex flex-wrap items-center justify-between gap-2 shadow-sm">
        <span className="flex items-center gap-1.5">
          <ShieldAlert className="h-3.5 w-3.5 text-yellow-200" />
          PLATFORM ADMIN CONSOLE — Aggregate & Governance Controls Only (No Transcript/Resume Access)
        </span>
        <Link to="/app/dashboard" className="px-2.5 py-0.5 rounded-full bg-slate-950/30 hover:bg-slate-950/50 text-white flex items-center gap-1 transition">
          <ArrowLeft className="h-3 w-3" /> Recruiter App
        </Link>
      </div>
      <div className="flex-1 flex flex-col md:flex-row">
        <aside className="md:w-64 p-4 flex-shrink-0">
          <div className="glass-strong p-4 space-y-2">
            <div className="text-xs font-semibold text-muted pb-2.5 border-b border-sky-200/70 truncate">
              Admin: {me?.user.email}
            </div>
            {items.map((item) => {
              const Icon = item.icon;
              const active = item.end ? location.pathname === item.to : location.pathname.startsWith(item.to);
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={`relative flex items-center gap-2.5 px-3.5 py-2.5 rounded-[12px] text-sm font-semibold transition ${
                    active ? 'text-white' : 'text-body hover:bg-sky-100/60'
                  }`}
                >
                  {active && (
                    <motion.span
                      layoutId="adminActivePill"
                      transition={{ type: 'spring', stiffness: 360, damping: 30 }}
                      className="absolute inset-0 rounded-[12px] bg-gradient-to-r from-sky-600 to-cyan-500 shadow-md shadow-sky-500/20"
                    />
                  )}
                  <Icon className="h-4 w-4 relative z-10" />
                  <span className="relative z-10">{item.label}</span>
                </NavLink>
              );
            })}
          </div>
        </aside>
        <main className="flex-1 p-4 md:p-6 max-w-6xl w-full mx-auto">
          <PageTransition key={location.pathname}>{children}</PageTransition>
        </main>
      </div>
    </div>
  );
};
