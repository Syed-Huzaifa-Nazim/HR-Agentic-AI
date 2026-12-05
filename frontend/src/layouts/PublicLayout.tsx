import React from 'react';
import { Link, NavLink } from 'react-router-dom';
import { Moon, ShieldCheck, Sun } from 'lucide-react';
import { useTheme } from '../context/ToastContext';
import { Button } from '../components/ui/Glass';
import { LiquidBackdrop, PageTransition } from '../components/ui/Motion';

export const PublicLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { theme, toggleTheme } = useTheme();
  const navLinks = [
    { to: '/features', label: 'Features' },
    { to: '/how-it-works', label: 'How It Works' },
    { to: '/pricing', label: 'Pricing' },
    { to: '/about', label: 'About' },
    { to: '/contact', label: 'Contact' },
  ];

  return (
    <div className="min-h-screen flex flex-col relative">
      <LiquidBackdrop />
      <header className="sticky top-0 z-40 px-4 pt-3">
        <nav className="max-w-6xl mx-auto glass-strong px-5 py-3 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5 font-bold text-strong text-lg group">
            <span className="h-9 w-9 rounded-xl bg-gradient-to-br from-sky-400 via-sky-500 to-yellow-300 flex items-center justify-center text-slate-950 shadow-md shadow-sky-400/25 group-hover:scale-105 transition">
              <ShieldCheck className="h-5 w-5" />
            </span>
            <span className="tracking-tight">
              ClaimVerify <span className="text-sky-600 dark:text-sky-400">AI</span>
            </span>
          </Link>

          <div className="hidden md:flex items-center gap-1 text-sm font-medium">
            {navLinks.map((nl) => (
              <NavLink
                key={nl.to}
                to={nl.to}
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-full transition ${
                    isActive
                      ? 'bg-sky-100/90 text-sky-900 border border-sky-300/70'
                      : 'text-body hover:text-strong hover:bg-white/60'
                  }`
                }
              >
                {nl.label}
              </NavLink>
            ))}
          </div>

          <div className="flex items-center gap-2">
            <button
              aria-label="Toggle theme"
              onClick={toggleTheme}
              className="p-2 rounded-xl hover:bg-sky-100/70 dark:hover:bg-sky-900/40 text-body transition"
            >
              {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>
            <Link to="/login">
              <Button variant="secondary" size="sm">
                Log in
              </Button>
            </Link>
            <Link to="/signup">
              <Button variant="accent" size="sm">
                Get Started
              </Button>
            </Link>
          </div>
        </nav>
      </header>
      <main className="flex-1">
        <PageTransition>{children}</PageTransition>
      </main>
      <footer className="mt-16 px-4 pb-6">
        <div className="max-w-6xl mx-auto glass-strong px-6 py-5 flex flex-wrap items-center justify-between gap-4 text-xs text-muted">
          <div className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full bg-gradient-to-r from-sky-500 to-yellow-400" />
            <span>
              <strong className="text-strong">ClaimVerify AI</strong> — Evidence-linked AI screening. Human recruiters make every hiring decision.
            </span>
          </div>
          <div className="flex items-center gap-5 font-medium">
            <Link to="/privacy" className="hover:text-strong">Privacy</Link>
            <Link to="/terms" className="hover:text-strong">Terms</Link>
            <Link to="/contact" className="hover:text-strong">Contact</Link>
          </div>
        </div>
      </footer>
    </div>
  );
};
