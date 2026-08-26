import React, { useState } from 'react';
import {
  Shield,
  LayoutDashboard,
  FilePlus2,
  ListFilter,
  Database,
  History,
  Sparkles,
  LogOut,
  UserCheck,
  Key,
  Check,
  X
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

interface Props {
  currentView: string;
  onNavigate: (view: string) => void;
  onOpenDemo: () => void;
}

export const Navbar: React.FC<Props> = ({ currentView, onNavigate, onOpenDemo }) => {
  const { user, logout } = useAuth();
  const [showKeyModal, setShowKeyModal] = useState<boolean>(false);
  const [apiKeyInput, setApiKeyInput] = useState<string>(() => localStorage.getItem('sentinel_gemini_key') || '');
  const [savedSuccess, setSavedSuccess] = useState<boolean>(false);
  const hasCustomKey = Boolean(apiKeyInput.trim() || localStorage.getItem('sentinel_gemini_key'));

  const handleSaveKey = () => {
    if (apiKeyInput.trim()) {
      localStorage.setItem('sentinel_gemini_key', apiKeyInput.trim());
    } else {
      localStorage.removeItem('sentinel_gemini_key');
    }
    window.dispatchEvent(new Event('sentinel_key_updated'));
    setSavedSuccess(true);
    setTimeout(() => {
      setSavedSuccess(false);
      setShowKeyModal(false);
    }, 1200);
  };

  const handleClearKey = () => {
    localStorage.removeItem('sentinel_gemini_key');
    setApiKeyInput('');
    window.dispatchEvent(new Event('sentinel_key_updated'));
    setSavedSuccess(true);
    setTimeout(() => {
      setSavedSuccess(false);
      setShowKeyModal(false);
    }, 1200);
  };

  const navItems = [
    { id: 'dashboard', label: 'HSE Dashboard', icon: LayoutDashboard },
    { id: 'submit', label: 'Report Ingestion', icon: FilePlus2 },
    { id: 'review_queue', label: 'Review Queue', icon: ListFilter },
    { id: 'datasets', label: 'Dataset & Model Registry', icon: Database },
    ...(user?.role === 'admin' ? [{ id: 'audit', label: 'Audit Trail', icon: History }] : [])
  ];

  return (
    <header className="sticky top-0 z-40 bg-industrial-900/95 backdrop-blur border-b border-industrial-800">
      {/* Top Problem Statement Banner */}
      <div className="bg-industrial-950 px-4 py-1 border-b border-industrial-800/80 flex items-center justify-between text-xs text-slate-400">
        <div className="flex items-center gap-2">
          <span className="inline-block w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <span className="font-semibold text-slate-300">Oil India Limited • Smart India Hackathon PS 165</span>
          <span className="text-slate-500">|</span>
          <span className="text-slate-400 hidden sm:inline">AI/NLP SIF Precursor Detection Engine</span>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-[11px] text-slate-400 font-mono">6 IOGP Life-Saving Rules Enforced</span>
        </div>
      </div>

      {/* Main Navigation Bar */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Left: Brand */}
        <div className="flex items-center gap-8">
          <button
            onClick={() => onNavigate('dashboard')}
            className="flex items-center gap-3 text-left group"
          >
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-amber-500 to-red-600 p-0.5 shadow-lg shadow-amber-500/10 flex items-center justify-center">
              <div className="w-full h-full bg-industrial-900 rounded-[7px] flex items-center justify-center">
                <Shield className="w-5 h-5 text-amber-400 group-hover:scale-105 transition-transform" />
              </div>
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-black tracking-wider text-lg text-white font-mono">SENTINEL<span className="text-amber-400">SIF</span></span>
                <span className="text-[10px] bg-industrial-800 border border-industrial-700 text-slate-300 px-1.5 py-0.2 rounded font-mono">v1.0</span>
              </div>
              <p className="text-[10px] text-slate-400 -mt-0.5">High-Assurance Safety Intelligence</p>
            </div>
          </button>

          {/* Nav items */}
          <nav className="hidden md:flex items-center gap-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = currentView === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => onNavigate(item.id)}
                  className={`flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-medium transition-colors ${
                    isActive
                      ? 'bg-industrial-800 text-amber-400 border border-amber-500/30'
                      : 'text-slate-300 hover:text-white hover:bg-industrial-850'
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? 'text-amber-400' : 'text-slate-400'}`} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        {/* Right: API Key, Demo Mode & User Profile */}
        <div className="flex items-center gap-3">
          {/* Custom Gemini API Key Button */}
          <button
            onClick={() => setShowKeyModal(true)}
            title="Configure Custom Gemini API Key (BYOK)"
            className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
              hasCustomKey
                ? 'bg-emerald-950/60 border-emerald-500/40 text-emerald-300 hover:bg-emerald-900/60'
                : 'bg-industrial-800 border-industrial-700 text-slate-400 hover:text-slate-200 hover:bg-industrial-750'
            }`}
          >
            <Key className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">{hasCustomKey ? 'API Key Active' : 'API Key'}</span>
            {hasCustomKey && <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />}
          </button>

          <button
            onClick={onOpenDemo}
            className="flex items-center gap-2 bg-gradient-to-r from-purple-950 to-indigo-950 hover:from-purple-900 hover:to-indigo-900 border border-purple-500/40 text-purple-200 px-3 py-1.5 rounded-lg text-xs font-medium transition-all shadow-sm"
          >
            <Sparkles className="w-3.5 h-3.5 text-purple-400 animate-spin" style={{ animationDuration: '8s' }} />
            <span>Demo Mode</span>
          </button>

          {user && (
            <div className="flex items-center gap-3 pl-3 border-l border-industrial-800">
              <div className="text-right hidden sm:block">
                <div className="text-xs font-medium text-slate-200">{user.full_name}</div>
                <div className="flex items-center justify-end gap-1 text-[10px] text-slate-400">
                  <UserCheck className="w-3 h-3 text-emerald-400" />
                  <span className="uppercase font-mono tracking-wider">{user.role}</span>
                </div>
              </div>

              <button
                onClick={logout}
                title="Logout session"
                className="p-2 rounded-lg text-slate-400 hover:text-red-400 hover:bg-industrial-800 transition-colors"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Gemini API Key Configuration Modal */}
      {showKeyModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4 animate-fade-in">
          <div className="bg-industrial-900 border border-industrial-700 rounded-2xl max-w-md w-full p-6 shadow-2xl relative">
            <button
              onClick={() => setShowKeyModal(false)}
              className="absolute top-4 right-4 text-slate-400 hover:text-slate-200"
            >
              <X className="w-5 h-5" />
            </button>

            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 rounded-xl bg-amber-500/10 border border-amber-500/30 flex items-center justify-center">
                <Key className="w-5 h-5 text-amber-400" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-white">Google Gemini API Key</h3>
                <p className="text-xs text-slate-400">Bring Your Own Key (BYOK) for LLM Extraction</p>
              </div>
            </div>

            <p className="text-xs text-slate-300 mb-4 leading-relaxed">
              You can optionally enter your personal <b>Google AI Studio API key</b>. When provided, your reports are analyzed using your own Gemini quota. If left empty, SentinelSIF uses the server default or deterministic fallback.
            </p>

            <div className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Gemini API Key
                </label>
                <input
                  type="password"
                  value={apiKeyInput}
                  onChange={(e) => setApiKeyInput(e.target.value)}
                  placeholder="AIzaSy..."
                  className="w-full px-3 py-2 bg-industrial-950 border border-industrial-700 rounded-lg text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 font-mono"
                />
              </div>

              {savedSuccess && (
                <div className="p-2 rounded-lg bg-emerald-950/60 border border-emerald-500/40 text-xs text-emerald-300 flex items-center gap-2">
                  <Check className="w-4 h-4 text-emerald-400" />
                  <span>API Key configuration saved successfully!</span>
                </div>
              )}

              <div className="flex items-center justify-end gap-2 pt-2 border-t border-industrial-800">
                {hasCustomKey && (
                  <button
                    type="button"
                    onClick={handleClearKey}
                    className="px-3 py-1.5 bg-industrial-800 hover:bg-industrial-750 text-slate-300 rounded-lg text-xs transition-colors"
                  >
                    Clear Key (Use Default)
                  </button>
                )}
                <button
                  type="button"
                  onClick={handleSaveKey}
                  className="px-4 py-1.5 bg-amber-400 hover:bg-amber-300 text-black font-semibold rounded-lg text-xs transition-colors flex items-center gap-1.5"
                >
                  <Check className="w-3.5 h-3.5" />
                  <span>Save Configuration</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </header>
  );
};
