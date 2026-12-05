import React, { useEffect, useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';

export const LiquidBackdrop: React.FC = () => {
  const reduced = useReducedMotion();
  return (
    <div className="fixed inset-0 -z-10 overflow-hidden pointer-events-none" aria-hidden="true">
      {/* Top-left radiant light-blue liquid orb */}
      <div
        className={`absolute -top-32 -left-24 w-[34rem] h-[34rem] opacity-55 dark:opacity-30 blur-3xl ${
          reduced ? '' : 'animate-liquid-a'
        }`}
        style={{
          background: 'radial-gradient(circle at 35% 35%, rgba(56,189,248,0.65), rgba(14,165,233,0.18) 65%, transparent 80%)',
        }}
      />
      {/* Top-right warm sunburst yellow liquid orb */}
      <div
        className={`absolute top-12 -right-28 w-[30rem] h-[30rem] opacity-60 dark:opacity-25 blur-3xl ${
          reduced ? '' : 'animate-liquid-b'
        }`}
        style={{
          background: 'radial-gradient(circle at 60% 40%, rgba(250,204,21,0.58), rgba(253,224,71,0.20) 60%, transparent 80%)',
        }}
      />
      {/* Bottom-center soft azure-gold bridge */}
      <div
        className="absolute -bottom-40 left-1/3 w-[38rem] h-[24rem] opacity-40 dark:opacity-20 blur-3xl"
        style={{
          background: 'radial-gradient(circle, rgba(125,211,252,0.55) 0%, rgba(254,240,138,0.35) 55%, transparent 80%)',
        }}
      />
    </div>
  );
};

export const PageTransition: React.FC<{ children: React.ReactNode; className?: string }> = ({
  children,
  className = '',
}) => {
  const reduced = useReducedMotion();
  if (reduced) return <div className={className}>{children}</div>;
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  );
};

export const StaggerGrid: React.FC<{ children: React.ReactNode; className?: string }> = ({
  children,
  className = '',
}) => {
  const reduced = useReducedMotion();
  if (reduced) return <div className={className}>{children}</div>;
  return (
    <motion.div
      initial="hidden"
      animate="visible"
      variants={{
        hidden: {},
        visible: { transition: { staggerChildren: 0.06 } },
      }}
      className={className}
    >
      {children}
    </motion.div>
  );
};

export const StaggerItem: React.FC<{ children: React.ReactNode; className?: string }> = ({
  children,
  className = '',
}) => {
  const reduced = useReducedMotion();
  if (reduced) return <div className={className}>{children}</div>;
  return (
    <motion.div
      variants={{
        hidden: { opacity: 0, y: 14, scale: 0.985 },
        visible: {
          opacity: 1,
          y: 0,
          scale: 1,
          transition: { duration: 0.36, ease: [0.22, 1, 0.36, 1] },
        },
      }}
      className={className}
    >
      {children}
    </motion.div>
  );
};

export const AnimatedNumber: React.FC<{ value: number; suffix?: string }> = ({ value, suffix = '' }) => {
  const [display, setDisplay] = useState(0);
  const reduced = useReducedMotion();

  useEffect(() => {
    if (reduced) {
      setDisplay(value);
      return;
    }
    let frame = 0;
    const totalFrames = 24;
    const start = 0;
    const id = setInterval(() => {
      frame += 1;
      const progress = 1 - Math.pow(1 - frame / totalFrames, 3);
      const next = start + (value - start) * progress;
      setDisplay(Number.isInteger(value) ? Math.round(next) : Number(next.toFixed(1)));
      if (frame >= totalFrames) {
        clearInterval(id);
        setDisplay(value);
      }
    }, 18);
    return () => clearInterval(id);
  }, [value, reduced]);

  return (
    <span>
      {display.toLocaleString()}
      {suffix}
    </span>
  );
};
