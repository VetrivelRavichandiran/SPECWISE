import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  LayoutDashboard, FolderKanban, FileText, Shield, AlertTriangle,
  Settings, LogOut, Menu, X, Zap, ChevronDown, MessageSquare,
  BarChart3, GitGraph
} from 'lucide-react';
import { cn } from '../lib/utils';

interface AppLayoutProps {
  children: React.ReactNode;
}

export default function AppLayout({ children }: AppLayoutProps) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navItems = [
    { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
    { to: '/projects', icon: FolderKanban, label: 'Projects' },
  ];

  return (
    <div className="min-h-screen bg-surface-50 dark:bg-midnight-900">
      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          'fixed top-0 left-0 z-50 h-full w-64 bg-white dark:bg-midnight-800 border-r border-graphite-200 dark:border-midnight-700 transform transition-transform duration-300 lg:translate-x-0',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center justify-between h-16 px-6 border-b border-graphite-200 dark:border-midnight-700">
            <Link to="/dashboard" className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
                <Zap className="w-5 h-5 text-white" />
              </div>
              <span className="text-lg font-bold text-graphite-900 dark:text-white">SPECWISE</span>
            </Link>
            <button
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden p-1 rounded hover:bg-surface-100 dark:hover:bg-midnight-700"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
            {navItems.map((item) => {
              const isActive = location.pathname === item.to ||
                (item.to !== '/dashboard' && location.pathname.startsWith(item.to));
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  onClick={() => setSidebarOpen(false)}
                  className={cn(
                    'sidebar-link',
                    isActive && 'sidebar-link-active'
                  )}
                >
                  <item.icon className="w-4 h-4" />
                  {item.label}
                </Link>
              );
            })}

            {/* Project-specific nav (shown when in a project) */}
            {location.pathname.includes('/projects/') && (
              <div className="pt-4 mt-4 border-t border-graphite-200 dark:border-midnight-700 space-y-1">
                <p className="px-3 py-2 text-xs font-semibold text-graphite-400 dark:text-graphite-500 uppercase tracking-wider">
                  Analysis
                </p>
                {[
                  { to: location.pathname, icon: FileText, label: 'Requirements' },
                  { to: `${location.pathname}/findings`, icon: AlertTriangle, label: 'Findings' },
                  { to: `${location.pathname}/risks`, icon: Shield, label: 'Risks' },
                  { to: `${location.pathname}/graph`, icon: GitGraph, label: 'Evidence Graph' },
                  { to: `${location.pathname}/reports`, icon: BarChart3, label: 'Reports' },
                  { to: `${location.pathname}/assistant`, icon: MessageSquare, label: 'AI Assistant' },
                ].map((item) => (
                  <Link
                    key={item.to}
                    to={item.to}
                    onClick={() => setSidebarOpen(false)}
                    className={cn(
                      'sidebar-link',
                      location.pathname === item.to && 'sidebar-link-active'
                    )}
                  >
                    <item.icon className="w-4 h-4" />
                    {item.label}
                  </Link>
                ))}
              </div>
            )}
          </nav>

          {/* User menu */}
          <div className="p-3 border-t border-graphite-200 dark:border-midnight-700">
            <div className="relative">
              <button
                onClick={() => setUserMenuOpen(!userMenuOpen)}
                className="flex items-center gap-3 w-full p-2 rounded-lg hover:bg-surface-100 dark:hover:bg-midnight-700 transition-colors"
              >
                <div className="w-8 h-8 rounded-full bg-brand-100 dark:bg-brand-900/40 flex items-center justify-center text-brand-700 dark:text-brand-300 text-sm font-semibold">
                  {user?.full_name?.[0]?.toUpperCase() || user?.email[0].toUpperCase()}
                </div>
                <div className="flex-1 text-left min-w-0">
                  <p className="text-sm font-medium text-graphite-900 dark:text-white truncate">
                    {user?.full_name || user?.email}
                  </p>
                  <p className="text-xs text-graphite-500 dark:text-graphite-400 truncate">
                    {user?.email}
                  </p>
                </div>
                <ChevronDown className="w-4 h-4 text-graphite-400" />
              </button>

              {userMenuOpen && (
                <div className="absolute bottom-full left-0 w-full mb-1 bg-white dark:bg-midnight-700 rounded-lg shadow-soft border border-graphite-200 dark:border-midnight-600 py-1 z-50">
                  <Link
                    to="/settings"
                    onClick={() => { setUserMenuOpen(false); setSidebarOpen(false); }}
                    className="flex items-center gap-3 px-3 py-2 text-sm text-graphite-700 dark:text-graphite-300 hover:bg-surface-100 dark:hover:bg-midnight-600"
                  >
                    <Settings className="w-4 h-4" />
                    Settings
                  </Link>
                  <button
                    onClick={handleLogout}
                    className="flex items-center gap-3 w-full px-3 py-2 text-sm text-danger-600 dark:text-danger-400 hover:bg-surface-100 dark:hover:bg-midnight-600"
                  >
                    <LogOut className="w-4 h-4" />
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="lg:ml-64">
        {/* Top bar */}
        <header className="sticky top-0 z-30 h-16 bg-white/80 dark:bg-midnight-800/80 backdrop-blur-md border-b border-graphite-200 dark:border-midnight-700">
          <div className="flex items-center justify-between h-full px-4 sm:px-6">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg hover:bg-surface-100 dark:hover:bg-midnight-700"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="flex-1" />
            <div className="flex items-center gap-3">
              <span className="text-sm text-graphite-500 dark:text-graphite-400 hidden sm:block">
                {new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric' })}
              </span>
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="p-4 sm:p-6 lg:p-8">
          {children}
        </main>
      </div>
    </div>
  );
}
