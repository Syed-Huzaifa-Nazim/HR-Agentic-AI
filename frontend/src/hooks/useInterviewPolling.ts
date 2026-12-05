import { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { interviewService } from '../services/interviewService';

export function useInterviewPolling(interviewId: string | undefined, enabled: boolean) {
  return useQuery({
    queryKey: ['interview-claims', interviewId],
    queryFn: () => interviewService.getClaims(interviewId!),
    enabled: Boolean(interviewId),
    refetchInterval: (query) => {
      const status = query.state.data?.interview_status;
      if (!enabled) return false;
      if (status && !['in_progress', 'consent', 'ready', 'created'].includes(status)) {
        return false;
      }
      return 3000;
    },
  });
}

export function useCountdown(initialSeconds: number) {
  const [seconds, setSeconds] = useState(initialSeconds);
  useEffect(() => {
    setSeconds(initialSeconds);
  }, [initialSeconds]);

  useEffect(() => {
    const id = setInterval(() => {
      setSeconds((s) => (s > 0 ? s - 1 : 0));
    }, 1000);
    return () => clearInterval(id);
  }, []);

  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return {
    seconds,
    formatted: `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`,
  };
}
