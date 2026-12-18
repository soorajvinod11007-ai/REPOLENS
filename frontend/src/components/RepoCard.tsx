import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  Archive,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  GitCompare,
  GitFork,
  Scale,
  Star,
} from 'lucide-react';
import type { Repository } from '../types/api';
import { useCompare } from '../context/CompareContext';

interface RepoCardProps {
  repository: Repository;
  relevanceScore?: number;
  scoreBreakdown?: Record<string, number>;
  explanation?: string;
  healthIndicators?: string[];
}

export function RepoCard({
  repository,
  relevanceScore,
  scoreBreakdown,
  explanation,
  healthIndicators = [],
}: RepoCardProps) {
  const [showBreakdown, setShowBreakdown] = useState(false);
  const { selected, toggleRepo } = useCompare();
  const isSelected = selected.includes(repository.full_name);

  return (
    <div className="rl-panel rounded-xl p-4 hover:border-[#5795F5]/40 transition-colors">
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <Link
              to={`/repositories/${repository.owner}/${repository.name}`}
              className="text-sm font-semibold text-[#F5F5F5] hover:text-[#5795F5] transition-colors truncate"
            >
              {repository.full_name}
            </Link>
            {repository.is_archived && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] bg-[#F59E45]/15 text-[#F59E45] border border-[#F59E45]/30">
                <Archive className="w-3 h-3" /> Archived
              </span>
            )}
            {relevanceScore !== undefined && (
              <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[#5795F5]/15 text-[#5795F5] border border-[#5795F5]/30">
                Score: {relevanceScore.toFixed(1)}
              </span>
            )}
          </div>
          <p className="mt-1 text-xs text-[#A1A1AA] line-clamp-2 leading-relaxed">
            {repository.description || 'No description provided.'}
          </p>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => toggleRepo(repository.full_name)}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
              isSelected
                ? 'bg-[#5795F5] text-white border-[#5795F5]'
                : 'bg-[#1D1D1D] text-[#F5F5F5] border-white/[0.08] hover:bg-[#242424]'
            }`}
          >
            <GitCompare className="w-3.5 h-3.5" />
            {isSelected ? 'Selected' : 'Compare'}
          </button>
          <a
            href={repository.html_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium bg-[#1D1D1D] text-[#F5F5F5] border border-white/[0.08] hover:bg-[#242424] transition-colors"
          >
            GitHub <ExternalLink className="w-3 h-3" />
          </a>
        </div>
      </div>

      {explanation && (
        <p className="mt-3 text-xs text-[#A1A1AA] bg-[#1D1D1D] border border-white/[0.08] rounded-lg px-3 py-2">
          {explanation}
        </p>
      )}

      <div className="mt-3.5 flex flex-wrap items-center gap-4 text-xs text-[#A1A1AA]">
        <span className="inline-flex items-center gap-1 text-[#F5F5F5] font-medium">
          <Star className="w-3.5 h-3.5 text-[#F59E45]" />
          {repository.stars_count.toLocaleString()}
        </span>
        <span className="inline-flex items-center gap-1">
          <GitFork className="w-3.5 h-3.5" />
          {repository.forks_count.toLocaleString()}
        </span>
        {repository.language && (
          <span className="px-2 py-0.5 rounded bg-[#242424] text-[#F5F5F5] border border-white/[0.08]">
            {repository.language}
          </span>
        )}
        <span className="inline-flex items-center gap-1">
          <Scale className="w-3.5 h-3.5" />
          {repository.license_spdx || repository.license_name || 'Unknown'}
        </span>
        {repository.github_pushed_at && (
          <span className="text-[#71717A]">Pushed: {new Date(repository.github_pushed_at).toLocaleDateString()}</span>
        )}
      </div>

      {healthIndicators.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {healthIndicators.map((ind) => (
            <span
              key={ind}
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] bg-[#1D1D1D] text-[#A1A1AA] border border-white/[0.08]"
            >
              {ind === 'archived' || ind === 'outdated_activity' || ind === 'no_detectable_license' ? (
                <AlertTriangle className="w-3 h-3 text-[#F59E45]" />
              ) : null}
              {ind.replace(/_/g, ' ')}
            </span>
          ))}
        </div>
      )}

      {scoreBreakdown && (
        <div className="mt-3 pt-2.5 border-t border-white/[0.08]">
          <button
            type="button"
            onClick={() => setShowBreakdown(!showBreakdown)}
            className="inline-flex items-center gap-1 text-xs text-[#A1A1AA] hover:text-[#5795F5] transition-colors"
          >
            {showBreakdown ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            Score breakdown
          </button>
          {showBreakdown && (
            <div className="mt-2 grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
              {Object.entries(scoreBreakdown).map(([k, v]) => (
                <div key={k} className="bg-[#1D1D1D] border border-white/[0.08] rounded px-2.5 py-1.5 flex justify-between">
                  <span className="text-[#A1A1AA]">{k.replace(/_/g, ' ')}</span>
                  <span className="text-[#5795F5] font-semibold">{v}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
