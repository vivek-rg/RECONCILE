import React, { useState, useEffect } from 'react';
import { Sidebar, TabType } from './components/Sidebar';
import { Header } from './components/Header';
import { DashboardView } from './views/DashboardView';
import { SimulatorView } from './views/SimulatorView';
import { RecommendationsView } from './views/RecommendationsView';
import { GovernanceView } from './views/GovernanceView';
import { ExecutionsView } from './views/ExecutionsView';
import { AuditView } from './views/AuditView';
import { SuppliersView } from './views/SuppliersView';
import { api } from './api/client';
import { ThemeProvider } from './context/ThemeContext';
import {
  Recommendation,
  Supplier,
  RiskEvent,
  Policy,
  OutcomeAnalytics,
} from './types';

const AppContent: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabType>('dashboard');
  const [isRefreshing, setIsRefreshing] = useState(false);

  // Core Platform Data State
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [risks, setRisks] = useState<RiskEvent[]>([]);
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [analytics, setAnalytics] = useState<OutcomeAnalytics | null>(null);

  const [selectedRec, setSelectedRec] = useState<Recommendation | null>(null);

  const loadAllData = async () => {
    setIsRefreshing(true);
    try {
      const [
        suppliersData,
        recommendationsData,
        risksData,
        policiesData,
        analyticsData,
      ] = await Promise.all([
        api.getSuppliers(),
        api.getRecommendations(),
        api.getRisks(),
        api.getPolicies(),
        api.getOutcomesAnalytics(),
      ]);

      setSuppliers(suppliersData);
      setRecommendations(recommendationsData);
      setRisks(risksData);
      setPolicies(policiesData);
      setAnalytics(analyticsData);

      if (recommendationsData.length > 0 && !selectedRec) {
        setSelectedRec(recommendationsData[0]);
      }
    } catch (err: any) {
      console.error('Error fetching RECONCILE state:', err);
    } finally {
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    loadAllData();
  }, []);

  const handleRecommendationGenerated = (newRec: Recommendation) => {
    setRecommendations((prev) => [newRec, ...prev]);
    setSelectedRec(newRec);
    setActiveTab('recommendations');
  };

  const handleExecute = async (recId: string) => {
    try {
      await api.executeRecommendation(recId);
      alert('Recommendation executed successfully into simulated downstream ERP & WMS!');
      loadAllData();
      setActiveTab('executions');
    } catch (err: any) {
      alert(`Execution error: ${err.message}`);
    }
  };

  const pendingApprovals = recommendations.filter(
    (r) => r.status === 'PROPOSED' || r.status === 'UNDER_REVIEW'
  );

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-100 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors duration-200">
      {/* Persistent Left Sidebar */}
      <Sidebar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        pendingCount={pendingApprovals.length}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header onRefresh={loadAllData} isRefreshing={isRefreshing} />

        <main className="flex-1 overflow-y-auto p-8 max-w-7xl w-full mx-auto">
          {activeTab === 'dashboard' && (
            <DashboardView
              recommendations={recommendations}
              risks={risks}
              suppliers={suppliers}
              analytics={analytics}
              onNavigate={setActiveTab}
              onSelectRec={setSelectedRec}
            />
          )}

          {activeTab === 'simulator' && (
            <SimulatorView
              suppliers={suppliers}
              onRecommendationGenerated={handleRecommendationGenerated}
            />
          )}

          {activeTab === 'recommendations' && (
            <RecommendationsView
              recommendations={recommendations}
              selectedRec={selectedRec}
              onSelectRec={setSelectedRec}
              onRefresh={loadAllData}
              onExecute={handleExecute}
            />
          )}

          {activeTab === 'governance' && (
            <GovernanceView
              policies={policies}
              pendingRecommendations={pendingApprovals}
              onRefresh={loadAllData}
            />
          )}

          {activeTab === 'executions' && <ExecutionsView />}

          {activeTab === 'audit' && (
            <AuditView recommendations={recommendations} />
          )}

          {activeTab === 'suppliers' && <SuppliersView suppliers={suppliers} />}
        </main>
      </div>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <ThemeProvider>
      <AppContent />
    </ThemeProvider>
  );
};

export default App;
