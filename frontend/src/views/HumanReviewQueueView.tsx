import React, { useState, useEffect } from 'react';
import {
  ListFilter,
  AlertTriangle,
  ShieldAlert,
  ArrowRight,
  CheckCircle,
  RefreshCw,
  Search,
  SlidersHorizontal
} from 'lucide-react';
import { api } from '../api/client';
import type { ReportSummary } from '../types';
import { ClassificationBadge, SourceTypeBadge } from '../components/ClassificationBadge';

interface Props {
  onSelectReport: (id: string) => void;
}

export const HumanReviewQueueView: React.FC<Props> = ({ onSelectReport }) => {
  const [reports, setReports] = useState<ReportSummary[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [filterMode, setFilterMode] = useState<'pending' | 'sif' | 'all'>('pending');
  const [searchTerm, setSearchTerm] = useState<string>('');

  const loadReports = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listReports();
      setReports(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load review queue.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReports();
  }, []);

  const filtered = reports.filter((r) => {
    const matchesSearch = r.short_text.toLowerCase().includes(searchTerm.toLowerCase()) ||
                          r.company_context.toLowerCase().includes(searchTerm.toLowerCase());
    if (filterMode === 'pending') {
      return matchesSearch && (r.review_required || r.internal_classification === 'Review' || r.human_decision === 'Pending');
    }
    if (filterMode === 'sif') {
      return matchesSearch && r.binary_bucket === 'SIF-potential';
    }
    return matchesSearch;
  });

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <span>HSE Officer Human Review Queue</span>
            <span className="text-xs font-mono font-bold px-2 py-0.5 rounded bg-amber-950 border border-amber-500/40 text-amber-300">
              {filtered.length} Pending
            </span>
          </h1>
          <p className="text-xs text-slate-400">
            Cases flagged by conservative guardrails, ambiguous energy isolations, or conflicting precedent similarity.
          </p>
        </div>

        <button
          onClick={loadReports}
          disabled={loading}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-industrial-900 hover:bg-industrial-850 border border-industrial-800 text-slate-300 text-xs font-medium self-start sm:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh Queue</span>
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-950/60 border border-red-500/40 text-red-200 text-xs">
          {error}
        </div>
      )}

      {/* Filter Tabs & Search */}
      <div className="bg-industrial-900 border border-industrial-800 rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex rounded-lg bg-industrial-950 p-1 border border-industrial-800">
          <button
            type="button"
            onClick={() => setFilterMode('pending')}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
              filterMode === 'pending' ? 'bg-industrial-800 text-amber-400 font-semibold' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Review Required
          </button>
          <button
            type="button"
            onClick={() => setFilterMode('sif')}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
              filterMode === 'sif' ? 'bg-industrial-800 text-red-400 font-semibold' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            All SIF-potential
          </button>
          <button
            type="button"
            onClick={() => setFilterMode('all')}
            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
              filterMode === 'all' ? 'bg-industrial-800 text-slate-200 font-semibold' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            All Ingested Reports
          </button>
        </div>

        <div className="relative">
          <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Filter queue narrative..."
            className="pl-8 pr-3 py-1.5 bg-industrial-950 border border-industrial-700 rounded-lg text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 w-full sm:w-64"
          />
        </div>
      </div>

      {/* Review Cards */}
      <div className="space-y-3">
        {filtered.map((report) => (
          <div
            key={report.id}
            onClick={() => onSelectReport(report.id)}
            className="p-5 rounded-2xl bg-industrial-900 border border-industrial-800 hover:border-amber-500/50 hover:bg-industrial-850 cursor-pointer transition-all flex flex-col md:flex-row md:items-center justify-between gap-4 group"
          >
            <div className="space-y-2 max-w-3xl">
              <div className="flex flex-wrap items-center gap-2">
                <ClassificationBadge
                  classification={report.internal_classification}
                  binaryBucket={report.binary_bucket}
                  reviewRequired={report.review_required}
                  size="md"
                />
                <SourceTypeBadge sourceType={report.source_type} />
                {report.primary_iogp_rule && (
                  <span className="text-xs font-mono font-medium px-2.5 py-0.5 rounded bg-industrial-950 text-amber-300 border border-amber-500/30">
                    {report.primary_iogp_rule}
                  </span>
                )}
                <span className="text-xs text-slate-400 font-mono">
                  {report.company_context}
                </span>
              </div>

              <p className="text-xs text-slate-200 leading-relaxed line-clamp-2">
                {report.short_text}
              </p>
            </div>

            <div className="flex items-center justify-between md:justify-end gap-5 shrink-0 pt-3 md:pt-0 border-t md:border-t-0 border-industrial-800/80">
              <div className="text-right">
                <div className="text-[10px] text-slate-500 font-mono">Human Decision</div>
                <div className="text-xs font-semibold text-amber-400">{report.human_decision}</div>
              </div>

              <button className="flex items-center gap-1.5 px-3 py-1.5 bg-industrial-800 group-hover:bg-amber-400 group-hover:text-black border border-industrial-700 group-hover:border-amber-400 rounded-xl text-xs font-semibold text-slate-200 transition-colors">
                <span>Review Case</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        ))}

        {filtered.length === 0 && (
          <div className="text-center py-16 bg-industrial-900 border border-industrial-800 rounded-2xl">
            <CheckCircle className="w-10 h-10 text-emerald-400 mx-auto mb-2 opacity-80" />
            <div className="text-sm font-bold text-white">No Pending Cases in Queue</div>
            <p className="text-xs text-slate-400 mt-1">All reports triaged and approved by HSE officers.</p>
          </div>
        )}
      </div>
    </div>
  );
};
