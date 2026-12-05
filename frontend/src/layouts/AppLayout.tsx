import React, { useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Bell,
  Briefcase,
  GitCompare,
  LayoutDashboard,
  LogOut,
  MessageSquare,
  Moon,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sun,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ToastContext';
import { interviewService } from '../services/interviewService';
import { Button } from '../components/ui/Glass';
import { LiquidBackdrop, PageTransition } from '../components/ui/Motion';

export const AppLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { me, signOut } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const [notifOpen, setNotifOpen] = useState(false);

  const { data: notifData, refetch } = useQuery({
    queryKey: ['notifications'],
    queryFn: () => interviewService.getNotifications(),
    refetchInterval: 15000,
  });

  const navItems = [
    { to: '/app/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/app/jobs', label: 'Jobs', icon: Briefcase },
    { to: '/app/candidates', label: 'Candidates', icon: Users },
    { to: '/app/interviews', label: 'Interviews', icon: MessageSquare },
    { to: '/app/compare', label: 'Compare', icon: GitCompare },
    { to: '/app/settings/company', label: 'Settings', icon: Settings },
  ];

  const handleLogout = async () => {
    await signOut();
    navigate('/login');
  };

  return (
    <div className="min-h-screen flex flex-col md:flex-row relative">
      <LiquidBackdrop />
      <aside className="md:w-64 p-4 flex-shrink-0">
        <div className="glass-strong p-4 h-full flex flex-col justify-between gap-6">
          <div className="space-y-6">
            <Link to="/app/dashboard" className="flex items-center gap-2.5 font-bold text-strong text-lg">
              <span className="h-9 w-9 rounded-xl bg-gradient-to-br from-sky-400 via-sky-500 to-yellow-300 flex items-center justify-center text-slate-950 shadow-md shadow-sky-400/20">
                <ShieldCheck className="h-5 w-5" />
              </span>
              <span>
                ClaimVerify <span className="text-sky-600 dark:text-sky-400">AI</span>
              </span>
            </Link>
            <nav className="flex md:flex-col gap-1.5 overflow-x-auto">
              {navItems.map((item) => {
                const Icon = item.icon;
                const active = location.pathname.startsWith(item.to);
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={`relative flex items-center gap-2.5 px-3.5 py-2.5 rounded-[12px] text-sm font-semibold transition ${
                      active ? 'text-white' : 'text-body hover:bg-sky-100/60 dark:hover:bg-sky-900/30'
                    }`}
                  >
                    {active && (
                      <motion.span
                        layoutId="sidebarActivePill"
                        transition={{ type: 'spring', stiffness: 360, damping: 30 }}
                        className="absolute inset-0 rounded-[12px] bg-gradient-to-r from-sky-500 via-sky-600 to-cyan-500 shadow-md shadow-sky-500/25 -z-0"
                      />
                    )}
                    <Icon className="h-4 w-4 relative z-10" />
                    <span className="relative z-10">{item.label}</span>
                  </NavLink>
                );
              })}
              {me?.platform_role === 'platform_admin' && (
                <NavLink
                  to="/admin"
                  className="flex items-center gap-2.5 px-3.5 py-2.5 rounded-[12px] text-sm font-semibold bg-yellow-200/80 text-slate-950 border border-yellow-300 hover:bg-yellow-300/90 transition mt-2"
                >
                  <ShieldAlert className="h-4 w-4" />
                  <span>Admin Panel</span>
                </NavLink>
              )}
            </nav>
          </div>
          <div className="border-t border-sky-200/70 pt-3.5 space-y-2.5">
            <div className="p-2.5 rounded-xl bg-gradient-to-r from-sky-50/80 to-yellow-50/80 dark:from-sky-950/60 dark:to-slate-900/60 border border-white/70 text-xs">
              <p className="font-semibold text-strong truncate">{me?.user.full_name || me?.user.email}</p>
              <p className="text-muted truncate">{me?.memberships[0]?.company_name}</p>
            </div>
            <Button variant="ghost" size="sm" onClick={handleLogout} className="w-full justify-start">
              <LogOut className="h-4 w-4" /> Sign out
            </Button>
          </div>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="px-4 pt-4 flex items-center justify-end gap-2 relative">
          <button
            aria-label="Toggle theme"
            onClick={toggleTheme}
            className="glass-strong p-2.5 rounded-xl text-body hover:text-strong liquid-hover"
          >
            {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
          </button>
          <button
            aria-label="Notifications"
            onClick={() => setNotifOpen((o) => !o)}
            className="glass-strong p-2.5 rounded-xl text-body hover:text-strong relative liquid-hover"
          >
            <Bell className="h-4 w-4" />
            {(notifData?.unread_count || 0) > 0 && (
              <span className="absolute -top-1 -right-1 h-4 w-4 rounded-full bg-yellow-400 border border-white text-[10px] font-bold text-slate-950 flex items-center justify-center shadow">
                {notifData?.unread_count}
              </span>
            )}
          </button>
          <AnimatePresence>
            {notifOpen && (
              <motion.div
                initial={{ opacity: 0, y: -8, scale: 0.96 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: -8, scale: 0.96 }}
                transition={{ duration: 0.18 }}
                className="absolute right-4 top-16 z-50 w-80 glass-strong p-4 shadow-2xl space-y-3"
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-strong">Notifications</span>
                  <button
                    onClick={async () => {
                      await interviewService.markAllNotificationsRead();
                      refetch();
                    }}
                    className="text-xs font-semibold text-sky-600 hover:underline"
                  >
                    Mark all read
                  </button>
                </div>
                <div className="max-h-64 overflow-y-auto space-y-2">
                  {(notifData?.items || []).length === 0 ? (
                    <p className="text-xs text-muted">No notifications yet.</p>
                  ) : (
                    notifData?.items.map((n) => (
                      <div
                        key={n.id}
                        className={`p-2.5 rounded-xl text-xs border ${
                          n.read_at ? 'opacity-65 border-transparent' : 'bg-sky-50/80 border-sky-200/80'
                        }`}
                      >
                        <p className="font-semibold text-strong">{n.title}</p>
                        <p className="text-muted">{n.body}</p>
                      </div>
                    ))
                  )}
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </header>
        <main className="flex-1 p-4 md:p-6 max-w-6xl w-full mx-auto">
          <PageTransition key={location.pathname}>{children}</PageTransition>
        </main>
      </div>
    </div>
  );
};
