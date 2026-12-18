import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Info, Loader2, TrendingUp } from 'lucide-react';
import { api } from '../services/api';
import { RepoCard } from '../components/RepoCard';

const PERIODS = [
  { id: 'daily', label: 'Daily (24h)' },
  { id: 'weekly', label: 'Weekly (7d)' },
  { id: 'monthly', label: 'Monthly (30d)' },
  { id: 'all_time', label: 'All Time' },
] as const;

export function TrendingPage() {
  const [searchParams] = useSearchParams();
  const [period, setPeriod] = useState<'daily' | 'weekly' | 'monthly' | 'all_time'>('all_time');
  const [language, setLanguage] = useState(searchParams.get('language') || '');

  const { data, isLoading, error } = useQuery({
    queryKey: ['trending', period, language],
    queryFn: () => api.getTrending(period, language || undefined),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight flex items-center gap-2 text-[#F5F5F5]">
            <TrendingUp className="w-5 h-5 text-[#42C98A]" />
            Trending Repositories
          </h1>
          <p className="mt-1 text-xs md:text-sm text-[#A1A1AA]">
            Star growth rankings across repositories tracked by RepoLens.
          </p>
        </div>

        <input
          type="text"
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          placeholder="Filter by language..."
          className="rounded-lg bg-[#171717] border border-white/[0.08] px-3 py-2 text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#5795F5]"
        />
      </div>

      <div className="flex flex-wrap gap-2 overflow-x-auto pb-1">
        {PERIODS.map((p) => (
          <button
            key={p.id}
            type="button"
            onClick={() => setPeriod(p.id)}
            className={`px-4 py-2 rounded-lg text-xs font-medium border transition-colors whitespace-nowrap ${
              period === p.id
                ? 'bg-[#5795F5] text-white border-[#5795F5]'
                : 'bg-[#171717] text-[#A1A1AA] border-white/[0.08] hover:text-[#F5F5F5]'
            }`}
          >
            {p.label}
          </button>
        ))}
      </div>

      {data && (
        <div className="rl-panel rounded-lg px-4 py-2.5 text-xs text-[#A1A1AA] flex items-center gap-2">
          <Info className="w-4 h-4 text-[#5795F5] shrink-0" />
          <span>
            Coverage: <strong className="text-[#F5F5F5]">{data.tracked_repositories}</strong> tracked repositories,{' '}
            <strong className="text-[#F5F5F5]">{data.total_snapshots}</strong> historical snapshots.
            {period !== 'all_time' &&
              ' Interval growth is only shown when snapshots cover the full selected period.'}
          </span>
        </div>
      )}

      {isLoading ? (
        <div className="flex items-center gap-2 text-sm text-[#A1A1AA]">
          <Loader2 className="w-4 h-4 animate-spin text-[#5795F5]" />
          Loading trending repositories...
        </div>
      ) : error ? (
        <div className="rounded-xl border border-[#F16B72]/30 bg-[#F16B72]/10 p-5 text-sm text-[#F16B72]">
          {(error as Error).message}
        </div>
      ) : data && data.items.length > 0 ? (
        <div className="space-y-3">
          {data.items.map((item) => (
            <div key={item.repository.github_id} className="space-y-1">
              {item.star_growth !== null && (
                <div className="text-xs text-[#42C98A] font-medium px-1">
                  +{item.star_growth.toLocaleString()} stars
                  {item.growth_percentage !== null ? ` (+${item.growth_percentage}%)` : ''}
                </div>
              )}
              <RepoCard repository={item.repository} />
            </div>
          ))}
        </div>
      ) : (
        <div className="rl-panel rounded-xl p-8 text-center text-sm text-[#A1A1AA]">
          No repositories have sufficient snapshot history for this interval yet.
        </div>
      )}
    </div>
  );
}
