import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  Flame,
  Activity,
  Layers,
  TrendingUp,
  RefreshCw,
  Search,
  Filter,
  ArrowUpRight,
  Info
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
  LineChart,
  Line
} from 'recharts';
import { api } from '../api/client';
import type {
  DashboardKPIs,
  RuleDistribution,
  PrecursorDensity,
  BarrierRanking,
  ReportSummary
} from '../types';
import { ClassificationBadge, SourceTypeBadge } from '../components/ClassificationBadge';

interface Props {
  onSelectReport: (id: string) => void;
  onNavigateSubmit: () => void;
}

export const DashboardView: React.FC<Props> = ({ onSelectReport, onNavigateSubmit }) => {
  const [kpis, setKpis] = useState<DashboardKPIs | null>(null);
  const [rules, setRules] = useState<RuleDistribution[]>([]);
  const [precursors, setPrecursors] = useState<{
    activity_density: PrecursorDensity[];
    location_density: PrecursorDensity[];
    barrier_rankings: BarrierRanking[];
    trend_over_time: Array<{ date: string; count: number }>;
  } | null>(null);
  const [reports, setReports] = useState<ReportSummary[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedBucket, setSelectedBucket] = useState<string>('all');
  const [selectedSource, setSelectedSource] = useState<string>('all');

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [kpiRes, ruleRes, precRes, repRes] = await Promise.all([
        api.getKPIs(),
        api.getRuleDistribution(),
        api.getPrecursors(),
        api.listReports()
      ]);
      setKpis(kpiRes);
      setRules(ruleRes);
      setPrecursors(precRes);
      setReports(repRes);
    } catch (err: any) {
      setError(err.message || 'Failed to load dashboard metrics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const RULE_COLORS: Record<string, string> = {
    'Energy Isolation': '#f59e0b',
    'Line of Fire': '#ef4444',
    'Confined Space': '#8b5cf6',
    'Work at Height': '#3b82f6',
    'Hot Work': '#f97316',
    'Safe Mechanical Lifting': '#10b981'
  };

  const filteredReports = reports.filter((r) => {
    const matchesSearch = r.short_text.toLowerCase().includes(searchQuery.toLowerCase()) ||
                          r.company_context.toLowerCase().includes(searchQuery.toLowerCase()) ||
                          (r.primary_iogp_rule && r.primary_iogp_rule.toLowerCase().includes(searchQuery.toLowerCase()));
    const matchesBucket = selectedBucket === 'all' || r.binary_bucket === selectedBucket;
    const matchesSource = selectedSource === 'all' || r.source_type === selectedSource;
    return matchesSearch && matchesBucket && matchesSource;
  });

  return (
    <div className="space-y-6">
      {/* Top Banner & Refresh */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">HSE SIF Precursor Intelligence Dashboard</h1>
          <p className="text-xs text-slate-400">
            Real-time precursor surveillance across Unsafe Acts, Unsafe Conditions, and Near-Miss reports.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={loadData}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-industrial-900 hover:bg-industrial-850 border border-industrial-800 text-slate-300 text-xs font-medium transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>

          <button
            onClick={onNavigateSubmit}
            className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-amber-400 hover:bg-amber-300 text-black text-xs font-semibold shadow-sm transition-colors"
          >
            <span>+ Ingest Safety Report</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-950/60 border border-red-500/40 text-red-200 text-xs flex items-center justify-between">
          <span>{error}</span>
          <button onClick={loadData} className="underline font-semibold">Retry</button>
        </div>
      )}

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {/* Total Reports */}
        <div className="bg-industrial-900 border border-industrial-800 p-4 rounded-xl shadow-sm">
          <div className="flex items-center justify-between text-slate-400 mb-1">
            <span className="text-[11px] font-medium uppercase tracking-wider">Total Reports</span>
            <Activity className="w-4 h-4 text-blue-400" />
          </div>
          <div className="text-2xl font-bold text-white font-mono">{kpis?.total_reports ?? '--'}</div>
          <div className="text-[10px] text-slate-500 mt-1 flex items-center gap-1">
            <span>{kpis?.synthetic_count ?? 0} syn</span>
            <span>•</span>
            <span>{kpis?.real_proxy_count ?? 0} proxy</span>
          </div>
        </div>

        {/* SIF-Potential Total (Rollup) */}
        <div className="bg-industrial-900 border border-red-500/30 p-4 rounded-xl shadow-sm relative overflow-hidden">
          <div className="absolute top-0 right-0 w-16 h-16 bg-red-500/5 rounded-full blur-xl pointer-events-none" />
          <div className="flex items-center justify-between text-red-300 mb-1">
            <span className="text-[11px] font-medium uppercase tracking-wider">SIF-Potential</span>
            <ShieldAlert className="w-4 h-4 text-red-400" />
          </div>
          <div className="text-2xl font-bold text-red-400 font-mono">{kpis?.sif_potential_count ?? '--'}</div>
          <div className="text-[10px] text-red-400/80 mt-1 flex items-center gap-1">
            <span>Mandatory conservative rollup</span>
          </div>
        </div>

        {/* Review Pending (Subset of SIF-Potential) */}
        <div className="bg-industrial-900 border border-amber-500/30 p-4 rounded-xl shadow-sm">
          <div className="flex items-center justify-between text-amber-300 mb-1">
            <span className="text-[11px] font-medium uppercase tracking-wider">Review Pending</span>
            <AlertTriangle className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-2xl font-bold text-amber-400 font-mono">{kpis?.review_pending_count ?? '--'}</div>
          <div className="text-[10px] text-amber-400/80 mt-1">
            <span>Included in SIF count</span>
          </div>
        </div>

        {/* Non-SIF Potential */}
        <div className="bg-industrial-900 border border-emerald-500/30 p-4 rounded-xl shadow-sm">
          <div className="flex items-center justify-between text-emerald-300 mb-1">
            <span className="text-[11px] font-medium uppercase tracking-wider">Non-SIF</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-emerald-400 font-mono">{kpis?.non_sif_potential_count ?? '--'}</div>
          <div className="text-[10px] text-emerald-400/80 mt-1">
            <span>Low-energy events</span>
          </div>
        </div>

        {/* Top Life-Saving Rule */}
        <div className="bg-industrial-900 border border-industrial-800 p-4 rounded-xl shadow-sm">
          <div className="flex items-center justify-between text-slate-400 mb-1">
            <span className="text-[11px] font-medium uppercase tracking-wider">Top IOGP Rule</span>
            <Flame className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-sm font-bold text-white truncate font-mono mt-1">
            {kpis?.top_life_saving_rule || 'Energy Isolation'}
          </div>
          <div className="text-[10px] text-slate-500 mt-2">
            <span>Highest frequency precursor</span>
          </div>
        </div>

        {/* Extraction Fallbacks */}
        <div className="bg-industrial-900 border border-industrial-800 p-4 rounded-xl shadow-sm">
          <div className="flex items-center justify-between text-slate-400 mb-1">
            <span className="text-[11px] font-medium uppercase tracking-wider">AI Fallbacks</span>
            <Layers className="w-4 h-4 text-purple-400" />
          </div>
          <div className="text-2xl font-bold text-slate-300 font-mono">{kpis?.fallback_count ?? 0}</div>
          <div className="text-[10px] text-slate-500 mt-1">
            <span>Deterministic failover</span>
          </div>
        </div>
      </div>

      {/* Visualizations Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Recharts Bar Chart - 6 IOGP Life-Saving Rules */}
        <div className="lg:col-span-7 bg-industrial-900 border border-industrial-800 p-5 rounded-2xl shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-white flex items-center gap-2">
                <span>Distribution by 6 IOGP Life-Saving Rules</span>
                <span className="text-[10px] font-mono bg-industrial-800 text-slate-400 px-2 py-0.5 rounded">SIH PS 165</span>
              </h2>
              <p className="text-[11px] text-slate-400">Classified using verbatim causal evidence</p>
            </div>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={rules} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                <XAxis
                  dataKey="rule_name"
                  stroke="#64748b"
                  fontSize={10}
                  tickLine={false}
                  interval={0}
                  angle={-20}
                  textAnchor="end"
                />
                <YAxis stroke="#64748b" fontSize={10} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0b111e',
                    borderColor: '#334155',
                    borderRadius: '8px',
                    fontSize: '12px',
                    color: '#f8fafc'
                  }}
                  formatter={(val: any, name: any, item: any) => [`${val} reports (${item.payload.percentage}%)`, 'Precursor Count']}
                />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {rules.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={RULE_COLORS[entry.rule_name] || '#f59e0b'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Right: Barrier Failure Ranking */}
        <div className="lg:col-span-5 bg-industrial-900 border border-industrial-800 p-5 rounded-2xl shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-white">Failed Barrier Rankings</h2>
              <p className="text-[11px] text-slate-400">Root control breakdowns identified by AI</p>
            </div>
          </div>

          <div className="space-y-2.5 max-h-64 overflow-y-auto pr-1">
            {precursors?.barrier_rankings.map((b, idx) => (
              <div key={idx} className="p-2.5 rounded-lg bg-industrial-950/70 border border-industrial-800/80 flex items-center justify-between text-xs">
                <div className="flex items-center gap-2.5 truncate">
                  <span className="w-5 h-5 rounded-full bg-industrial-800 text-slate-300 font-mono text-[10px] flex items-center justify-center shrink-0">
                    {idx + 1}
                  </span>
                  <span className="text-slate-200 truncate font-medium">{b.barrier_name}</span>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-industrial-800 text-slate-400 uppercase font-mono">{b.primary_energy}</span>
                  <span className="font-bold text-amber-400 font-mono">{b.failure_count}</span>
                </div>
              </div>
            ))}
            {(!precursors || precursors.barrier_rankings.length === 0) && (
              <div className="text-xs text-slate-500 text-center py-8">No barrier data recorded yet.</div>
            )}
          </div>
        </div>
      </div>

      {/* Precursor Density Analysis */}
      <div className="bg-industrial-900 border border-industrial-800 p-5 rounded-2xl shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-sm font-bold text-white flex items-center gap-2">
              <span>Precursor Density by Operational Activity</span>
              <span className="text-[10px] text-amber-400 font-mono bg-amber-950/60 border border-amber-500/30 px-2 py-0.5 rounded">
                Precursor Density = SIF Precursors / Total Reports
              </span>
            </h2>
            <p className="text-[11px] text-slate-400">
              Surfaces high-risk operational activities normalized by activity volume.
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-industrial-950 text-slate-400 text-[11px] uppercase font-mono border-b border-industrial-800">
              <tr>
                <th className="py-2.5 px-3">Activity / Operation</th>
                <th className="py-2.5 px-3">SIF Precursor Count</th>
                <th className="py-2.5 px-3">Total Activity Volume</th>
                <th className="py-2.5 px-3">Precursor Density</th>
                <th className="py-2.5 px-3 text-right">Statistical Reliability</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-industrial-800/60 text-slate-300">
              {precursors?.activity_density.map((act, idx) => (
                <tr key={idx} className="hover:bg-industrial-850/60 transition-colors">
                  <td className="py-3 px-3 font-medium text-white">{act.category_name}</td>
                  <td className="py-3 px-3 font-mono font-bold text-red-400">{act.precursor_count}</td>
                  <td className="py-3 px-3 font-mono text-slate-400">{act.total_reports}</td>
                  <td className="py-3 px-3 font-mono font-bold text-amber-400">
                    {(act.precursor_density * 100).toFixed(1)}%
                    <div className="w-24 bg-industrial-800 h-1.5 rounded-full mt-1 overflow-hidden">
                      <div
                        className="bg-gradient-to-r from-amber-500 to-red-500 h-full rounded-full"
                        style={{ width: `${Math.min(100, act.precursor_density * 100)}%` }}
                      />
                    </div>
                  </td>
                  <td className="py-3 px-3 text-right">
                    {act.sample_size_warning ? (
                      <span className="inline-flex items-center gap-1 text-[10px] text-amber-300 bg-amber-950/50 border border-amber-500/30 px-2 py-0.5 rounded">
                        <Info className="w-3 h-3" />
                        <span>Low Sample (&lt;3)</span>
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-[10px] text-emerald-300 bg-emerald-950/50 border border-emerald-500/30 px-2 py-0.5 rounded">
                        <span>Reliable Sample</span>
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Incident Stream & Report Feed */}
      <div className="bg-industrial-900 border border-industrial-800 p-5 rounded-2xl shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4">
          <div>
            <h2 className="text-sm font-bold text-white">Incident Stream & Conservative Triage Feed</h2>
            <p className="text-[11px] text-slate-400">Prioritised order: SIF-potential first, then Review pending, then confidence</p>
          </div>

          {/* Search and Filters */}
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search incident text..."
                className="pl-8 pr-3 py-1.5 bg-industrial-950 border border-industrial-700 rounded-lg text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 w-48 sm:w-60"
              />
            </div>

            <select
              value={selectedBucket}
              onChange={(e) => setSelectedBucket(e.target.value)}
              className="bg-industrial-950 border border-industrial-700 text-slate-300 text-xs rounded-lg px-2.5 py-1.5 focus:outline-none focus:border-amber-500"
            >
              <option value="all">All Buckets</option>
              <option value="SIF-potential">SIF-potential</option>
              <option value="Non-SIF-potential">Non-SIF-potential</option>
            </select>

            <select
              value={selectedSource}
              onChange={(e) => setSelectedSource(e.target.value)}
              className="bg-industrial-950 border border-industrial-700 text-slate-300 text-xs rounded-lg px-2.5 py-1.5 focus:outline-none focus:border-amber-500"
            >
              <option value="all">All Sources</option>
              <option value="synthetic">Synthetic Demo</option>
              <option value="manual_paste">Manual Paste</option>
              <option value="pdf_upload">PDF Upload</option>
              <option value="real_public_proxy">Brazil Proxy</option>
            </select>
          </div>
        </div>

        {/* Report Cards Feed */}
        <div className="space-y-2.5">
          {filteredReports.map((report) => (
            <div
              key={report.id}
              onClick={() => onSelectReport(report.id)}
              className="p-4 rounded-xl bg-industrial-950/70 border border-industrial-800 hover:border-amber-500/40 hover:bg-industrial-850 cursor-pointer transition-all flex flex-col md:flex-row md:items-center justify-between gap-3 group"
            >
              <div className="space-y-1.5 max-w-3xl">
                <div className="flex flex-wrap items-center gap-2">
                  <ClassificationBadge
                    classification={report.internal_classification}
                    binaryBucket={report.binary_bucket}
                    reviewRequired={report.review_required}
                    size="sm"
                  />
                  <SourceTypeBadge sourceType={report.source_type} />
                  {report.primary_iogp_rule && (
                    <span className="text-[11px] font-mono font-medium px-2 py-0.5 rounded bg-industrial-800 text-amber-300 border border-amber-500/20">
                      {report.primary_iogp_rule}
                    </span>
                  )}
                  <span className="text-[10px] text-slate-500">{report.country} • {report.company_context}</span>
                </div>

                <p className="text-xs text-slate-200 line-clamp-2 leading-relaxed">
                  {report.short_text}
                </p>
              </div>

              <div className="flex items-center justify-between md:justify-end gap-4 shrink-0 pt-2 md:pt-0 border-t md:border-t-0 border-industrial-800/60">
                <div className="text-right">
                  <div className="text-[10px] text-slate-500">Confidence</div>
                  <div className="text-xs font-mono font-semibold text-slate-300">{(report.confidence * 100).toFixed(0)}%</div>
                </div>

                <div className="text-right">
                  <div className="text-[10px] text-slate-500">Decision</div>
                  <div className="text-xs font-medium text-slate-300">{report.human_decision}</div>
                </div>

                <ArrowUpRight className="w-4 h-4 text-slate-500 group-hover:text-amber-400 transition-colors" />
              </div>
            </div>
          ))}

          {filteredReports.length === 0 && (
            <div className="text-center py-12 text-slate-500 text-xs">
              No reports matching your criteria found.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
