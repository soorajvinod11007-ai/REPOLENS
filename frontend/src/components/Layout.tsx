import { useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import {
  Compass,
  GitCompare,
  LayoutDashboard,
  Menu,
  Search,
  Settings,
  TrendingUp,
  X,
} from 'lucide-react';
import { useCompare } from '../context/CompareContext';

const navItems = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/search', label: 'Smart Search', icon: Search },
  { to: '/trending', label: 'Trending', icon: TrendingUp },
  { to: '/compare', label: 'Compare', icon: GitCompare },
  { to: '/settings', label: 'Settings', icon: Settings },
];

function getPageTitle(pathname: string): string {
  if (pathname === '/') return 'Overview';
  if (pathname === '/search') return 'Smart Search';
  if (pathname.startsWith('/search/')) return 'Search Results';
  if (pathname.startsWith('/repositories/')) return 'Repository Details';
  if (pathname === '/trending') return 'Trending Analytics';
  if (pathname === '/compare') return 'Repository Comparison';
  if (pathname === '/settings') return 'Settings';
  return 'RepoLens';
}

export function Layout({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { selected } = useCompare();
  const location = useLocation();
  const pageTitle = getPageTitle(location.pathname);

  return (
    <div className="min-h-screen bg-[#111111] text-[#F5F5F5] flex flex-col md:flex-row">
      {/* Mobile Header */}
      <header className="md:hidden flex items-center justify-between px-4 py-3 border-b border-white/[0.08] bg-[#0D0D0D]">
        <Link to="/" className="flex items-center gap-2 font-semibold tracking-tight text-[#F5F5F5]">
          <Compass className="w-5 h-5 text-[#5795F5]" />
          <span>RepoLens</span>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(!mobileOpen)}
          aria-label="Toggle navigation"
          className="p-2 rounded-lg text-[#A1A1AA] hover:text-[#F5F5F5] hover:bg-white/5 transition-colors"
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </header>

      {/* Narrow Vertical Icon Sidebar (Desktop) + Drawer (Mobile) */}
      <aside
        className={`${
          mobileOpen ? 'block' : 'hidden'
        } md:flex flex-col items-center justify-between shrink-0 w-full md:w-16 border-r border-white/[0.08] bg-[#0D0D0D] py-4 px-3 md:px-2`}
      >
        <div className="w-full flex flex-col items-center gap-6">
          <Link
            to="/"
            title="RepoLens"
            className="hidden md:flex w-10 h-10 rounded-xl bg-[#171717] border border-white/[0.08] items-center justify-center text-[#5795F5] hover:border-[#5795F5]/40 transition-colors"
          >
            <Compass className="w-5 h-5" />
          </Link>

          <nav className="w-full space-y-1.5 flex flex-col items-stretch md:items-center">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                onClick={() => setMobileOpen(false)}
                title={label}
                aria-label={label}
                className={({ isActive }) =>
                  `relative flex items-center md:justify-center gap-3 px-3 md:px-0 md:w-10 md:h-10 py-2.5 md:py-0 rounded-xl text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-[#5795F5]/15 text-[#5795F5] border border-[#5795F5]/30'
                      : 'text-[#A1A1AA] hover:text-[#F5F5F5] hover:bg-[#171717] border border-transparent'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="md:hidden">{label}</span>
                {to === '/compare' && selected.length > 0 && (
                  <span className="md:absolute md:-top-1 md:-right-1 px-1.5 py-0.5 text-[10px] font-semibold rounded-full bg-[#5795F5] text-white leading-none">
                    {selected.length}
                  </span>
                )}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="hidden md:flex flex-col items-center gap-2 text-[10px] text-[#71717A]">
          <span>v1.0</span>
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Compact Top Header */}
        <header className="hidden md:flex items-center justify-between px-6 py-3 border-b border-white/[0.08] bg-[#111111]">
          <div className="flex items-center gap-3">
            <h2 className="text-sm font-semibold text-[#F5F5F5]">{pageTitle}</h2>
          </div>
          <div className="flex items-center gap-2">
            <Link
              to="/search"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-[#171717] hover:bg-[#242424] text-[#F5F5F5] border border-white/[0.08] transition-colors"
            >
              <Search className="w-3.5 h-3.5 text-[#5795F5]" />
              Quick Search
            </Link>
            <Link
              to="/settings"
              aria-label="Settings"
              className="p-2 rounded-lg bg-[#171717] text-[#A1A1AA] hover:text-[#F5F5F5] hover:bg-[#242424] border border-white/[0.08] transition-colors"
            >
              <Settings className="w-4 h-4" />
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6 max-w-7xl mx-auto w-full">{children}</main>
      </div>
    </div>
  );
}
