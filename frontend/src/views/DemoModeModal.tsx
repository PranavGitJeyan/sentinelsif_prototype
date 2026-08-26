import React from 'react';
import { X, Sparkles, AlertTriangle, ArrowRight, ShieldCheck, Flame, Layers } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onSelectScenario: (text: string, sourceType: string, country: string, company: string) => void;
}

const DEMO_SCENARIOS = [
  {
    title: "1. High-Pressure Flange Opening (Missing LOTO)",
    rule: "Energy Isolation + Line of Fire",
    bucket: "SIF-potential",
    text: "During night shift maintenance at Digboi Well #42, the contract roustabout attempted a high-pressure flange opening on the separator manifold line without executing LOTO or verifying bleed-off. Residual line pressure of 450 PSI blew out the gasket, causing high-velocity hydrocarbon fluid spray directly into the worker's line of fire.",
    expected: "High-pressure stored energy (450 PSI) with absent LOTO/bleed-off verification."
  },
  {
    title: "2. Canteen Slip on Wet Floor",
    rule: "None (Low Energy)",
    bucket: "Non-SIF-potential",
    text: "In the administrative base camp canteen in Duliajan, a tea boy spilled water on the tiled floor near the tea counter. A store clerk slipped and caught his balance without falling or injury.",
    expected: "Domestic slip on flat surface with zero high-energy or fatality potential."
  },
  {
    title: "3. Unclamped Scaffold near Crane Swing",
    rule: "Work at Height + Safe Lifting + Line of Fire",
    bucket: "SIF-potential",
    text: "Scaffolders erected a 6-meter working platform near the high-voltage overhead transmission line at Wellhead 18 without fitting toe-boards or diagonal cross-braces, while a 15-ton mobile crane swung drill pipes within 1 meter of the unstable scaffold.",
    expected: "Multiple high-hazard precursors: 6m height, crane collision trajectory, and high-voltage proximity."
  },
  {
    title: "4. Confined Pump Pit Entry (No Gas Test)",
    rule: "Confined Space",
    bucket: "SIF-potential",
    text: "While inspecting the mud pump suction valve on Rig-07 in Duliajan, the mechanic entered the confined pump pit without obtaining a Confined Space PTW, conducting multi-gas atmospheric testing (H2S/LEL), or stationing a standby attendant.",
    expected: "Enclosed pit entry with potential toxic/asphyxiating atmosphere without gas testing or attendant."
  },
  {
    title: "5. Hot Work Cutting near Crude Manifold",
    rule: "Hot Work + Energy Isolation",
    bucket: "SIF-potential",
    text: "Welder initiated hot work torch cutting on a bracket adjacent to the crude oil delivery manifold at Moran GGS without conducting a hot work gas test (LEL) or verifying zero energy isolation of the bypass line.",
    expected: "Ignition source introduced adjacent to hydrocarbon line without verified isolation or LEL gas testing."
  },
  {
    title: "6. Suspended 25-Ton Casing Load over Personnel",
    rule: "Safe Mechanical Lifting + Line of Fire",
    bucket: "SIF-potential",
    text: "During casing running operations on the drill rig floor, a 25-ton casing collar was hoisted by the hydraulic crane while a roughneck remained standing directly beneath the suspended load on the rotary table.",
    expected: "Personnel standing directly in line of fire beneath 25-ton suspended crane load."
  }
];

export const DemoModeModal: React.FC<Props> = ({ isOpen, onClose, onSelectScenario }) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-causal-step-1">
      <div className="bg-industrial-900 border border-purple-500/40 rounded-2xl w-full max-w-3xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Modal Header */}
        <div className="p-5 bg-gradient-to-r from-purple-950/80 to-industrial-900 border-b border-industrial-800 flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-purple-900/60 border border-purple-500/50 flex items-center justify-center text-purple-300">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white flex items-center gap-2">
                <span>Evaluator & Judge Demonstration Suite</span>
                <span className="text-[10px] font-mono bg-purple-950 text-purple-300 border border-purple-500/40 px-2 py-0.5 rounded">
                  SIH PS 165
                </span>
              </h2>
              <p className="text-xs text-slate-400">
                1-Click loading of realistic Indian oilfield scenarios across key high-hazard categories.
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-industrial-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Mandatory Provenance Banner */}
        <div className="bg-amber-950/40 border-b border-amber-500/30 px-5 py-2.5 flex items-center gap-2 text-xs text-amber-300">
          <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
          <span className="font-bold tracking-wide font-mono">
            SYNTHETIC DEMONSTRATION DATA — NOT AN ACTUAL OIL INDIA INCIDENT
          </span>
        </div>

        {/* Scenarios List */}
        <div className="p-5 space-y-3 overflow-y-auto flex-1">
          {DEMO_SCENARIOS.map((sc, idx) => (
            <div
              key={idx}
              className="p-4 rounded-xl bg-industrial-950 border border-industrial-800 hover:border-purple-500/50 hover:bg-industrial-850/80 transition-all flex flex-col sm:flex-row sm:items-center justify-between gap-3 group"
            >
              <div className="space-y-1.5 max-w-xl">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-white">{sc.title}</span>
                  <span className={`text-[10px] font-mono font-semibold px-2 py-0.5 rounded ${
                    sc.bucket === 'SIF-potential' ? 'bg-red-950 text-red-300 border border-red-500/30' : 'bg-emerald-950 text-emerald-300 border border-emerald-500/30'
                  }`}>
                    {sc.bucket}
                  </span>
                </div>
                <div className="text-[11px] text-amber-400/90 font-mono">
                  Target IOGP Rule: {sc.rule}
                </div>
                <p className="text-xs text-slate-300 line-clamp-2 italic">
                  "{sc.text}"
                </p>
              </div>

              <button
                onClick={() => {
                  onSelectScenario(sc.text, 'synthetic', 'India', 'Oil India Limited context');
                  onClose();
                }}
                className="flex items-center gap-1.5 px-3 py-1.5 bg-purple-950 hover:bg-purple-900 border border-purple-500/40 rounded-lg text-xs font-semibold text-purple-200 group-hover:text-white transition-colors shrink-0 self-start sm:self-auto"
              >
                <span>Load Scenario</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>

        {/* Footer */}
        <div className="p-4 bg-industrial-950 border-t border-industrial-800 text-right">
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg bg-industrial-800 hover:bg-industrial-700 text-xs font-medium text-slate-300 transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
