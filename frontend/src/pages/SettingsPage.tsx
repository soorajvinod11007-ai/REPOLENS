import { useQuery } from '@tanstack/react-query';
import { CheckCircle2, KeyRound, Settings as SettingsIcon } from 'lucide-react';
import { api } from '../services/api';

export function SettingsPage() {
  const health = useQuery({ queryKey: ['health'], queryFn: api.health });
  const rateLimit = useQuery({ queryKey: ['rateLimit'], queryFn: api.rateLimit });

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight flex items-center gap-2 text-[#F5F5F5]">
          <SettingsIcon className="w-5 h-5 text-[#5795F5]" />
          System & API Status
        </h1>
        <p className="mt-1 text-xs md:text-sm text-[#A1A1AA]">
          Backend health, GitHub authentication status, and live API rate limits.
        </p>
      </div>

      <div className="rl-panel rounded-xl p-6 space-y-4">
        <div className="flex items-center justify-between">
          <span className="text-sm font-medium text-[#F5F5F5]">Backend API</span>
          <span className="inline-flex items-center gap-1.5 text-xs text-[#42C98A] font-medium">
            <CheckCircle2 className="w-4 h-4" />
            {health.data?.status === 'ok' ? 'Connected' : 'Checking...'}
          </span>
        </div>

        <div className="flex items-center justify-between pt-4 border-t border-white/[0.08]">
          <span className="text-sm font-medium text-[#F5F5F5] flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-[#A1A1AA]" />
            GitHub Token (Backend `.env`)
          </span>
          <span className="text-xs text-[#A1A1AA]">
            {health.data?.github_token_configured ? 'Configured (5,000 req/hr)' : 'Unauthenticated (60 req/hr)'}
          </span>
        </div>

        {rateLimit.data && (
          <div className="pt-4 border-t border-white/[0.08] grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="rl-panel-secondary rounded-lg p-3.5">
              <div className="text-[#71717A]">Core REST API Remaining</div>
              <div className="text-base font-semibold text-[#F5F5F5] mt-1">
                {rateLimit.data.core?.remaining ?? '—'} / {rateLimit.data.core?.limit ?? '—'}
              </div>
            </div>
            <div className="rl-panel-secondary rounded-lg p-3.5">
              <div className="text-[#71717A]">Search API Remaining</div>
              <div className="text-base font-semibold text-[#F5F5F5] mt-1">
                {rateLimit.data.search?.remaining ?? '—'} / {rateLimit.data.search?.limit ?? '—'}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
