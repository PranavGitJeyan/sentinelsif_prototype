import React from 'react';
import { ShieldAlert, ShieldCheck, HelpCircle, AlertTriangle } from 'lucide-react';

interface Props {
  classification: string;
  binaryBucket?: string;
  reviewRequired?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export const ClassificationBadge: React.FC<Props> = ({
  classification,
  binaryBucket,
  reviewRequired,
  size = 'md'
}) => {
  const sizeClasses = {
    sm: 'text-xs px-2 py-0.5',
    md: 'text-xs px-2.5 py-1',
    lg: 'text-sm px-3 py-1.5 font-medium'
  };

  if (classification === 'Review' || reviewRequired) {
    return (
      <span className={`inline-flex items-center gap-1.5 rounded-md bg-amber-950/70 border border-amber-500/50 text-amber-300 font-mono ${sizeClasses[size]}`}>
        <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
        <span>SIF-potential <span className="opacity-75">(Review pending)</span></span>
      </span>
    );
  }

  if (classification === 'SIF' || binaryBucket === 'SIF-potential') {
    return (
      <span className={`inline-flex items-center gap-1.5 rounded-md bg-red-950/70 border border-red-500/50 text-red-300 font-mono ${sizeClasses[size]}`}>
        <ShieldAlert className="w-3.5 h-3.5 text-red-400 shrink-0" />
        <span>SIF-potential</span>
      </span>
    );
  }

  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md bg-emerald-950/70 border border-emerald-500/50 text-emerald-300 font-mono ${sizeClasses[size]}`}>
      <ShieldCheck className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
      <span>Non-SIF-potential</span>
    </span>
  );
};

export const SourceTypeBadge: React.FC<{ sourceType: string }> = ({ sourceType }) => {
  const map: Record<string, { label: string; bg: string; border: string; text: string }> = {
    synthetic: {
      label: 'SYNTHETIC DEMO',
      bg: 'bg-purple-950/60',
      border: 'border-purple-500/40',
      text: 'text-purple-300'
    },
    real_public_proxy: {
      label: 'BRAZIL PROXY',
      bg: 'bg-blue-950/60',
      border: 'border-blue-500/40',
      text: 'text-blue-300'
    },
    manual_paste: {
      label: 'MANUAL PASTE',
      bg: 'bg-slate-800',
      border: 'border-slate-600',
      text: 'text-slate-300'
    },
    pdf_upload: {
      label: 'PDF UPLOAD',
      bg: 'bg-indigo-950/60',
      border: 'border-indigo-500/40',
      text: 'text-indigo-300'
    },
    authorised_enterprise: {
      label: 'OIL INDIA AUTHORISED',
      bg: 'bg-amber-950/60',
      border: 'border-amber-500/40',
      text: 'text-amber-300'
    }
  };

  const item = map[sourceType] || {
    label: sourceType.toUpperCase(),
    bg: 'bg-slate-800',
    border: 'border-slate-600',
    text: 'text-slate-300'
  };

  return (
    <span className={`inline-flex items-center text-[10px] tracking-wider font-semibold px-2 py-0.5 rounded border ${item.bg} ${item.border} ${item.text}`}>
      {item.label}
    </span>
  );
};
