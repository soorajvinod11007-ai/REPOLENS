import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { CompareProvider } from './context/CompareContext';
import { Layout } from './components/Layout';
import { DashboardPage } from './pages/DashboardPage';
import { SmartSearchPage } from './pages/SmartSearchPage';
import { SearchResultsPage } from './pages/SearchResultsPage';
import { RepoDetailPage } from './pages/RepoDetailPage';
import { TrendingPage } from './pages/TrendingPage';
import { ComparePage } from './pages/ComparePage';
import { SettingsPage } from './pages/SettingsPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30_000,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <CompareProvider>
        <BrowserRouter>
          <Layout>
            <Routes>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/search" element={<SmartSearchPage />} />
              <Route path="/search/:searchId" element={<SearchResultsPage />} />
              <Route path="/repositories/:owner/:repo" element={<RepoDetailPage />} />
              <Route path="/trending" element={<TrendingPage />} />
              <Route path="/compare" element={<ComparePage />} />
              <Route path="/settings" element={<SettingsPage />} />
            </Routes>
          </Layout>
        </BrowserRouter>
      </CompareProvider>
    </QueryClientProvider>
  );
}
