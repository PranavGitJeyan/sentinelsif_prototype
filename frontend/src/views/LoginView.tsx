import React, { useState } from 'react';
import { Shield, Lock, Mail, User, ArrowRight, AlertCircle, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const LoginView: React.FC = () => {
  const { login, signup } = useAuth();
  const [isSignup, setIsSignup] = useState<boolean>(false);
  const [email, setEmail] = useState<string>('');
  const [password, setPassword] = useState<string>('');
  const [fullName, setFullName] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (isSignup) {
      if (fullName.trim().length < 2) {
        setError('Please enter your full name (minimum 2 characters).');
        return;
      }
      if (password.length < 8) {
        setError('Password must be at least 8 characters long.');
        return;
      }
    }

    setLoading(true);

    try {
      if (isSignup) {
        await signup(email.trim(), password, fullName.trim());
      } else {
        await login(email.trim(), password);
      }
    } catch (err: any) {
      const msg = typeof err === 'string' ? err : err.message || 'Authentication failed';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleQuickLogin = async (demoEmail: string, demoPass: string) => {
    setError(null);
    setLoading(true);
    try {
      await login(demoEmail, demoPass);
    } catch (err: any) {
      setError(err.message || 'Quick login failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-industrial-950 flex flex-col justify-center py-12 sm:px-6 lg:px-8 relative overflow-hidden">
      {/* Background ambient accents */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-amber-500/5 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute bottom-10 right-10 w-72 h-72 bg-red-600/5 rounded-full blur-3xl pointer-events-none" />

      <div className="sm:mx-auto sm:w-full sm:max-w-md relative z-10">
        {/* Brand Header */}
        <div className="flex justify-center">
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-amber-500 to-red-600 p-0.5 shadow-xl shadow-amber-500/10 flex items-center justify-center">
            <div className="w-full h-full bg-industrial-900 rounded-[14px] flex items-center justify-center">
              <Shield className="w-8 h-8 text-amber-400" />
            </div>
          </div>
        </div>

        <h2 className="mt-4 text-center text-2xl font-extrabold text-white font-mono tracking-tight">
          SENTINEL<span className="text-amber-400">SIF</span>
        </h2>
        <p className="mt-1 text-center text-xs text-slate-400">
          Oil India Limited • SIH Problem Statement 165
        </p>
        <p className="text-center text-[11px] text-slate-500">
          SIF Precursor Detection & Life-Saving Rules Engine
        </p>
      </div>

      <div className="mt-6 sm:mx-auto sm:w-full sm:max-w-md relative z-10 px-4">
        <div className="bg-industrial-900 py-8 px-6 shadow-2xl rounded-2xl border border-industrial-800 sm:px-10">
          {/* Tab Selector */}
          <div className="flex rounded-lg bg-industrial-950 p-1 mb-6 border border-industrial-800">
            <button
              type="button"
              onClick={() => { setIsSignup(false); setError(null); }}
              className={`flex-1 py-1.5 text-xs font-medium rounded-md transition-colors ${
                !isSignup ? 'bg-industrial-800 text-amber-400 shadow-sm' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => { setIsSignup(true); setError(null); }}
              className={`flex-1 py-1.5 text-xs font-medium rounded-md transition-colors ${
                isSignup ? 'bg-industrial-800 text-amber-400 shadow-sm' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Register HSE Officer
            </button>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-lg bg-red-950/60 border border-red-500/40 flex items-start gap-2 text-xs text-red-200">
              <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <form className="space-y-4" onSubmit={handleSubmit}>
            {isSignup && (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Full Name
                </label>
                <div className="relative rounded-lg shadow-sm">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <User className="h-4 w-4 text-slate-500" />
                  </div>
                  <input
                    type="text"
                    required
                    minLength={2}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Er. Pranav Jeyan"
                    className="block w-full pl-9 pr-3 py-2 bg-industrial-950 border border-industrial-700 rounded-lg text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 focus:ring-1 focus:ring-amber-500"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Enterprise Email Address
              </label>
              <div className="relative rounded-lg shadow-sm">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <Mail className="h-4 w-4 text-slate-500" />
                </div>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="officer@oilindia.in"
                  className="block w-full pl-9 pr-3 py-2 bg-industrial-950 border border-industrial-700 rounded-lg text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 focus:ring-1 focus:ring-amber-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Password {isSignup && <span className="text-slate-500 font-normal">(min. 8 characters)</span>}
              </label>
              <div className="relative rounded-lg shadow-sm">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <Lock className="h-4 w-4 text-slate-500" />
                </div>
                <input
                  type="password"
                  required
                  minLength={isSignup ? 8 : 1}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={isSignup ? "Minimum 8 characters" : "••••••••••••"}
                  className="block w-full pl-9 pr-3 py-2 bg-industrial-950 border border-industrial-700 rounded-lg text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 focus:ring-1 focus:ring-amber-500"
                />
              </div>
              {isSignup && (
                <p className="mt-1 text-[10px] text-slate-500">
                  Public registrations are assigned the <b>hse_officer</b> role. Admin accounts require secure provisioning.
                </p>
              )}
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex justify-center items-center gap-2 py-2.5 px-4 border border-transparent rounded-lg shadow-sm text-xs font-semibold text-black bg-amber-400 hover:bg-amber-300 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-amber-500 disabled:opacity-50 transition-colors"
            >
              {loading ? (
                <span>Authenticating...</span>
              ) : (
                <>
                  <span>{isSignup ? 'Complete Registration' : 'Authenticate Session'}</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>

          {/* Quick Demo Logins for Judges */}
          <div className="mt-6 pt-6 border-t border-industrial-800">
            <div className="flex items-center gap-1.5 mb-3 text-[11px] font-semibold text-purple-400">
              <Sparkles className="w-3.5 h-3.5" />
              <span>Judge & Evaluator 1-Click Access</span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => handleQuickLogin('officer@oilindia.in', 'Officer@Sentinel2026!')}
                className="py-2 px-2.5 rounded-lg bg-industrial-950 hover:bg-industrial-850 border border-industrial-700 text-left transition-colors text-[11px] text-slate-300"
              >
                <div className="font-semibold text-amber-400">HSE Officer</div>
                <div className="text-[10px] text-slate-500 truncate">officer@oilindia.in</div>
              </button>

              <button
                type="button"
                onClick={() => handleQuickLogin('admin@oilindia.in', 'Admin@Sentinel2026!')}
                className="py-2 px-2.5 rounded-lg bg-industrial-950 hover:bg-industrial-850 border border-industrial-700 text-left transition-colors text-[11px] text-slate-300"
              >
                <div className="font-semibold text-red-400">Safety Admin</div>
                <div className="text-[10px] text-slate-500 truncate">admin@oilindia.in</div>
              </button>
            </div>
          </div>
        </div>

        {/* Data Honesty Disclaimer Footer */}
        <p className="mt-4 text-center text-[10px] text-slate-500 max-w-sm mx-auto leading-relaxed">
          SentinelSIF operates under a conservative safety protocol where uncertain reports are escalated to SIF-potential human review.
        </p>
      </div>
    </div>
  );
};
