import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { AlertCircle, CheckCircle2, Info, Loader2, XCircle } from 'lucide-react';
import { api } from '../services/api';
import { RepoCard } from '../components/RepoCard';

export function SearchResultsPage() {
  const { searchId } = useParams<{ searchId: string }>();
  const [sort, setSort] = useState<'best_match' | 'most_starred' | 'recently_active'>('best_match');
  const [languageFilter, setLanguageFilter] = useState('');
  const [page, setPage] = useState(1);
  const [showCoverage, setShowCoverage] = useState(false);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['search', searchId, sort, languageFilter, page],
    queryFn: () =>
      api.getSearch(searchId!, {
        sort,
        language: languageFilter || undefined,
        page,
        per_page: 20,
      }),
    enabled: Boolean(searchId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === 'running' || status === 'pending' ? 1500 : false;
    },
  });

  const handleCancel = async () => {
    if (!searchId) return;
    await api.cancelSearch(searchId);
    refetch();
  };

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 text-sm text-[#A1A1AA]">
        <Loader2 className="w-4 h-4 animate-spin text-[#5795F5]" />
        Loading search...
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="rounded-xl border border-[#F16B72]/30 bg-[#F16B72]/10 p-5 text-sm text-[#F16B72] flex items-center justify-between">
        <span>{(error as Error)?.message || 'Failed to load search'}</span>
        <button
          type="button"
          onClick={() => refetch()}
          className="px-3 py-1.5 rounded-lg bg-[#F16B72]/20 hover:bg-[#F16B72]/30 text-xs font-medium"
        >
          Retry
        </button>
      </div>
    );
  }

  const isRunning = data.status === 'running' || data.status === 'pending';

  return (
    <div className="space-y-6">
      <div className="rl-panel rounded-xl p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div className="text-[11px] text-[#71717A] uppercase tracking-wider">Search Query</div>
            <h1 className="text-base font-semibold text-[#F5F5F5] mt-0.5">{data.user_query}</h1>
          </div>
          <div className="flex items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium ${
                isRunning
                  ? 'bg-[#5795F5]/15 text-[#5795F5] border border-[#5795F5]/30'
                  : data.status === 'completed'
                  ? 'bg-[#42C98A]/15 text-[#42C98A] border border-[#42C98A]/30'
                  : 'bg-[#F59E45]/15 text-[#F59E45] border border-[#F59E45]/30'
              }`}
            >
              {isRunning ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
              {data.status}
            </span>
            {isRunning && (
              <button
                type="button"
                onClick={handleCancel}
                className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-[#F16B72]/15 text-[#F16B72] border border-[#F16B72]/30 text-xs hover:bg-[#F16B72]/25"
              >
                <XCircle className="w-3.5 h-3.5" /> Cancel
              </button>
            )}
          </div>
        </div>

        {data.current_activity && (
          <div className="text-xs text-[#A1A1AA]">Activity: {data.current_activity}</div>
        )}

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3 text-xs">
          <div className="rl-panel-secondary rounded-lg p-2.5">
            <div className="text-[#71717A]">Queries</div>
            <div className="text-sm font-semibold text-[#F5F5F5] mt-0.5">
              {data.queries_completed} / {data.queries_generated}
            </div>
          </div>
          <div className="rl-panel-secondary rounded-lg p-2.5">
            <div className="text-[#71717A]">Collected</div>
            <div className="text-sm font-semibold text-[#F5F5F5] mt-0.5">{data.results_collected}</div>
          </div>
          <div className="rl-panel-secondary rounded-lg p-2.5">
            <div className="text-[#71717A]">Duplicates Removed</div>
            <div className="text-sm font-semibold text-[#F59E45] mt-0.5">{data.duplicates_removed}</div>
          </div>
          <div className="rl-panel-secondary rounded-lg p-2.5">
            <div className="text-[#71717A]">Unique Repos</div>
            <div className="text-sm font-semibold text-[#42C98A] mt-0.5">{data.unique_repos_found}</div>
          </div>
          <div className="rl-panel-secondary rounded-lg p-2.5">
            <div className="text-[#71717A]">Incomplete</div>
            <div className="text-sm font-semibold text-[#F5F5F5] mt-0.5">{data.incomplete_searches}</div>
          </div>
          <div className="rl-panel-secondary rounded-lg p-2.5">
            <div className="text-[#71717A]">Errors</div>
            <div className="text-sm font-semibold text-[#F5F5F5] mt-0.5">{data.failed_requests}</div>
          </div>
          <div className="rl-panel-secondary rounded-lg p-2.5">
            <div className="text-[#71717A]">Rate Delays</div>
            <div className="text-sm font-semibold text-[#F5F5F5] mt-0.5">{data.rate_limit_delays}</div>
          </div>
        </div>

        <div className="flex items-center justify-between pt-2 border-t border-white/[0.08] text-xs">
          <span className="text-[#71717A] inline-flex items-center gap-1.5">
            <Info className="w-3.5 h-3.5" />
            Results reflect available GitHub Search API coverage (up to 1,000 results per query).
          </span>
          <button
            type="button"
            onClick={() => setShowCoverage(!showCoverage)}
            className="text-[#5795F5] hover:underline font-medium"
          >
            {showCoverage ? 'Hide Coverage Report' : 'View Coverage Report'}
          </button>
        </div>

        {showCoverage && (
          <div className="pt-3 border-t border-white/[0.08] space-y-2">
            <div className="text-xs font-semibold text-[#F5F5F5]">
              Search Coverage Report ({data.pages_retrieved} pages retrieved)
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="text-[#71717A] border-b border-white/[0.08]">
                  <tr>
                    <th className="py-2 pr-3">Query</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2 pr-3">Pages</th>
                    <th className="py-2 pr-3">Items</th>
                    <th className="py-2 pr-3">Incomplete</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.08]">
                  {data.executions.map((ex, idx) => (
                    <tr key={idx}>
                      <td className="py-2 pr-3 font-mono text-[#F5F5F5]">{ex.query_text}</td>
                      <td className="py-2 pr-3 text-[#A1A1AA]">{ex.status}</td>
                      <td className="py-2 pr-3">{ex.pages_fetched}</td>
                      <td className="py-2 pr-3">{ex.items_returned}</td>
                      <td className="py-2 pr-3">{ex.incomplete_results ? 'Yes' : 'No'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-2 overflow-x-auto">
          {(['best_match', 'most_starred', 'recently_active'] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => {
                setSort(mode);
                setPage(1);
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors whitespace-nowrap ${
                sort === mode
                  ? 'bg-[#5795F5] text-white border-[#5795F5]'
                  : 'bg-[#171717] text-[#A1A1AA] border-white/[0.08] hover:text-[#F5F5F5]'
              }`}
            >
              {mode === 'best_match'
                ? 'Best Match'
                : mode === 'most_starred'
                ? 'Most Starred'
                : 'Recently Active'}
            </button>
          ))}
        </div>

        <input
          type="text"
          value={languageFilter}
          onChange={(e) => {
            setLanguageFilter(e.target.value);
            setPage(1);
          }}
          placeholder="Filter by language..."
          className="rounded-lg bg-[#171717] border border-white/[0.08] px-3 py-1.5 text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#5795F5]"
        />
      </div>

      {data.results.length === 0 && !isRunning ? (
        <div className="rl-panel rounded-xl p-8 text-center text-sm text-[#A1A1AA]">
          <AlertCircle className="w-6 h-6 text-[#71717A] mx-auto mb-2" />
          No repositories matched your filters.
        </div>
      ) : (
        <div className="space-y-3">
          {data.results.map((item) => (
            <RepoCard
              key={item.repository.github_id}
              repository={item.repository}
              relevanceScore={item.relevance_score}
              scoreBreakdown={item.score_breakdown}
              explanation={item.explanation}
              healthIndicators={item.health_indicators}
            />
          ))}
        </div>
      )}

      {data.total_filtered_results > 20 && (
        <div className="flex items-center justify-between pt-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="px-3 py-1.5 rounded-lg bg-[#171717] border border-white/[0.08] text-xs disabled:opacity-40"
          >
            Previous
          </button>
          <span className="text-xs text-[#A1A1AA]">Page {page}</span>
          <button
            type="button"
            disabled={page * 20 >= data.total_filtered_results}
            onClick={() => setPage((p) => p + 1)}
            className="px-3 py-1.5 rounded-lg bg-[#171717] border border-white/[0.08] text-xs disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
