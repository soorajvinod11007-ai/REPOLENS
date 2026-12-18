import { useQuery } from '@tanstack/react-query';
import { GitCompare, Loader2, Trash2 } from 'lucide-react';
import { useCompare } from '../context/CompareContext';
import { api } from '../services/api';

export function ComparePage() {
  const { selected, removeRepo, clear } = useCompare();

  const { data, isLoading, error } = useQuery({
    queryKey: ['compare', selected],
    queryFn: () => api.compare(selected),
    enabled: selected.length > 0,
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-tight flex items-center gap-2 text-[#F5F5F5]">
            <GitCompare className="w-5 h-5 text-[#5795F5]" />
            Repository Comparison
          </h1>
          <p className="mt-1 text-xs md:text-sm text-[#A1A1AA]">Compare up to 3 repositories side-by-side.</p>
        </div>
        {selected.length > 0 && (
          <button
            type="button"
            onClick={clear}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs bg-[#171717] text-[#F5F5F5] border border-white/[0.08] hover:bg-[#242424]"
          >
            <Trash2 className="w-3.5 h-3.5" /> Clear All
          </button>
        )}
      </div>

      {selected.length === 0 ? (
        <div className="rl-panel rounded-xl p-8 text-center text-sm text-[#A1A1AA]">
          Select up to 3 repositories from Search Results or Trending using the "Compare" button.
        </div>
      ) : isLoading ? (
        <div className="flex items-center gap-2 text-sm text-[#A1A1AA]">
          <Loader2 className="w-4 h-4 animate-spin text-[#5795F5]" />
          Loading comparison...
        </div>
      ) : error ? (
        <div className="rounded-xl border border-[#F16B72]/30 bg-[#F16B72]/10 p-5 text-sm text-[#F16B72]">
          {(error as Error).message}
        </div>
      ) : data ? (
        <div className="overflow-x-auto rl-panel rounded-xl">
          <table className="w-full text-sm text-left">
            <thead className="border-b border-white/[0.08] bg-[#1D1D1D]">
              <tr>
                <th className="p-4 text-xs text-[#A1A1AA] font-medium">Metric</th>
                {data.items.map((item) => (
                  <th key={item.repository.full_name} className="p-4 font-semibold text-[#5795F5]">
                    <div className="flex items-center justify-between gap-2">
                      <span>{item.repository.full_name}</span>
                      <button
                        type="button"
                        onClick={() => removeRepo(item.repository.full_name)}
                        className="text-xs text-[#71717A] hover:text-[#F16B72]"
                      >
                        Remove
                      </button>
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.08] text-xs">
              <tr>
                <td className="p-4 text-[#A1A1AA]">Stars</td>
                {data.items.map((i) => (
                  <td key={i.repository.full_name} className="p-4 font-semibold text-[#F5F5F5]">
                    {i.repository.stars_count.toLocaleString()}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 text-[#A1A1AA]">Forks</td>
                {data.items.map((i) => (
                  <td key={i.repository.full_name} className="p-4 text-[#F5F5F5]">
                    {i.repository.forks_count.toLocaleString()}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 text-[#A1A1AA]">Language</td>
                {data.items.map((i) => (
                  <td key={i.repository.full_name} className="p-4 text-[#F5F5F5]">
                    {i.repository.language || 'Unknown'}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 text-[#A1A1AA]">Licence</td>
                {data.items.map((i) => (
                  <td key={i.repository.full_name} className="p-4 text-[#F5F5F5]">
                    {i.repository.license_spdx || i.repository.license_name || 'Unknown'}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 text-[#A1A1AA]">Archived</td>
                {data.items.map((i) => (
                  <td key={i.repository.full_name} className="p-4 text-[#F5F5F5]">
                    {i.repository.is_archived ? 'Yes' : 'No'}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 text-[#A1A1AA]">Project Age</td>
                {data.items.map((i) => (
                  <td key={i.repository.full_name} className="p-4 text-[#F5F5F5]">
                    {i.project_age_days !== null ? `${i.project_age_days} days` : 'Unknown'}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 text-[#A1A1AA]">Health Indicators</td>
                {data.items.map((i) => (
                  <td key={i.repository.full_name} className="p-4 text-[#A1A1AA]">
                    {i.health_indicators.length > 0
                      ? i.health_indicators.map((h) => h.replace(/_/g, ' ')).join(', ')
                      : 'None flagged'}
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
