import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, SlidersHorizontal } from 'lucide-react';
import { api } from '../services/api';

export function SmartSearchPage() {
  const [query, setQuery] = useState('');
  const [language, setLanguage] = useState('');
  const [minStars, setMinStars] = useState('');
  const [includeArchived, setIncludeArchived] = useState(false);
  const [rankingMode, setRankingMode] = useState('best_match');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.createSearch({
        query: query.trim(),
        language: language.trim() || null,
        min_stars: minStars ? Number(minStars) : null,
        include_archived: includeArchived,
        ranking_mode: rankingMode,
      });
      navigate(`/search/${res.search_id}`);
    } catch (err: any) {
      setError(err.message || 'Failed to start search');
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-[#F5F5F5]">Smart Multi-Query Search</h1>
        <p className="mt-1 text-xs md:text-sm text-[#A1A1AA]">
          Describe your software idea. RepoLens will generate targeted GitHub queries, deduplicate results, and rank
          repositories by relevance and health.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="rl-panel rounded-xl p-6 space-y-5">
        <div>
          <label htmlFor="project-query" className="block text-xs font-medium text-[#F5F5F5] mb-2">
            Project Description
          </label>
          <textarea
            id="project-query"
            rows={4}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Describe what you want to build..."
            className="w-full rounded-lg bg-[#111111] border border-white/[0.08] p-3.5 text-sm text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#5795F5] transition-colors"
            required
          />
        </div>

        <div className="pt-3 border-t border-white/[0.08]">
          <div className="flex items-center gap-2 text-xs font-medium text-[#A1A1AA] mb-3">
            <SlidersHorizontal className="w-3.5 h-3.5 text-[#5795F5]" />
            Search Filters & Ranking
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-[#A1A1AA] mb-1">Language</label>
              <input
                type="text"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                placeholder="e.g. Python, Rust"
                className="w-full rounded-lg bg-[#111111] border border-white/[0.08] px-3 py-2 text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#5795F5]"
              />
            </div>
            <div>
              <label className="block text-xs text-[#A1A1AA] mb-1">Minimum Stars</label>
              <input
                type="number"
                min={0}
                value={minStars}
                onChange={(e) => setMinStars(e.target.value)}
                placeholder="e.g. 50"
                className="w-full rounded-lg bg-[#111111] border border-white/[0.08] px-3 py-2 text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#5795F5]"
              />
            </div>
            <div>
              <label className="block text-xs text-[#A1A1AA] mb-1">Initial Ranking Mode</label>
              <select
                value={rankingMode}
                onChange={(e) => setRankingMode(e.target.value)}
                className="w-full rounded-lg bg-[#111111] border border-white/[0.08] px-3 py-2 text-xs text-[#F5F5F5] focus:outline-none focus:border-[#5795F5]"
              >
                <option value="best_match">Best Match</option>
                <option value="most_starred">Most Starred</option>
                <option value="recently_active">Recently Active</option>
              </select>
            </div>
          </div>

          <label className="mt-4 inline-flex items-center gap-2 text-xs text-[#A1A1AA] cursor-pointer">
            <input
              type="checkbox"
              checked={includeArchived}
              onChange={(e) => setIncludeArchived(e.target.checked)}
              className="rounded border-white/20 bg-[#111111] accent-[#5795F5]"
            />
            Include archived repositories
          </label>
        </div>

        {error && <p className="text-xs text-[#F16B72]">{error}</p>}

        <button
          type="submit"
          disabled={submitting || !query.trim()}
          className="w-full sm:w-auto px-5 py-2.5 rounded-lg bg-[#5795F5] hover:bg-[#4684e4] disabled:opacity-50 text-white text-sm font-medium inline-flex items-center justify-center gap-2 transition-colors cursor-pointer"
        >
          <Search className="w-4 h-4" />
          {submitting ? 'Launching Search...' : 'Run Multi-Query Search'}
        </button>
      </form>
    </div>
  );
}
