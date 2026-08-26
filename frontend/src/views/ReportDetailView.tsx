import React, { useState, useEffect } from 'react';
import {
  ArrowLeft,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Edit3,
  UserCheck,
  Clock,
  Layers,
  Sparkles,
  RefreshCw,
  GitBranch,
  AlertCircle
} from 'lucide-react';
import { api } from '../api/client';
import type { ReportDetail, ExtractedResult, FeedbackEntry } from '../types';
import { ClassificationBadge, SourceTypeBadge } from '../components/ClassificationBadge';

interface Props {
  reportId: string;
  onBack: () => void;
}

export const ReportDetailView: React.FC<Props> = ({ reportId, onBack }) => {
  const [report, setReport] = useState<ReportDetail | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Review Form state
  const [action, setAction] = useState<'Confirm' | 'Override' | 'Edit'>('Confirm');
  const [correctedClassification, setCorrectedClassification] = useState<string>('SIF');
  const [correctedRule, setCorrectedRule] = useState<string>('Energy Isolation');
  const [reason, setReason] = useState<string>('');
  const [submittingReview, setSubmittingReview] = useState<boolean>(false);
  const [reviewSuccess, setReviewSuccess] = useState<string | null>(null);

  const fetchDetail = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getReport(reportId);
      setReport(data);
      if (data.extracted_result) {
        setCorrectedClassification(data.extracted_result.internal_classification);
        if (data.extracted_result.primary_iogp_rule) {
          setCorrectedRule(data.extracted_result.primary_iogp_rule);
        }
      }
    } catch (err: any) {
      setError(err.message || 'Failed to fetch report details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDetail();
  }, [reportId]);

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reason.trim() || reason.trim().length < 5) {
      alert('Please provide a valid technical reasoning of at least 5 characters.');
      return;
    }

    setSubmittingReview(true);
    setReviewSuccess(null);
    try {
      await api.submitFeedback(reportId, {
        action,
        corrected_classification: correctedClassification,
        corrected_rules: correctedRule !== 'None' ? [correctedRule] : [],
        reason: reason.trim()
      });
      setReviewSuccess('HSE officer decision recorded and precedent index updated.');
      setReason('');
      fetchDetail();
    } catch (err: any) {
      alert(`Feedback submission failed: ${err.message}`);
    } finally {
      setSubmittingReview(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-slate-400 gap-3 text-xs">
        <RefreshCw className="w-5 h-5 animate-spin text-amber-400" />
        <span>Loading 4-Section Auditable Report Inspector...</span>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="p-6 rounded-2xl bg-red-950/60 border border-red-500/40 text-red-200 text-xs space-y-3">
        <div className="font-bold text-sm">Error Loading Report</div>
        <p>{error || 'Report not found.'}</p>
        <button onClick={onBack} className="px-3 py-1.5 bg-industrial-800 rounded-lg text-white font-medium">
          ← Return to Dashboard
        </button>
      </div>
    );
  }

  const ext = report.extracted_result;

  // Highlight verbatim evidence quote in original text
  const renderHighlightedText = () => {
    if (!ext || !ext.evidence_quote || !report.raw_text.includes(ext.evidence_quote)) {
      return <span>{report.raw_text}</span>;
    }

    const parts = report.raw_text.split(ext.evidence_quote);
    return (
      <span>
        {parts[0]}
        <mark className="bg-amber-400/25 text-amber-200 px-1 py-0.5 rounded border border-amber-500/40 font-semibold">
          {ext.evidence_quote}
        </mark>
        {parts.slice(1).join(ext.evidence_quote)}
      </span>
    );
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Top Action Bar */}
      <div className="flex items-center justify-between">
        <button
          onClick={onBack}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-industrial-900 hover:bg-industrial-850 border border-industrial-800 text-slate-300 text-xs font-medium transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Feed</span>
        </button>

        <div className="flex items-center gap-2">
          <SourceTypeBadge sourceType={report.source_type} />
          <span className="text-xs text-slate-500 font-mono">ID: {report.id.slice(0, 8)}</span>
        </div>
      </div>

      {/* Main Grid: 4 Visually Distinct Auditable Sections */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Sections 1 & 2 */}
        <div className="lg:col-span-7 space-y-6">
          {/* SECTION 1: EVIDENCE */}
          <div className="bg-industrial-900 border border-industrial-800 rounded-2xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-industrial-800">
              <div className="flex items-center gap-2">
                <span className="w-6 h-6 rounded-full bg-industrial-800 text-amber-400 font-mono text-xs font-bold flex items-center justify-center">
                  1
                </span>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
                  Evidence & Narrative
                </h2>
              </div>
              <span className="text-[10px] text-slate-500 font-mono">Verbatim Substring Verified</span>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-[11px] font-semibold uppercase font-mono text-slate-400 mb-1.5">
                  Original Industrial Incident Narrative
                </label>
                <div className="p-4 rounded-xl bg-industrial-950 border border-industrial-800 text-xs text-slate-200 leading-relaxed font-sans select-text">
                  {renderHighlightedText()}
                </div>
              </div>

              {ext && ext.evidence_quote && (
                <div className="p-3.5 rounded-xl bg-amber-950/20 border border-amber-500/30 space-y-1">
                  <div className="text-[10px] uppercase font-mono font-bold text-amber-400 flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>Isolated Verbatim Evidence Span</span>
                  </div>
                  <p className="text-xs italic text-amber-200 font-serif leading-relaxed">
                    "{ext.evidence_quote}"
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* SECTION 2: STRUCTURED CAUSAL FIELDS */}
          <div className="bg-industrial-900 border border-industrial-800 rounded-2xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-industrial-800">
              <div className="flex items-center gap-2">
                <span className="w-6 h-6 rounded-full bg-industrial-800 text-amber-400 font-mono text-xs font-bold flex items-center justify-center">
                  2
                </span>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
                  Structured Causal Chain
                </h2>
              </div>
              <span className="text-[10px] text-slate-500 font-mono">Sequential Root Hazard Analysis</span>
            </div>

            {ext ? (
              <div className="space-y-3">
                {/* Step 1: Hazard & Energy */}
                <div className="p-3.5 rounded-xl bg-industrial-950/80 border border-industrial-800 animate-causal-step-1">
                  <div className="flex items-center justify-between text-[10px] font-mono text-slate-500 mb-1">
                    <span>STEP 1: HAZARD & ENERGY SOURCE</span>
                    <span className="uppercase text-amber-400 font-semibold">{ext.energy_source} Energy</span>
                  </div>
                  <div className="text-xs font-bold text-white">{ext.hazard_source}</div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    Worker Exposure: <span className="text-slate-200">{ext.worker_exposure}</span>
                  </div>
                </div>

                {/* Step 2: Failed Barrier */}
                <div className="p-3.5 rounded-xl bg-industrial-950/80 border border-industrial-800 animate-causal-step-2">
                  <div className="flex items-center justify-between text-[10px] font-mono text-slate-500 mb-1">
                    <span>STEP 2: FAILED SAFEGUARD BARRIER</span>
                    <span className="uppercase text-red-400 font-semibold">{ext.control_failure}</span>
                  </div>
                  <div className="text-xs font-bold text-white">{ext.failed_barrier}</div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    Operation / Location: <span className="text-slate-200">{ext.activity} • {ext.location}</span>
                  </div>
                </div>

                {/* Step 3: Potential Consequence & IOGP Rule */}
                <div className="p-3.5 rounded-xl bg-industrial-950/80 border border-industrial-800 animate-causal-step-3">
                  <div className="flex items-center justify-between text-[10px] font-mono text-slate-500 mb-1">
                    <span>STEP 3: CREDIBLE SEVERITY & IOGP RULE</span>
                    <span className="text-amber-300 font-mono font-bold">{ext.primary_iogp_rule || 'None'}</span>
                  </div>
                  <div className="text-xs font-bold text-red-300">{ext.potential_consequence}</div>
                  {ext.secondary_iogp_rules && ext.secondary_iogp_rules.length > 0 && (
                    <div className="flex items-center gap-1.5 mt-2">
                      <span className="text-[10px] text-slate-500">Secondary Rules:</span>
                      {ext.secondary_iogp_rules.map((r, i) => (
                        <span key={i} className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-industrial-800 text-slate-300">
                          {r}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="text-xs text-slate-500 text-center py-6">No causal extraction available.</div>
            )}
          </div>
        </div>

        {/* Right Column: Sections 3 & 4 */}
        <div className="lg:col-span-5 space-y-6">
          {/* SECTION 3: DECISION & PRECEDENT */}
          <div className="bg-industrial-900 border border-industrial-800 rounded-2xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-industrial-800">
              <div className="flex items-center gap-2">
                <span className="w-6 h-6 rounded-full bg-industrial-800 text-amber-400 font-mono text-xs font-bold flex items-center justify-center">
                  3
                </span>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
                  Decision & Provenance
                </h2>
              </div>
              <span className="text-[10px] text-slate-500 font-mono">{ext?.model_version}</span>
            </div>

            {ext && (
              <div className="space-y-3">
                <div className="p-3.5 rounded-xl bg-industrial-950 border border-industrial-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] text-slate-400">Official Binary Triage</span>
                    <ClassificationBadge
                      classification={ext.internal_classification}
                      binaryBucket={ext.binary_bucket}
                      reviewRequired={ext.review_required}
                      size="sm"
                    />
                  </div>

                  <div className="flex items-center justify-between text-xs">
                    <span className="text-slate-400">Internal State</span>
                    <span className="font-mono font-bold text-white">{ext.internal_classification}</span>
                  </div>

                  <div className="flex items-center justify-between text-xs">
                    <span className="text-slate-400">Model Confidence</span>
                    <span className="font-mono font-bold text-white">{(ext.confidence * 100).toFixed(1)}%</span>
                  </div>

                  <div className="flex items-center justify-between text-xs">
                    <span className="text-slate-400">Decision Source</span>
                    <span className="font-mono text-amber-400 capitalize">{ext.final_decision_source}</span>
                  </div>
                </div>

                {/* Technical Reasoning */}
                <div className="p-3 rounded-xl bg-industrial-950/80 border border-industrial-800 text-xs text-slate-300 leading-relaxed">
                  <div className="text-[10px] font-mono text-slate-500 uppercase mb-1">Reasoning Summary</div>
                  {ext.reasoning_summary}
                </div>

                {/* Guardrail Notes */}
                {ext.guardrail_notes && ext.guardrail_notes.length > 0 && (
                  <div className="p-3 rounded-xl bg-industrial-950 border border-industrial-800 text-[11px] text-slate-400 space-y-1">
                    <div className="font-bold text-amber-400 font-mono flex items-center gap-1.5">
                      <AlertTriangle className="w-3.5 h-3.5" />
                      <span>Deterministic Guardrail Actions</span>
                    </div>
                    <ul className="list-disc list-inside space-y-0.5 text-slate-400">
                      {ext.guardrail_notes.map((n, idx) => (
                        <li key={idx}>{n}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* SECTION 4: HUMAN REVIEW & AUDIT */}
          <div className="bg-industrial-900 border border-industrial-800 rounded-2xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-industrial-800">
              <div className="flex items-center gap-2">
                <span className="w-6 h-6 rounded-full bg-industrial-800 text-amber-400 font-mono text-xs font-bold flex items-center justify-center">
                  4
                </span>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
                  Human Review & Audit
                </h2>
              </div>
              <span className="text-[10px] text-slate-500 font-mono">HSE Officer Authority</span>
            </div>

            {reviewSuccess && (
              <div className="p-3 rounded-xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-200 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>{reviewSuccess}</span>
              </div>
            )}

            <form onSubmit={handleFeedbackSubmit} className="space-y-3">
              {/* Action Radios */}
              <div>
                <label className="block text-[11px] font-mono text-slate-400 mb-1.5 uppercase">
                  HSE Officer Action
                </label>
                <div className="grid grid-cols-3 gap-2">
                  {(['Confirm', 'Override', 'Edit'] as const).map((act) => (
                    <button
                      key={act}
                      type="button"
                      onClick={() => setAction(act)}
                      className={`py-1.5 text-xs font-medium rounded-lg border transition-colors ${
                        action === act
                          ? 'bg-amber-400 text-black border-amber-400 font-semibold'
                          : 'bg-industrial-950 text-slate-300 border-industrial-700 hover:bg-industrial-850'
                      }`}
                    >
                      {act}
                    </button>
                  ))}
                </div>
              </div>

              {/* Classification Override Selection */}
              {action !== 'Confirm' && (
                <div className="grid grid-cols-2 gap-2 p-2.5 rounded-xl bg-industrial-950 border border-industrial-800">
                  <div>
                    <label className="block text-[10px] font-mono text-slate-400 mb-1 uppercase">
                      New Classification
                    </label>
                    <select
                      value={correctedClassification}
                      onChange={(e) => setCorrectedClassification(e.target.value)}
                      className="w-full px-2 py-1 bg-industrial-900 border border-industrial-700 rounded-lg text-xs text-white focus:outline-none focus:border-amber-500"
                    >
                      <option value="SIF">SIF (SIF-potential)</option>
                      <option value="Non-SIF">Non-SIF (Low Risk)</option>
                      <option value="Review">Review (Uncertain)</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-[10px] font-mono text-slate-400 mb-1 uppercase">
                      Assigned IOGP Rule
                    </label>
                    <select
                      value={correctedRule}
                      onChange={(e) => setCorrectedRule(e.target.value)}
                      className="w-full px-2 py-1 bg-industrial-900 border border-industrial-700 rounded-lg text-xs text-white focus:outline-none focus:border-amber-500"
                    >
                      <option value="Energy Isolation">Energy Isolation</option>
                      <option value="Line of Fire">Line of Fire</option>
                      <option value="Confined Space">Confined Space</option>
                      <option value="Work at Height">Work at Height</option>
                      <option value="Hot Work">Hot Work</option>
                      <option value="Safe Mechanical Lifting">Safe Mechanical Lifting</option>
                      <option value="None">None</option>
                    </select>
                  </div>
                </div>
              )}

              <div>
                <label className="block text-[11px] font-mono text-slate-400 mb-1 uppercase">
                  Technical Justification / HSE Reason
                </label>
                <textarea
                  rows={3}
                  required
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="State the engineering/barrier rationale for this confirmation or override..."
                  className="w-full p-2.5 bg-industrial-950 border border-industrial-700 rounded-lg text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 font-sans"
                />
              </div>

              <button
                type="submit"
                disabled={submittingReview}
                className="w-full py-2 bg-amber-400 hover:bg-amber-300 disabled:opacity-50 text-black text-xs font-semibold rounded-lg shadow transition-colors flex items-center justify-center gap-2"
              >
                {submittingReview ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <UserCheck className="w-3.5 h-3.5" />}
                <span>Log Officer Determination</span>
              </button>
            </form>

            {/* Audit History */}
            {report.feedback_entries && report.feedback_entries.length > 0 && (
              <div className="pt-3 border-t border-industrial-800 space-y-2">
                <div className="text-[10px] font-mono uppercase text-slate-400 font-bold">
                  Review & Override Audit Trail
                </div>
                <div className="space-y-2 max-h-40 overflow-y-auto pr-1">
                  {report.feedback_entries.map((fb) => (
                    <div key={fb.id} className="p-2.5 rounded-lg bg-industrial-950/80 border border-industrial-800 text-[11px] space-y-1">
                      <div className="flex items-center justify-between text-slate-300">
                        <span className="font-semibold text-amber-400">{fb.action} by {fb.reviewer_name}</span>
                        <span className="font-mono text-[10px] text-slate-500">{new Date(fb.created_at).toLocaleTimeString()}</span>
                      </div>
                      <div className="text-slate-400 text-[10px]">
                        {fb.original_classification} → <span className="text-white font-semibold">{fb.corrected_classification}</span>
                      </div>
                      <p className="text-slate-300 italic text-[10px]">"{fb.reason}"</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
