import React, { useState, useEffect } from 'react';
import {
  Database,
  Cpu,
  Layers,
  Sparkles,
  RefreshCw,
  CheckCircle,
  AlertCircle,
  FileCode,
  Sliders,
  Play
} from 'lucide-react';
import { api } from '../api/client';
import type { DatasetInfo, ModelVersionInfo } from '../types';
import { useAuth } from '../context/AuthContext';

export const DatasetRegistryView: React.FC = () => {
  const { user } = useAuth();
  const [datasets, setDatasets] = useState<DatasetInfo[]>([]);
  const [models, setModels] = useState<ModelVersionInfo[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Train state (Admin)
  const [selectedTarget, setSelectedTarget] = useState<string>('brazil_india_combined');
  const [selectedDatasets, setSelectedDatasets] = useState<string[]>(['brazil_proxy_v1', 'synthetic_oil_gas_v1']);
  const [training, setTraining] = useState<boolean>(false);
  const [trainMessage, setTrainMessage] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [dsData, modelData] = await Promise.all([
        api.listDatasets(),
        api.listModels()
      ]);
      setDatasets(dsData);
      setModels(modelData);
    } catch (err: any) {
      setError(err.message || 'Failed to load datasets and models.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleTrain = async (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedDatasets.length === 0) {
      alert('Please select at least one dataset.');
      return;
    }

    setTraining(true);
    setTrainMessage(null);
    try {
      const res = await api.trainModel({
        model_target: selectedTarget,
        selected_dataset_ids: selectedDatasets,
        random_seed: 42
      });
      setTrainMessage(res.message);
      loadData();
    } catch (err: any) {
      alert(`Training failed: ${err.message}`);
    } finally {
      setTraining(false);
    }
  };

  const toggleDataset = (id: string) => {
    if (selectedDatasets.includes(id)) {
      setSelectedDatasets(selectedDatasets.filter((d) => d !== id));
    } else {
      setSelectedDatasets([...selectedDatasets, id]);
    }
  };

  return (
    <div className="space-y-8 max-w-6xl mx-auto">
      <div>
        <h1 className="text-xl font-bold text-white tracking-tight">Explicit Dataset & Model Registry</h1>
        <p className="text-xs text-slate-400">
          Strict dataset segregation, provenance audit logs, and versioned scikit-learn baseline model pipelines.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-950/60 border border-red-500/40 text-red-200 text-xs">
          {error}
        </div>
      )}

      {/* Datasets Section */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <Database className="w-4 h-4 text-amber-400" />
          <h2 className="text-sm font-bold text-white uppercase font-mono tracking-wider">
            Registered Datasets & Provenance Lineage
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {datasets.map((ds) => (
            <div
              key={ds.dataset_id}
              className="p-5 rounded-2xl bg-industrial-900 border border-industrial-800 space-y-3 flex flex-col justify-between"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-industrial-950 border border-industrial-700 text-slate-300">
                    {ds.dataset_id}
                  </span>
                  <span className={`text-[10px] font-mono font-semibold px-2 py-0.5 rounded ${
                    ds.status === 'ready' ? 'bg-emerald-950 text-emerald-300 border border-emerald-500/30' : 'bg-slate-800 text-slate-400'
                  }`}>
                    {ds.status.toUpperCase()}
                  </span>
                </div>

                <div className="font-bold text-sm text-white">{ds.dataset_name}</div>
                <p className="text-[11px] text-slate-400 line-clamp-3 leading-relaxed">
                  {ds.metadata.notes || 'Dataset metadata and provenance.'}
                </p>
              </div>

              <div className="pt-3 border-t border-industrial-800/80 space-y-1 text-[11px] font-mono text-slate-400">
                <div className="flex justify-between">
                  <span>Country:</span>
                  <span className="text-slate-200 font-semibold">{ds.country}</span>
                </div>
                <div className="flex justify-between">
                  <span>Context:</span>
                  <span className="text-slate-200 truncate max-w-[150px]">{ds.company}</span>
                </div>
                <div className="flex justify-between">
                  <span>Row Count:</span>
                  <span className="text-amber-400 font-bold">{ds.row_count}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Model Registry Section */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <Cpu className="w-4 h-4 text-amber-400" />
          <h2 className="text-sm font-bold text-white uppercase font-mono tracking-wider">
            Versioned ML Models & Training Manifests
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {models.map((mod) => (
            <div
              key={mod.id}
              className={`p-5 rounded-2xl bg-industrial-900 border ${
                mod.is_active ? 'border-amber-500/60 shadow-lg shadow-amber-500/5' : 'border-industrial-800'
              } space-y-4`}
            >
              <div className="flex items-center justify-between">
                <div className="text-xs font-mono font-bold text-white flex items-center gap-1.5">
                  <span>{mod.model_name}</span>
                  <span className="text-[10px] text-slate-500">v{mod.version}</span>
                </div>
                {mod.is_active && (
                  <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-amber-950 border border-amber-500 text-amber-300">
                    ACTIVE
                  </span>
                )}
              </div>

              <div className="text-[11px] text-slate-400 font-mono">
                {mod.model_type}
              </div>

              {/* Metrics Display */}
              <div className="p-3 rounded-xl bg-industrial-950 border border-industrial-800 space-y-1.5 text-xs font-mono">
                <div className="flex justify-between">
                  <span className="text-slate-400">Macro F1:</span>
                  <span className="font-bold text-white">{(mod.metrics.macro_f1 || 0).toFixed(3)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">SIF Recall:</span>
                  <span className="font-bold text-red-400">{(mod.metrics.sif_recall || 0).toFixed(3)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Non-SIF Precision:</span>
                  <span className="font-bold text-emerald-400">{(mod.metrics.nonsif_precision || 0).toFixed(3)}</span>
                </div>
                <div className="flex justify-between text-[10px] text-slate-500 pt-1 border-t border-industrial-800">
                  <span>Test Sample:</span>
                  <span>{mod.metrics.test_sample_size || '--'} records</span>
                </div>
              </div>

              <div className="text-[10px] text-slate-500 font-mono truncate">
                Trained on: {mod.base_dataset_ids.join(', ')}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Admin Action: Model Training Panel */}
      {user?.role === 'admin' && (
        <div className="bg-industrial-900 border border-industrial-800 rounded-2xl p-6 shadow-sm space-y-5">
          <div className="flex items-center gap-2">
            <Sliders className="w-4 h-4 text-amber-400" />
            <h2 className="text-sm font-bold text-white uppercase font-mono tracking-wider">
              Administrator Action: Train Versioned Baseline Model
            </h2>
          </div>

          {trainMessage && (
            <div className="p-3.5 rounded-xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-200 text-xs flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0" />
              <span>{trainMessage}</span>
            </div>
          )}

          <form onSubmit={handleTrain} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-mono text-slate-400 mb-1.5 uppercase">
                  Model Target Identifier
                </label>
                <select
                  value={selectedTarget}
                  onChange={(e) => setSelectedTarget(e.target.value)}
                  className="w-full px-3 py-2 bg-industrial-950 border border-industrial-700 rounded-xl text-xs text-white focus:outline-none focus:border-amber-500"
                >
                  <option value="brazil_baseline">brazil_baseline (Proxy Baseline)</option>
                  <option value="india_adapted">india_adapted (Indian Oilfield Context)</option>
                  <option value="brazil_india_combined">brazil_india_combined (Multi-Source Adapt)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-mono text-slate-400 mb-1.5 uppercase">
                  Explicit Training Datasets
                </label>
                <div className="flex flex-wrap gap-2">
                  {datasets.filter(d => d.status === 'ready').map((ds) => {
                    const isSelected = selectedDatasets.includes(ds.dataset_id);
                    return (
                      <button
                        key={ds.dataset_id}
                        type="button"
                        onClick={() => toggleDataset(ds.dataset_id)}
                        className={`px-3 py-1.5 rounded-lg text-xs font-mono transition-colors border ${
                          isSelected
                            ? 'bg-amber-400 text-black border-amber-400 font-bold'
                            : 'bg-industrial-950 text-slate-400 border-industrial-700 hover:text-white'
                        }`}
                      >
                        {ds.dataset_id}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            <div className="flex justify-end pt-2">
              <button
                type="submit"
                disabled={training}
                className="flex items-center gap-2 px-5 py-2 bg-amber-400 hover:bg-amber-300 disabled:opacity-50 text-black text-xs font-semibold rounded-xl shadow transition-colors"
              >
                {training ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-black" />}
                <span>{training ? 'Training Model...' : 'Execute Model Training'}</span>
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
