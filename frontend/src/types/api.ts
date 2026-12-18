export interface Repository {
  id: number;
  github_id: number;
  full_name: string;
  owner: string;
  name: string;
  description: string | null;
  html_url: string;
  homepage_url: string | null;
  language: string | null;
  topics: string[];
  stars_count: number;
  forks_count: number;
  open_issues_count: number;
  watchers_count: number;
  default_branch: string | null;
  license_name: string | null;
  license_spdx: string | null;
  is_archived: boolean;
  is_fork: boolean;
  has_readme: boolean | null;
  readme_excerpt: string | null;
  github_created_at: string | null;
  github_updated_at: string | null;
  github_pushed_at: string | null;
  last_synced_at: string;
}

export interface SearchResultItem {
  repository: Repository;
  matched_queries: string[];
  relevance_score: number;
  score_breakdown: Record<string, number>;
  explanation: string;
  health_indicators: string[];
}

export interface SearchQueryItem {
  query_text: string;
  rationale: string | null;
  is_adaptive: boolean;
}

export interface SearchExecutionItem {
  query_text: string;
  status: 'completed' | 'partial' | 'failed';
  pages_fetched: number;
  items_returned: number;
  total_count_reported: number;
  incomplete_results: boolean;
  hit_result_ceiling: boolean;
  rate_limit_delays: number;
  error_message: string | null;
}

export interface SearchStatusResponse {
  id: string;
  user_query: string;
  status: 'pending' | 'running' | 'completed' | 'cancelled' | 'failed';
  language_filter: string | null;
  min_stars: number | null;
  include_archived: boolean;
  ranking_mode: string;
  queries_generated: number;
  queries_completed: number;
  pages_retrieved: number;
  results_collected: number;
  duplicates_removed: number;
  unique_repos_found: number;
  incomplete_searches: number;
  failed_requests: number;
  rate_limit_delays: number;
  current_activity: string | null;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
  queries: SearchQueryItem[];
  executions: SearchExecutionItem[];
  results: SearchResultItem[];
  total_filtered_results: number;
}

export interface SearchHistorySummary {
  id: string;
  user_query: string;
  status: string;
  unique_repos_found: number;
  created_at: string;
}

export interface TrendingItem {
  repository: Repository;
  star_growth: number | null;
  growth_percentage: number | null;
  has_sufficient_history: boolean;
  baseline_observed_at: string | null;
}

export interface TrendingResponse {
  period: string;
  tracked_repositories: number;
  total_snapshots: number;
  items: TrendingItem[];
}

export interface CompareItem {
  repository: Repository;
  health_indicators: string[];
  project_age_days: number | null;
}

export interface LanguageCount {
  language: string;
  count: number;
}
