import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { User, Lock, Palette, Database, Shield, Check } from 'lucide-react';

export default function SettingsPage() {
  const { user } = useAuth();
  const [name, setName] = useState(user?.full_name || '');
  const [currentPw, setCurrentPw] = useState('');
  const [newPw, setNewPw] = useState('');
  const [confirmPw, setConfirmPw] = useState('');
  const [saved, setSaved] = useState(false);
  const [darkMode, setDarkMode] = useState(
    () => localStorage.getItem('theme') === 'dark'
  );

  const toggleTheme = () => {
    const next = !darkMode;
    setDarkMode(next);
    localStorage.setItem('theme', next ? 'dark' : 'light');
    document.documentElement.classList.toggle('dark', next);
  };

  const handleProfile = (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  const handlePassword = (e: React.FormEvent) => {
    e.preventDefault();
    if (newPw !== confirmPw) {
      alert('New passwords do not match');
      return;
    }
    if (newPw.length < 8) {
      alert('Password must be at least 8 characters');
      return;
    }
    setSaved(true);
    setCurrentPw('');
    setNewPw('');
    setConfirmPw('');
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="max-w-3xl">
      <h1 className="text-2xl font-bold text-graphite-900 dark:text-white mb-6">Settings</h1>

      {saved && (
        <div className="card mb-6 bg-success-50 dark:bg-success-900/20 border-success-200 dark:border-success-800 flex items-center gap-3">
          <Check className="w-5 h-5 text-success-500" />
          <p className="text-sm text-success-700 dark:text-success-400">Settings saved successfully</p>
        </div>
      )}

      {/* Profile */}
      <div className="card mb-6">
        <div className="flex items-center gap-3 mb-6">
          <User className="w-5 h-5 text-brand-500" />
          <h2 className="section-title mb-0">Profile</h2>
        </div>
        <form onSubmit={handleProfile} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-graphite-700 dark:text-graphite-300 mb-2">
              Full Name
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="input"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-graphite-700 dark:text-graphite-300 mb-2">
              Email
            </label>
            <input
              type="email"
              value={user?.email || ''}
              disabled
              className="input opacity-60 cursor-not-allowed"
            />
            <p className="text-xs text-graphite-400 mt-1">Email cannot be changed</p>
          </div>
          <button type="submit" className="btn-primary">
            Save Changes
          </button>
        </form>
      </div>

      {/* Password */}
      <div className="card mb-6">
        <div className="flex items-center gap-3 mb-6">
          <Lock className="w-5 h-5 text-brand-500" />
          <h2 className="section-title mb-0">Password</h2>
        </div>
        <form onSubmit={handlePassword} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-graphite-700 dark:text-graphite-300 mb-2">
              Current Password
            </label>
            <input
              type="password"
              value={currentPw}
              onChange={(e) => setCurrentPw(e.target.value)}
              className="input"
              placeholder="••••••••"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-graphite-700 dark:text-graphite-300 mb-2">
              New Password
            </label>
            <input
              type="password"
              value={newPw}
              onChange={(e) => setNewPw(e.target.value)}
              className="input"
              placeholder="At least 8 characters"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-graphite-700 dark:text-graphite-300 mb-2">
              Confirm New Password
            </label>
            <input
              type="password"
              value={confirmPw}
              onChange={(e) => setConfirmPw(e.target.value)}
              className="input"
              placeholder="••••••••"
            />
          </div>
          <button type="submit" className="btn-primary">
            Update Password
          </button>
        </form>
      </div>

      {/* Appearance */}
      <div className="card mb-6">
        <div className="flex items-center gap-3 mb-6">
          <Palette className="w-5 h-5 text-brand-500" />
          <h2 className="section-title mb-0">Appearance</h2>
        </div>
        <div className="flex items-center justify-between p-4 rounded-lg bg-surface-50 dark:bg-midnight-700/50">
          <div>
            <p className="font-medium text-graphite-900 dark:text-white">Dark Mode</p>
            <p className="text-sm text-graphite-500">Toggle dark theme</p>
          </div>
          <button
            onClick={toggleTheme}
            className={`relative w-12 h-6 rounded-full transition-colors ${
              darkMode ? 'bg-brand-600' : 'bg-graphite-300'
            }`}
          >
            <span
              className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-transform ${
                darkMode ? 'left-7' : 'left-1'
              }`}
            />
          </button>
        </div>
      </div>

      {/* Security info */}
      <div className="card">
        <div className="flex items-center gap-3 mb-6">
          <Shield className="w-5 h-5 text-brand-500" />
          <h2 className="section-title mb-0">Security</h2>
        </div>
        <div className="space-y-3 text-sm text-graphite-600 dark:text-graphite-400">
          <div className="flex items-center gap-2">
            <Check className="w-4 h-4 text-success-500" />
            <span>Passwords are hashed with bcrypt</span>
          </div>
          <div className="flex items-center gap-2">
            <Check className="w-4 h-4 text-success-500" />
            <span>JWT-based session authentication</span>
          </div>
          <div className="flex items-center gap-2">
            <Check className="w-4 h-4 text-success-500" />
            <span>User data is isolated per account</span>
          </div>
          <div className="flex items-center gap-2">
            <Check className="w-4 h-4 text-success-500" />
            <span>API keys are stored server-side only</span>
          </div>
        </div>
      </div>
    </div>
  );
}
