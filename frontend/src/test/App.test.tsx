import { describe, it, expect, vi, beforeEach } from 'vitest';
import '@testing-library/jest-dom/vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { CompareProvider } from '../context/CompareContext';
import { DashboardPage } from '../pages/DashboardPage';
import { TrendingPage } from '../pages/TrendingPage';
import { ComparePage } from '../pages/ComparePage';
import { RepoCard } from '../components/RepoCard';

function wrap(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <CompareProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </CompareProvider>
    </QueryClientProvider>
  );
}

describe('RepoLens Frontend', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ items: [], tracked_repositories: 0, total_snapshots: 0 }),
    }) as any;
  });

  it('renders Dashboard with search bar', () => {
    wrap(<DashboardPage />);
    expect(screen.getByText(/Explore the open-source universe/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Describe what you want to build/i)).toBeInTheDocument();
  });

  it('renders Trending tabs', () => {
    wrap(<TrendingPage />);
    expect(screen.getByText('Daily (24h)')).toBeInTheDocument();
    expect(screen.getByText('Weekly (7d)')).toBeInTheDocument();
    expect(screen.getByText('Monthly (30d)')).toBeInTheDocument();
    expect(screen.getByText('All Time')).toBeInTheDocument();
  });

  it('renders Compare empty state', () => {
    wrap(<ComparePage />);
    expect(screen.getByText(/Select up to 3 repositories/i)).toBeInTheDocument();
  });

  it('renders RepoCard and toggles score breakdown', () => {
    wrap(
      <RepoCard
        repository={{
          id: 1,
          github_id: 123,
          full_name: 'skylot/jadx',
          owner: 'skylot',
          name: 'jadx',
          description: 'Dex to Java decompiler',
          html_url: 'https://github.com/skylot/jadx',
          homepage_url: null,
          language: 'Java',
          topics: ['android', 'apk'],
          stars_count: 40000,
          forks_count: 4500,
          open_issues_count: 100,
          watchers_count: 40000,
          default_branch: 'master',
          license_name: 'Apache-2.0',
          license_spdx: 'Apache-2.0',
          is_archived: false,
          is_fork: false,
          has_readme: true,
          readme_excerpt: null,
          github_created_at: null,
          github_updated_at: null,
          github_pushed_at: '2026-12-01T00:00:00Z',
          last_synced_at: '2026-12-18T00:00:00Z',
        }}
        relevanceScore={88.5}
        scoreBreakdown={{ search_relevance: 35, technology_match: 20 }}
        explanation="Recommended because it matches android and apk."
        healthIndicators={['good_documentation']}
      />
    );

    expect(screen.getByText('skylot/jadx')).toBeInTheDocument();
    expect(screen.getByText('Score: 88.5')).toBeInTheDocument();
    fireEvent.click(screen.getByText('Score breakdown'));
    expect(screen.getByText('search relevance')).toBeInTheDocument();
  });
});
