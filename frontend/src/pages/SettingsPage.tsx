import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { authAPI } from '../services/api';
import { User, Lock, Palette, Shield, Check, Loader2, AlertCircle } from 'lucide-react';

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const [name, setName] = useState(user?.full_name || '');
  const [currentPw, setCurrentPw] = useState('');
  const [newPw, setNewPw] = useState('');
  const [confirmPw, setConfirmPw] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);
  const [darkMode, setDarkMode] = useState(
    () => localStorage.getItem('theme') !== 'light'
  );

  const toggleTheme = () => {
    const next = !darkMode;
    setDarkMode(next);
    localStorage.setItem('theme', next ? 'dark' : 'light');
    document.documentElement.classList.toggle('dark', next);
  };

  const showResult = (text: string) => {
    setMessage(text);
    setError('');
    setTimeout(() => setMessage(''), 4000);
  };

  const handleProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    setError('');
    try {
      await authAPI.updateProfile({ full_name: name });
      await refreshUser();
      showResult('Profile saved.');
    } catch (err: any) {
      setError(err.message || 'Could not save the profile.');
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (newPw !== confirmPw) {
      setError('The new passwords do not match.');
      return;
    }
    if (newPw.length < 8) {
      setError('The password must have at least 8 characters.');
      return;
    }
    setSavingPassword(true);
    try {
      await authAPI.changePassword({ current_password: currentPw, new_password: newPw });
      showResult('Password updated.');
      setCurrentPw('');
      setNewPw('');
      setConfirmPw('');
    } catch (err: any) {
      setError(err.message || 'Could not update the password.');
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div className="max-w-3xl">
      <h1 className="text-2xl font-bold text-graphite-900 dark:text-white mb-6">Settings</h1>

      {message && (
        <div className="card mb-6 bg-success-50 dark:bg-success-900/20 border-success-200 dark:border-success-800 flex items-center gap-3">
          <Check className="w-5 h-5 text-success-500" />
          <p className="text-sm text-success-700 dark:text-success-400">{message}</p>
        </div>
      )}
      {error && (
        <div className="card mb-6 bg-danger-50 dark:bg-danger-900/20 border-danger-200 dark:border-danger-800 flex items-center gap-3">
          <AlertCircle className="w-5 h-5 text-danger-500" />
          <p className="text-sm text-danger-700 dark:text-danger-400">{error}</p>
        </div>
      )}

      <div className="card mb-6">
        <div className="flex items-center gap-3 mb-6">
          <User className="w-5 h-5 text-brand-500" />
          <h2 className="section-title mb-0">Profile</h2>
        </div>
        <form onSubmit={handleProfile} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-graphite-700 dark:text-graphite-300 mb-2">
              Full name
            </label>
            <input type="text" value={name} onChange={(e) => setName(e.target.value)} className="input" />
          </div>
          <div>
            <label className="block text-sm font-medium text-graphite-700 dark:text-graphite-300 mb-2">
              Email
            </label>
            <input type="email" value={user?.email || ''} disabled className="input opacity-60 cursor-not-allowed" />
            <p className="text-xs text-graphite-400 mt-1">The email cannot be changed.</p>
          </div>
          <button type="submit" disabled={savingProfile} className="btn-primary gap-2">
            {savingProfile && <Loader2 className="w-4 h-4 animate-spin" />}
            Save changes
          </button>
        </form>
      </div>

      <div className="card mb-6">
        <div className="flex items-center gap-3 mb-6">
          <Lock className="w-5 h-5 text-brand-500" />
          <h2 className="section-title mb-0">Password</h2>
        </div>
        <form onSubmit={handlePassword} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-graphite-700 dark:text-graphite-300 mb-2">
              Current password
            </label>
            <input type="password" value={currentPw} onChange={(e) => setCurrentPw(e.target.value)}
              className="input" required />
          </div>
          <div>
            <label className="block text-sm font-medium text-graphite-700 dark:text-graphite-300 mb-2">
              New password
            </label>
            <input type="password" value={newPw} onChange={(e) => setNewPw(e.target.value)}
              className="input" placeholder="At least 8 characters" required />
          </div>
          <div>
            <label className="block text-sm font-medium text-graphite-700 dark:text-graphite-300 mb-2">
              Confirm new password
            </label>
            <input type="password" value={confirmPw} onChange={(e) => setConfirmPw(e.target.value)}
              className="input" required />
          </div>
          <button type="submit" disabled={savingPassword} className="btn-primary gap-2">
            {savingPassword && <Loader2 className="w-4 h-4 animate-spin" />}
            Update password
          </button>
        </form>
      </div>

      <div className="card mb-6">
        <div className="flex items-center gap-3 mb-6">
          <Palette className="w-5 h-5 text-brand-500" />
          <h2 className="section-title mb-0">Appearance</h2>
        </div>
        <div className="flex items-center justify-between p-4 rounded-lg bg-surface-50 dark:bg-midnight-700/50">
          <div>
            <p className="font-medium text-graphite-900 dark:text-white">Dark mode</p>
            <p className="text-sm text-graphite-500">Use the dark theme.</p>
          </div>
          <button onClick={toggleTheme}
            className={`relative w-12 h-6 rounded-full transition-colors ${darkMode ? 'bg-brand-600' : 'bg-graphite-300'}`}
            aria-label="Toggle dark mode">
            <span className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-transform ${darkMode ? 'left-7' : 'left-1'}`} />
          </button>
        </div>
      </div>

      <div className="card">
        <div className="flex items-center gap-3 mb-6">
          <Shield className="w-5 h-5 text-brand-500" />
          <h2 className="section-title mb-0">Security</h2>
        </div>
        <div className="space-y-3 text-sm text-graphite-600 dark:text-graphite-400">
          {[
            'Passwords are hashed with bcrypt.',
            'Sessions use signed JWTs with an expiry.',
            'Every project is isolated to its owner.',
            'API keys stay on the server.',
          ].map((item) => (
            <div key={item} className="flex items-center gap-2">
              <Check className="w-4 h-4 text-success-500" /> <span>{item}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
