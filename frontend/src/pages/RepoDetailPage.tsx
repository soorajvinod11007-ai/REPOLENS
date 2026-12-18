import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { AlertTriangle, Archive, ExternalLink, GitCompare, GitFork, Loader2, RefreshCw, Scale, Star } from 'lucide-react';
import { api } from '../services/api';
import { useCompare } from '../context/CompareContext';

export function RepoDetailPage() {
  const { owner, repo } = useParams<{ owner: string; repo: string }>();
  const { selected, toggleRepo } = useCompare();

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['repo', owner, repo],
    queryFn: () => api.getRepository(owner!, repo!),
    enabled: Boolean(owner && repo),
  });

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 text-sm text-[#A1A1AA]">
        <Loader2 className="w-4 h-4 animate-spin text-[#5795F5]" />
        Loading repository details...
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="rounded-xl border border-[#F16B72]/30 bg-[#F16B72]/10 p-5 text-sm text-[#F16B72]">
        {(error as Error)?.message || 'Repository not found'}
      </div>
    );
  }

  const { repository, health_indicators } = data;
  const isSelected = selected.includes(repository.full_name);

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="rl-panel rounded-xl p-6">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-xl font-semibold text-[#F5F5F5]">{repository.full_name}</h1>
              {repository.is_archived && (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs bg-[#F59E45]/15 text-[#F59E45] border border-[#F59E45]/30">
                  <Archive className="w-3 h-3" /> Archived
                </span>
              )}
            </div>
            <p className="mt-2 text-sm text-[#A1A1AA] leading-relaxed">
              {repository.description || 'No description provided.'}
            </p>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() => toggleRepo(repository.full_name)}
              className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border transition-colors ${
                isSelected
                  ? 'bg-[#5795F5] text-white border-[#5795F5]'
                  : 'bg-[#1D1D1D] text-[#F5F5F5] border-white/[0.08] hover:bg-[#242424]'
              }`}
            >
              <GitCompare className="w-3.5 h-3.5" />
              {isSelected ? 'Selected' : 'Compare'}
            </button>
            <button
              type="button"
              onClick={() => refetch()}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium bg-[#1D1D1D] text-[#F5F5F5] border border-white/[0.08] hover:bg-[#242424]"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Refresh
            </button>
            <a
              href={repository.html_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium bg-[#5795F5] hover:bg-[#4684e4] text-white"
            >
              Open on GitHub <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>
        </div>

        <div className="mt-6 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
          <div className="rl-panel-secondary rounded-lg p-3">
            <div className="text-[#71717A] flex items-center gap-1"><Star className="w-3.5 h-3.5 text-[#F59E45]" /> Stars</div>
            <div className="text-base font-semibold text-[#F5F5F5] mt-1">{repository.stars_count.toLocaleString()}</div>
          </div>
          <div className="rl-panel-secondary rounded-lg p-3">
            <div className="text-[#71717A] flex items-center gap-1"><GitFork className="w-3.5 h-3.5" /> Forks</div>
            <div className="text-base font-semibold text-[#F5F5F5] mt-1">{repository.forks_count.toLocaleString()}</div>
          </div>
          <div className="rl-panel-secondary rounded-lg p-3">
            <div className="text-[#71717A]">Language</div>
            <div className="text-base font-semibold text-[#F5F5F5] mt-1">{repository.language || 'Unknown'}</div>
          </div>
          <div className="rl-panel-secondary rounded-lg p-3">
            <div className="text-[#71717A] flex items-center gap-1"><Scale className="w-3.5 h-3.5" /> Licence</div>
            <div className="text-base font-semibold text-[#F5F5F5] mt-1 truncate">
              {repository.license_spdx || repository.license_name || 'Unknown'}
            </div>
          </div>
        </div>

        {health_indicators.length > 0 && (
          <div className="mt-5 pt-4 border-t border-white/[0.08]">
            <div className="text-xs font-medium text-[#A1A1AA] mb-2">Health Indicators</div>
            <div className="flex flex-wrap gap-2">
              {health_indicators.map((ind) => (
                <span
                  key={ind}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs bg-[#1D1D1D] text-[#F5F5F5] border border-white/[0.08]"
                >
                  <AlertTriangle className="w-3 h-3 text-[#F59E45]" />
                  {ind.replace(/_/g, ' ')}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {repository.readme_excerpt && (
        <div className="rl-panel rounded-xl p-6">
          <h2 className="text-sm font-semibold text-[#F5F5F5] mb-3">README Excerpt</h2>
          <pre className="text-xs text-[#A1A1AA] whitespace-pre-wrap font-mono bg-[#111111] p-4 rounded-lg border border-white/[0.08] overflow-x-auto">
            {repository.readme_excerpt}
          </pre>
        </div>
      )}
    </div>
  );
}
