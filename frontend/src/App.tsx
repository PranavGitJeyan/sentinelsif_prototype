import React, { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { LoginView } from './views/LoginView';
import { Navbar } from './components/Navbar';
import { DashboardView } from './views/DashboardView';
import { ReportSubmissionView } from './views/ReportSubmissionView';
import { ReportDetailView } from './views/ReportDetailView';
import { HumanReviewQueueView } from './views/HumanReviewQueueView';
import { DatasetRegistryView } from './views/DatasetRegistryView';
import { AuditLogView } from './views/AuditLogView';
import { DemoModeModal } from './views/DemoModeModal';

const AppContent: React.FC = () => {
  const { user, loading } = useAuth();
  const [currentView, setCurrentView] = useState<string>('dashboard');
  const [selectedReportId, setSelectedReportId] = useState<string | null>(null);
  const [isDemoOpen, setIsDemoOpen] = useState<boolean>(false);

  // Prefill state for Report Submission when loaded from Demo Mode
  const [demoPrefill, setDemoPrefill] = useState<{
    text: string;
    sourceType: string;
    country: string;
    company: string;
  } | null>(null);

  if (loading) {
    return (
      <div className="min-h-screen bg-industrial-950 flex items-center justify-center text-slate-400 text-xs">
        <div className="flex items-center gap-3">
          <div className="w-4 h-4 border-2 border-amber-400 border-t-transparent rounded-full animate-spin" />
          <span>Initializing SentinelSIF Decision Engine...</span>
        </div>
      </div>
    );
  }

  if (!user) {
    return <LoginView />;
  }

  const handleSelectReport = (id: string) => {
    setSelectedReportId(id);
    setCurrentView('report_detail');
  };

  const handleDemoSelect = (text: string, sourceType: string, country: string, company: string) => {
    setDemoPrefill({ text, sourceType, country, company });
    setCurrentView('submit');
  };

  return (
    <div className="min-h-screen bg-industrial-950 text-slate-100 flex flex-col selection:bg-amber-500 selection:text-black">
      <Navbar
        currentView={currentView}
        onNavigate={(view) => {
          setCurrentView(view);
          if (view !== 'report_detail') setSelectedReportId(null);
        }}
        onOpenDemo={() => setIsDemoOpen(true)}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {currentView === 'dashboard' && (
          <DashboardView
            onSelectReport={handleSelectReport}
            onNavigateSubmit={() => setCurrentView('submit')}
          />
        )}

        {currentView === 'submit' && (
          <ReportSubmissionView
            onReportCreated={(newId) => handleSelectReport(newId)}
          />
        )}

        {currentView === 'report_detail' && selectedReportId && (
          <ReportDetailView
            reportId={selectedReportId}
            onBack={() => setCurrentView('dashboard')}
          />
        )}

        {currentView === 'review_queue' && (
          <HumanReviewQueueView
            onSelectReport={handleSelectReport}
          />
        )}

        {currentView === 'datasets' && (
          <DatasetRegistryView />
        )}

        {currentView === 'audit' && user.role === 'admin' && (
          <AuditLogView />
        )}
      </main>

      <DemoModeModal
        isOpen={isDemoOpen}
        onClose={() => setIsDemoOpen(false)}
        onSelectScenario={handleDemoSelect}
      />

      {/* Footer */}
      <footer className="bg-industrial-900 border-t border-industrial-800/80 py-4 text-center text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>SentinelSIF © 2026 • Oil India Limited Decision Support Platform</span>
          <span className="font-mono text-[11px]">Conservative SIF Precursor Safety Standard (EEI 2019 / IOGP Aligned)</span>
        </div>
      </footer>
    </div>
  );
};

export function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}

export default App;
