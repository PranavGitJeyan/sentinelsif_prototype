import React, { useState } from 'react';
import {
  FileText,
  UploadCloud,
  Send,
  AlertCircle,
  CheckCircle2,
  Sparkles,
  ShieldAlert,
  HelpCircle,
  FileCheck,
  Flame,
  ArrowRight,
  Key
} from 'lucide-react';
import { api } from '../api/client';
import type { ReportDetail } from '../types';
import { ClassificationBadge, SourceTypeBadge } from '../components/ClassificationBadge';

interface Props {
  onReportCreated: (id: string) => void;
}

export const ReportSubmissionView: React.FC<Props> = ({ onReportCreated }) => {
  const [activeTab, setActiveTab] = useState<'text' | 'pdf'>('text');
  const [rawText, setRawText] = useState<string>('');
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [country, setCountry] = useState<string>('India');
  const [companyContext, setCompanyContext] = useState<string>('Oil India Limited context');
  const [sector, setSector] = useState<string>('Oil and Gas');
  const [sourceType, setSourceType] = useState<string>('manual_paste');

  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ReportDetail | null>(null);

  const [customApiKey, setCustomApiKey] = useState<string>(() => localStorage.getItem('sentinel_gemini_key') || '');
  const [showKeyInput, setShowKeyInput] = useState<boolean>(false);

  // Synchronize key dynamically if set via Navbar modal or local storage
  React.useEffect(() => {
    const syncKey = () => {
      const stored = localStorage.getItem('sentinel_gemini_key') || '';
      setCustomApiKey(stored);
    };
    window.addEventListener('sentinel_key_updated', syncKey);
    window.addEventListener('storage', syncKey);
    return () => {
      window.removeEventListener('sentinel_key_updated', syncKey);
      window.removeEventListener('storage', syncKey);
    };
  }, []);

  const handleTextSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rawText.trim() || rawText.trim().length < 10) {
      setError('Please provide an incident narrative of at least 10 characters.');
      return;
    }

    const resolvedKey = (customApiKey.trim() || localStorage.getItem('sentinel_gemini_key') || '').trim();
    if (resolvedKey) {
      localStorage.setItem('sentinel_gemini_key', resolvedKey);
    }
    console.log("Sending API Key:", resolvedKey ? `${resolvedKey.slice(0, 6)}... (length: ${resolvedKey.length})` : "(empty - using local safety engine)");

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const resp = await api.submitTextReport({
        raw_text: rawText.trim(),
        source_type: sourceType,
        country,
        company_context: companyContext,
        sector,
        api_key: resolvedKey || undefined
      });
      setResult(resp);
    } catch (err: any) {
      setError(err.message || 'Report ingestion failed');
    } finally {
      setLoading(false);
    }
  };

  const handlePdfSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pdfFile) {
      setError('Please select a valid PDF file.');
      return;
    }

    const resolvedKey = (customApiKey.trim() || localStorage.getItem('sentinel_gemini_key') || '').trim();
    if (resolvedKey) {
      localStorage.setItem('sentinel_gemini_key', resolvedKey);
    }
    console.log("Sending API Key:", resolvedKey ? `${resolvedKey.slice(0, 6)}... (length: ${resolvedKey.length})` : "(empty - using local safety engine)");

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const formData = new FormData();
      formData.append('file', pdfFile);
      formData.append('country', country);
      formData.append('company_context', companyContext);
      formData.append('sector', sector);
      formData.append('source_type', 'pdf_upload');
      if (resolvedKey) {
        formData.append('api_key', resolvedKey);
      }

      const resp = await api.submitPdfReport(formData, resolvedKey || undefined);
      setResult(resp);
    } catch (err: any) {
      setError(err.message || 'PDF processing failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div>
        <h1 className="text-xl font-bold text-white tracking-tight">Industrial Safety Report Ingestion</h1>
        <p className="text-xs text-slate-400">
          Accepts plain text incident reports or uploaded PDF safety forms for high-assurance SIF precursor classification.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-950/60 border border-red-500/40 text-red-200 text-xs flex items-start gap-2.5">
          <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {/* Input Configuration Box */}
      <div className="bg-industrial-900 border border-industrial-800 rounded-2xl p-6 shadow-sm space-y-6">
        {/* Method Tabs */}
        <div className="flex rounded-xl bg-industrial-950 p-1 border border-industrial-800">
          <button
            type="button"
            onClick={() => { setActiveTab('text'); setError(null); }}
            className={`flex-1 flex items-center justify-center gap-2 py-2 text-xs font-medium rounded-lg transition-colors ${
              activeTab === 'text' ? 'bg-industrial-800 text-amber-400 shadow-sm' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <FileText className="w-4 h-4" />
            <span>Pasted Plain Text</span>
          </button>
          <button
            type="button"
            onClick={() => { setActiveTab('pdf'); setError(null); }}
            className={`flex-1 flex items-center justify-center gap-2 py-2 text-xs font-medium rounded-lg transition-colors ${
              activeTab === 'pdf' ? 'bg-industrial-800 text-amber-400 shadow-sm' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <UploadCloud className="w-4 h-4" />
            <span>PDF Document Upload</span>
          </button>
        </div>

        {/* Metadata Configuration */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 p-3.5 rounded-xl bg-industrial-950/80 border border-industrial-800/80">
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">Country Context</label>
            <input
              type="text"
              value={country}
              onChange={(e) => setCountry(e.target.value)}
              className="w-full px-2.5 py-1.5 bg-industrial-900 border border-industrial-700 rounded-lg text-xs text-white focus:outline-none focus:border-amber-500"
            />
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">Company / Facility Context</label>
            <input
              type="text"
              value={companyContext}
              onChange={(e) => setCompanyContext(e.target.value)}
              className="w-full px-2.5 py-1.5 bg-industrial-900 border border-industrial-700 rounded-lg text-xs text-white focus:outline-none focus:border-amber-500"
            />
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">Source Lineage Tag</label>
            <select
              value={sourceType}
              onChange={(e) => setSourceType(e.target.value)}
              className="w-full px-2.5 py-1.5 bg-industrial-900 border border-industrial-700 rounded-lg text-xs text-white focus:outline-none focus:border-amber-500"
            >
              <option value="manual_paste">Manual Paste</option>
              <option value="synthetic">Synthetic Demonstration</option>
              <option value="authorised_enterprise">Authorised OIL Report</option>
              <option value="real_public_proxy">Brazil Proxy Dataset</option>
            </select>
          </div>
        </div>

        {/* BYOK Gemini API Key Configuration */}
        <div className="p-3 rounded-xl bg-industrial-950/90 border border-industrial-800 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2">
            <Key className={`w-4 h-4 ${customApiKey ? 'text-emerald-400' : 'text-amber-400'}`} />
            <div>
              <span className="font-medium text-slate-200">Gemini AI Model Key: </span>
              <span className={customApiKey ? 'text-emerald-400 font-mono text-[11px]' : 'text-slate-400 text-[11px]'}>
                {customApiKey ? `Custom Key Configured (${customApiKey.slice(0, 6)}...${customApiKey.slice(-4)})` : 'Using Server Default GEMINI_API_KEY (or Offline Safety Rule Engine)'}
              </span>
            </div>
          </div>
          <div className="flex items-center gap-2 w-full sm:w-auto">
            <button
              type="button"
              onClick={() => setShowKeyInput(!showKeyInput)}
              className="text-[11px] px-2.5 py-1 rounded-lg bg-industrial-800 hover:bg-industrial-700 text-amber-300 font-medium transition-colors"
            >
              {showKeyInput ? 'Hide Key Input' : 'Enter Custom Key'}
            </button>
            {customApiKey && (
              <button
                type="button"
                onClick={() => {
                  setCustomApiKey('');
                  localStorage.removeItem('sentinel_gemini_key');
                }}
                className="text-[11px] px-2 py-1 rounded-lg bg-red-950/60 hover:bg-red-900/80 text-red-300 font-medium transition-colors"
              >
                Clear
              </button>
            )}
          </div>
        </div>

        {showKeyInput && (
          <div className="p-3 rounded-xl bg-amber-500/5 border border-amber-500/20 space-y-2">
            <label className="block text-[11px] font-semibold text-amber-400">
              Personal Google AI Studio API Key (Gemini 2.5 / 2.0 / 1.5 Flash)
            </label>
            <div className="flex gap-2">
              <input
                type="password"
                placeholder="AIzaSy..."
                value={customApiKey}
                onChange={(e) => {
                  setCustomApiKey(e.target.value);
                  if (e.target.value.trim()) {
                    localStorage.setItem('sentinel_gemini_key', e.target.value.trim());
                  } else {
                    localStorage.removeItem('sentinel_gemini_key');
                  }
                }}
                className="flex-1 px-3 py-1.5 bg-industrial-900 border border-industrial-700 rounded-lg text-xs font-mono text-white placeholder-slate-500 focus:outline-none focus:border-amber-500"
              />
            </div>
            <p className="text-[10px] text-slate-400">
              Your key is passed securely via request headers and directly authenticates your personal quota with Google AI Studio.
            </p>
          </div>
        )}

        {/* Form Body */}
        {activeTab === 'text' ? (
          <form onSubmit={handleTextSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-200 mb-1.5">
                Incident / Unsafe Act / Near-Miss Narrative
              </label>
              <textarea
                rows={6}
                required
                value={rawText}
                onChange={(e) => setRawText(e.target.value)}
                placeholder="Example: During night shift maintenance at Digboi Well #42, the contract roustabout attempted a high-pressure flange opening on the separator manifold line without executing LOTO or verifying bleed-off. Residual line pressure of 450 PSI blew out the gasket..."
                className="w-full p-3.5 bg-industrial-950 border border-industrial-700 rounded-xl text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 focus:ring-1 focus:ring-amber-500 font-sans leading-relaxed"
              />
              <div className="flex items-center justify-between text-[11px] text-slate-500 mt-1">
                <span>Untrusted input framing active. Prompt injection attempts will be ignored.</span>
                <span>{rawText.length} characters</span>
              </div>
            </div>

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={loading || rawText.trim().length < 10}
                className="flex items-center gap-2 px-5 py-2.5 bg-amber-400 hover:bg-amber-300 disabled:opacity-50 text-black text-xs font-semibold rounded-xl shadow-md transition-all"
              >
                {loading ? (
                  <>
                    <Sparkles className="w-4 h-4 animate-spin" />
                    <span>Analyzing Safety Precursors...</span>
                  </>
                ) : (
                  <>
                    <Send className="w-4 h-4" />
                    <span>Execute Conservative Triage</span>
                  </>
                )}
              </button>
            </div>
          </form>
        ) : (
          <form onSubmit={handlePdfSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-200 mb-1.5">
                Upload HSE Safety Incident PDF Document
              </label>
              <div className="border-2 border-dashed border-industrial-700 hover:border-amber-500/60 rounded-xl p-8 text-center bg-industrial-950/60 transition-colors">
                <UploadCloud className="w-10 h-10 text-slate-500 mx-auto mb-2" />
                <p className="text-xs text-slate-300 font-medium">Click to select PDF or drag and drop</p>
                <p className="text-[11px] text-slate-500 mt-1">Supports digital and scanned PDF incident report formats (max 10MB)</p>
                <input
                  type="file"
                  accept="application/pdf,.pdf"
                  onChange={(e) => {
                    if (e.target.files && e.target.files[0]) {
                      setPdfFile(e.target.files[0]);
                    }
                  }}
                  className="mt-3 text-xs text-slate-400 file:mr-4 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-industrial-800 file:text-amber-400 hover:file:bg-industrial-700"
                />
              </div>
              {pdfFile && (
                <div className="mt-2 flex items-center gap-2 text-xs text-emerald-400">
                  <FileCheck className="w-4 h-4" />
                  <span>Selected file: {pdfFile.name} ({(pdfFile.size / 1024).toFixed(1)} KB)</span>
                </div>
              )}
            </div>

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={loading || !pdfFile}
                className="flex items-center gap-2 px-5 py-2.5 bg-amber-400 hover:bg-amber-300 disabled:opacity-50 text-black text-xs font-semibold rounded-xl shadow-md transition-all"
              >
                {loading ? (
                  <>
                    <Sparkles className="w-4 h-4 animate-spin" />
                    <span>Extracting & Triaging PDF...</span>
                  </>
                ) : (
                  <>
                    <Send className="w-4 h-4" />
                    <span>Process PDF Safety Document</span>
                  </>
                )}
              </button>
            </div>
          </form>
        )}
      </div>

      {/* Analysis Result Banner */}
      {result && result.extracted_result && (
        <div className="bg-industrial-900 border border-industrial-800 rounded-2xl p-6 shadow-xl space-y-6 animate-causal-step-1">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-industrial-800">
            <div>
              <div className="flex items-center gap-2">
                <ClassificationBadge
                  classification={result.extracted_result.internal_classification}
                  binaryBucket={result.extracted_result.binary_bucket}
                  reviewRequired={result.extracted_result.review_required}
                  size="lg"
                />
                <SourceTypeBadge sourceType={result.source_type} />
              </div>
              <p className="text-xs text-slate-400 mt-1">
                Confidence: <span className="font-mono font-bold text-white">{(result.extracted_result.confidence * 100).toFixed(0)}%</span> • Decision Source: <span className="font-mono text-amber-400">{result.extracted_result.final_decision_source}</span>
              </p>
            </div>

            <button
              onClick={() => onReportCreated(result.id)}
              className="flex items-center gap-1.5 px-4 py-2 bg-industrial-800 hover:bg-industrial-700 border border-industrial-600 rounded-xl text-xs font-semibold text-white transition-colors self-start sm:self-auto"
            >
              <span>Open 4-Section Auditable Inspector</span>
              <ArrowRight className="w-3.5 h-3.5 text-amber-400" />
            </button>
          </div>

          {/* Verbatim Evidence Box */}
          <div className="p-4 rounded-xl bg-industrial-950 border border-industrial-800 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-amber-400 flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>Verbatim Evidence Span (Zero Hallucination Verified)</span>
            </div>
            <p className="text-xs italic text-amber-200/90 font-serif leading-relaxed bg-amber-950/20 p-2.5 rounded-lg border border-amber-500/20">
              "{result.extracted_result.evidence_quote}"
            </p>
          </div>

          {/* Causal Factors Grid */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div className="p-3.5 rounded-xl bg-industrial-950/70 border border-industrial-800">
              <div className="text-[10px] text-slate-500 uppercase font-mono">Primary IOGP Rule</div>
              <div className="text-xs font-bold text-amber-300 font-mono mt-0.5">
                {result.extracted_result.primary_iogp_rule || 'None'}
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-industrial-950/70 border border-industrial-800">
              <div className="text-[10px] text-slate-500 uppercase font-mono">Energy Source</div>
              <div className="text-xs font-bold text-slate-200 capitalize mt-0.5">
                {result.extracted_result.energy_source}
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-industrial-950/70 border border-industrial-800">
              <div className="text-[10px] text-slate-500 uppercase font-mono">Control / Barrier Failure</div>
              <div className="text-xs font-bold text-red-300 capitalize mt-0.5">
                {result.extracted_result.control_failure}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="p-3.5 rounded-xl bg-industrial-950/70 border border-industrial-800">
              <div className="text-[10px] text-slate-500 uppercase font-mono">Failed Barrier</div>
              <div className="text-xs text-slate-200 font-medium mt-0.5">
                {result.extracted_result.failed_barrier}
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-industrial-950/70 border border-industrial-800">
              <div className="text-[10px] text-slate-500 uppercase font-mono">Potential Consequence</div>
              <div className="text-xs text-slate-200 font-medium mt-0.5">
                {result.extracted_result.potential_consequence}
              </div>
            </div>
          </div>

          {/* Reasoning */}
          <div className="p-3.5 rounded-xl bg-industrial-950/70 border border-industrial-800">
            <div className="text-[10px] text-slate-500 uppercase font-mono mb-1">HSE Technical Reasoning</div>
            <p className="text-xs text-slate-300 leading-relaxed">
              {result.extracted_result.reasoning_summary}
            </p>
          </div>

          {/* Guardrail Notes */}
          {result.extracted_result.guardrail_notes && result.extracted_result.guardrail_notes.length > 0 && (
            <div className="p-3 rounded-xl bg-industrial-950 border border-industrial-800 text-[11px] text-slate-400 space-y-1">
              <span className="font-semibold text-slate-300 font-mono">Deterministic Guardrail Audit Notes:</span>
              <ul className="list-disc list-inside space-y-0.5 text-slate-400">
                {result.extracted_result.guardrail_notes.map((note, idx) => (
                  <li key={idx}>{note}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
