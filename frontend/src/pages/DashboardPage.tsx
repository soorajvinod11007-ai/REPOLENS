import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowRight, Clock, Code2, Database, History, Search, TrendingUp } from 'lucide-react';
import { api } from '../services/api';
import { RepoCard } from '../components/RepoCard';

export function DashboardPage() {
  const [query, setQuery] = useState('');
  const [trendingPeriod, setTrendingPeriod] = useState<'all_time' | 'daily' | 'weekly' | 'monthly'>('all_time');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const trendingQuery = useQuery({
    queryKey: ['trending', trendingPeriod],
    queryFn: () => api.getTrending(trendingPeriod),
  });

  const languagesQuery = useQuery({
    queryKey: ['languages'],
    queryFn: () => api.getLanguages(),
  });

  const historyQuery = useQuery({
    queryKey: ['searchHistory'],
    queryFn: () => api.getSearchHistory(6),
  });

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.createSearch({ query: query.trim() });
      navigate(`/search/${res.search_id}`);
    } catch (err: any) {
      setError(err.message || 'Failed to start search');
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top KPI Analytics Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rl-panel rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-[#A1A1AA]">
            <span>Tracked Repositories</span>
            <Database className="w-4 h-4 text-[#5795F5]" />
          </div>
          <div className="mt-2 text-2xl font-semibold text-[#F5F5F5]">
            {trendingQuery.data?.tracked_repositories ?? '—'}
          </div>
        </div>

        <div className="rl-panel rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-[#A1A1AA]">
            <span>Historical Snapshots</span>
            <TrendingUp className="w-4 h-4 text-[#42C98A]" />
          </div>
          <div className="mt-2 text-2xl font-semibold text-[#F5F5F5]">
            {trendingQuery.data?.total_snapshots ?? '—'}
          </div>
        </div>

        <div className="rl-panel rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-[#A1A1AA]">
            <span>Recent Searches</span>
            <History className="w-4 h-4 text-[#A78BFA]" />
          </div>
          <div className="mt-2 text-2xl font-semibold text-[#F5F5F5]">
            {historyQuery.data?.length ?? '—'}
          </div>
        </div>

        <div className="rl-panel rounded-xl p-4">
          <div className="flex items-center justify-between text-xs text-[#A1A1AA]">
            <span>Languages Indexed</span>
            <Code2 className="w-4 h-4 text-[#F59E45]" />
          </div>
          <div className="mt-2 text-2xl font-semibold text-[#F5F5F5]">
            {languagesQuery.data?.length ?? '—'}
          </div>
        </div>
      </div>

      {/* Main Search Panel */}
      <section className="rl-panel rounded-xl p-6">
        <h1 className="text-xl md:text-2xl font-semibold tracking-tight text-[#F5F5F5]">
          Explore the open-source universe.
        </h1>
        <p className="mt-1 text-xs md:text-sm text-[#A1A1AA] max-w-2xl">
          Discover, analyse and find the best GitHub repositories for your next project.
        </p>

        <form onSubmit={handleSearch} className="mt-5 flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-[#71717A] absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Describe what you want to build..."
              className="w-full pl-10 pr-4 py-2.5 rounded-lg bg-[#111111] border border-white/[0.08] text-sm text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#5795F5] transition-colors"
            />
          </div>
          <button
            type="submit"
            disabled={submitting || !query.trim()}
            className="px-5 py-2.5 rounded-lg bg-[#5795F5] hover:bg-[#4684e4] disabled:opacity-50 text-white text-sm font-medium inline-flex items-center justify-center gap-2 transition-colors cursor-pointer"
          >
            {submitting ? 'Starting...' : 'Discover Repos'}
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>
        {error && <p className="mt-2.5 text-xs text-[#F16B72]">{error}</p>}
      </section>

      {/* Lower Analytics Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section className="lg:col-span-2 rl-panel rounded-xl p-5 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <h2 className="text-sm font-semibold flex items-center gap-2 text-[#F5F5F5]">
              <TrendingUp className="w-4 h-4 text-[#42C98A]" />
              Trending Repositories
            </h2>
            <div className="flex items-center gap-1.5">
              {(['all_time', 'daily', 'weekly', 'monthly'] as const).map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setTrendingPeriod(p)}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
                    trendingPeriod === p
                      ? 'bg-[#5795F5] text-white'
                      : 'bg-[#1D1D1D] text-[#A1A1AA] hover:text-[#F5F5F5] border border-white/[0.08]'
                  }`}
                >
                  {p === 'all_time' ? 'All Time' : p.charAt(0).toUpperCase() + p.slice(1)}
                </button>
              ))}
              <Link to="/trending" className="ml-2 text-xs text-[#5795F5] hover:underline">
                View all →
              </Link>
            </div>
          </div>

          {trendingQuery.isLoading ? (
            <div className="text-xs text-[#A1A1AA]">Loading tracked repositories...</div>
          ) : trendingQuery.data && trendingQuery.data.items.length > 0 ? (
            <div className="space-y-3">
              {trendingQuery.data.items.slice(0, 4).map((item) => (
                <RepoCard key={item.repository.github_id} repository={item.repository} />
              ))}
            </div>
          ) : (
            <div className="rl-panel-secondary rounded-lg p-5 text-xs text-[#A1A1AA]">
              No repositories have sufficient snapshot history for this period yet. Run a Smart Search above to discover
              and track repositories.
            </div>
          )}
        </section>

        {/* Right Activity & Languages */}
        <div className="space-y-6">
          <section className="rl-panel rounded-xl p-5">
            <h3 className="text-sm font-semibold flex items-center gap-2 mb-3 text-[#F5F5F5]">
              <Code2 className="w-4 h-4 text-[#F59E45]" />
              Popular Languages
            </h3>
            {languagesQuery.data && languagesQuery.data.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {languagesQuery.data.map((l) => (
                  <Link
                    key={l.language}
                    to={`/trending?language=${encodeURIComponent(l.language)}`}
                    className="px-2.5 py-1 rounded-md text-xs bg-[#1D1D1D] text-[#F5F5F5] hover:border-[#5795F5]/40 border border-white/[0.08] transition-colors"
                  >
                    {l.language} <span className="text-[#71717A]">({l.count})</span>
                  </Link>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[#71717A]">Languages appear as repositories are discovered.</p>
            )}
          </section>

          <section className="rl-panel rounded-xl p-5">
            <h3 className="text-sm font-semibold flex items-center gap-2 mb-3 text-[#F5F5F5]">
              <Clock className="w-4 h-4 text-[#A78BFA]" />
              Recent Searches
            </h3>
            {historyQuery.data && historyQuery.data.length > 0 ? (
              <div className="space-y-2">
                {historyQuery.data.map((h) => (
                  <Link
                    key={h.id}
                    to={`/search/${h.id}`}
                    className="block p-2.5 rounded-lg bg-[#1D1D1D] hover:bg-[#242424] border border-white/[0.08] transition-colors"
                  >
                    <div className="text-xs font-medium text-[#F5F5F5] line-clamp-1">{h.user_query}</div>
                    <div className="mt-1 flex items-center justify-between text-[11px] text-[#71717A]">
                      <span>{h.unique_repos_found} repos</span>
                      <span className="text-[#42C98A]">{h.status}</span>
                    </div>
                  </Link>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[#71717A]">No search history yet.</p>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
