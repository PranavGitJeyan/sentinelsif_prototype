import React, { useState, useEffect } from 'react';
import { History, Shield, RefreshCw, AlertCircle, Clock, User } from 'lucide-react';
import { api } from '../api/client';

export const AuditLogView: React.FC = () => {
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadAudit = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listAudit();
      setEvents(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load audit logs.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAudit();
  }, []);

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <History className="w-5 h-5 text-amber-400" />
            <span>HSE Governance & System Audit Log</span>
          </h1>
          <p className="text-xs text-slate-400">
            Immutable log of all user registrations, logins, report submissions, human overrides, and model training events.
          </p>
        </div>

        <button
          onClick={loadAudit}
          disabled={loading}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-industrial-900 hover:bg-industrial-850 border border-industrial-800 text-slate-300 text-xs font-medium"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-950/60 border border-red-500/40 text-red-200 text-xs">
          {error}
        </div>
      )}

      <div className="bg-industrial-900 border border-industrial-800 rounded-2xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-industrial-950 text-slate-400 text-[11px] uppercase font-mono border-b border-industrial-800">
              <tr>
                <th className="py-3 px-4">Timestamp</th>
                <th className="py-3 px-4">Action</th>
                <th className="py-3 px-4">Resource</th>
                <th className="py-3 px-4">User Subject</th>
                <th className="py-3 px-4">Details / Parameters</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-industrial-800/60 text-slate-300">
              {events.map((evt) => (
                <tr key={evt.id} className="hover:bg-industrial-850/60 transition-colors">
                  <td className="py-3 px-4 font-mono text-[11px] text-slate-400">
                    {new Date(evt.created_at).toLocaleString()}
                  </td>
                  <td className="py-3 px-4">
                    <span className="font-semibold text-amber-300 font-mono text-xs">
                      {evt.action}
                    </span>
                  </td>
                  <td className="py-3 px-4 font-mono text-slate-300">
                    {evt.resource_type} <span className="text-slate-500 text-[10px]">({evt.resource_id ? evt.resource_id.slice(0, 8) : '--'})</span>
                  </td>
                  <td className="py-3 px-4 font-mono text-[11px] text-slate-400">
                    {evt.user_id ? evt.user_id.slice(0, 8) : 'system'}
                  </td>
                  <td className="py-3 px-4 font-mono text-[10px] text-slate-400 max-w-xs truncate">
                    {JSON.stringify(evt.details)}
                  </td>
                </tr>
              ))}

              {events.length === 0 && (
                <tr>
                  <td colSpan={5} className="text-center py-12 text-slate-500">
                    No audit records logged yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
