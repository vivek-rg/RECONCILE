import React, { useState, useEffect, useCallback } from 'react';
import { Sidebar, TabType } from './components/Sidebar';
import { Header } from './components/Header';
import { DashboardView } from './views/DashboardView';
import { SimulatorView } from './views/SimulatorView';
import { RecommendationsView } from './views/RecommendationsView';
import { GovernanceView } from './views/GovernanceView';
import { ExecutionsView } from './views/ExecutionsView';
import { AuditView } from './views/AuditView';
import { SuppliersView } from './views/SuppliersView';
import { ComponentIntelligenceView } from './views/ComponentIntelligenceView';
import { RfqQuotesView } from './views/RfqQuotesView';
import { NegotiationCenterView } from './views/NegotiationCenterView';
import { SellerWorkspaceView } from './views/SellerWorkspaceView';
import { AgentActivityView } from './views/AgentActivityView';
import { SupplierScorecardView } from './views/SupplierScorecardView';
import { ContractsOrdersView } from './views/ContractsOrdersView';
import { DecisionLedgerView } from './views/DecisionLedgerView';
import { RiskGraphView } from './views/RiskGraphView';
import { OperationsCenterView } from './views/OperationsCenterView';
import { AiGovernanceView } from './views/AiGovernanceView';
import { FinancialReconciliationView } from './views/FinancialReconciliationView';
import { DataQualityView } from './views/DataQualityView';
import { CommandPalette } from './components/CommandPalette';
import { AiCopilotModal } from './components/AiCopilotModal';
import { BulkOperationsModal } from './components/BulkOperationsModal';
import { QuotationEditorModal } from './components/QuotationEditorModal';
import { api } from './api/client';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import {
  Recommendation,
  Supplier,
  RiskEvent,
  Policy,
  OutcomeAnalytics,
} from './types';

const AppContent: React.FC = () => {
  const { user, isSeller } = useAuth();
  const [activeTab, setActiveTab] = useState<TabType>('components');
  const [isRefreshing, setIsRefreshing] = useState(false);

  // Workflow Routing State
  const [activeRfqId] = useState<string | null>(null);
  const [activeQuotationId, setActiveQuotationId] = useState<string | null>(null);

  // Core Platform Data State
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [risks, setRisks] = useState<RiskEvent[]>([]);
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [analytics, setAnalytics] = useState<OutcomeAnalytics | null>(null);
  const [selectedRec, setSelectedRec] = useState<Recommendation | null>(null);

  // Modals & Palette State
  const [isCommandPaletteOpen, setIsCommandPaletteOpen] = useState(false);
  const [isCopilotOpen, setIsCopilotOpen] = useState(false);
  const [isBulkOpsOpen, setIsBulkOpsOpen] = useState(false);
  const [editingQuoteId, setEditingQuoteId] = useState<string | null>(null);

  // Switch default tab when tenant role changes
  useEffect(() => {
    if (isSeller) {
      setActiveTab('seller-workspace');
    } else {
      setActiveTab('components');
    }
  }, [user?.organization_type]);

  // Global Keyboard Shortcuts (Ctrl+K or Cmd+K)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        setIsCommandPaletteOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const loadAllData = useCallback(async () => {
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
  }, [selectedRec]);

  useEffect(() => {
    loadAllData();
  }, [loadAllData]);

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

  const handleOpenRfqFromComponent = (_componentId: string, _componentName?: string, _targetQty?: number) => {
    setActiveTab('rfqs');
  };

  const handleStartNegotiationFromQuote = (quotationId: string, _supplierName?: string) => {
    setActiveQuotationId(quotationId);
    setActiveTab('negotiations');
  };

  const handleEditQuote = (quotationId: string) => {
    setEditingQuoteId(quotationId);
  };

  const pendingApprovals = recommendations.filter(
    (r) => r.status === 'PROPOSED' || r.status === 'UNDER_REVIEW'
  );

  const activeOrgId = user?.organization_id || 'org-buyer-01';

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
        <Header
          onRefresh={loadAllData}
          isRefreshing={isRefreshing}
          onOpenCommandPalette={() => setIsCommandPaletteOpen(true)}
          onOpenCopilot={() => setIsCopilotOpen(true)}
          onOpenBulkOps={() => setIsBulkOpsOpen(true)}
        />

        <main className="flex-1 overflow-y-auto p-6 max-w-7xl w-full mx-auto">
          {/* Sourcing & Component Intelligence */}
          {activeTab === 'components' && (
            <ComponentIntelligenceView onOpenRfq={handleOpenRfqFromComponent} />
          )}

          {/* RFQ & Quote Matrix */}
          {activeTab === 'rfqs' && (
            <RfqQuotesView
              initialRfqId={activeRfqId}
              onStartNegotiation={handleStartNegotiationFromQuote}
              onEditQuote={handleEditQuote}
            />
          )}

          {/* Supplier Performance Scorecards & MCDA Weighting */}
          {activeTab === 'scorecards' && (
            <SupplierScorecardView orgId={activeOrgId} />
          )}

          {/* Enterprise Contracts, POs & Logistics */}
          {activeTab === 'contracts-orders' && (
            <ContractsOrdersView orgId={activeOrgId} />
          )}

          {/* Decision Ledger & Explainability Timeline */}
          {activeTab === 'decision-ledger' && (
            <DecisionLedgerView />
          )}

          {/* Multi-Tier Risk Dependency Graph */}
          {activeTab === 'risk-graph' && (
            <RiskGraphView />
          )}

          {/* 4-Way Financial Commercial Reconciliation */}
          {activeTab === 'reconciliation' && (
            <FinancialReconciliationView />
          )}

          {/* Operations & Distributed Lifecycle Telemetry */}
          {activeTab === 'operations' && (
            <OperationsCenterView />
          )}

          {/* Autonomous AI Governance Fleet */}
          {activeTab === 'ai-governance' && (
            <AiGovernanceView />
          )}

          {/* Master Data Quality & Integrity Engine */}
          {activeTab === 'data-quality' && (
            <DataQualityView />
          )}

          {/* Commercial Negotiations */}
          {activeTab === 'negotiations' && (
            <NegotiationCenterView initialQuotationId={activeQuotationId} />
          )}

          {/* Live Agent Activity */}
          {activeTab === 'agent-activity' && <AgentActivityView />}

          {/* Seller Operations & Catalog */}
          {activeTab === 'seller-workspace' && <SellerWorkspaceView />}

          {/* Executive Dashboard */}
          {activeTab === 'dashboard' && (
            <DashboardView
              recommendations={recommendations}
              risks={risks}
              suppliers={suppliers}
              analytics={analytics}
              onNavigate={(tab) => setActiveTab(tab as TabType)}
              onSelectRec={setSelectedRec}
            />
          )}

          {/* Disruption & Scenario Simulator */}
          {activeTab === 'simulator' && (
            <SimulatorView
              suppliers={suppliers}
              onRecommendationGenerated={handleRecommendationGenerated}
            />
          )}

          {/* AI Recommendations */}
          {activeTab === 'recommendations' && (
            <RecommendationsView
              recommendations={recommendations}
              selectedRec={selectedRec}
              onSelectRec={setSelectedRec}
              onRefresh={loadAllData}
              onExecute={handleExecute}
            />
          )}

          {/* Governance & Policy Engine */}
          {activeTab === 'governance' && (
            <GovernanceView
              policies={policies}
              pendingRecommendations={pendingApprovals}
              onRefresh={loadAllData}
            />
          )}

          {/* Execution Log */}
          {activeTab === 'executions' && <ExecutionsView />}

          {/* Immutable Audit Trail */}
          {activeTab === 'audit' && (
            <AuditView recommendations={recommendations} />
          )}

          {/* Supplier 360° Directory */}
          {activeTab === 'suppliers' && <SuppliersView suppliers={suppliers} />}
        </main>
      </div>

      {/* Global Command Palette (Ctrl+K) */}
      <CommandPalette
        isOpen={isCommandPaletteOpen}
        onClose={() => setIsCommandPaletteOpen(false)}
        onNavigate={(tab) => setActiveTab(tab as TabType)}
        onOpenCopilot={() => setIsCopilotOpen(true)}
        onOpenBulk={() => setIsBulkOpsOpen(true)}
        currentOrgId={activeOrgId}
      />

      {/* Grounded AI Copilot Modal */}
      <AiCopilotModal
        isOpen={isCopilotOpen}
        onClose={() => setIsCopilotOpen(false)}
        currentOrgId={activeOrgId}
      />

      {/* Bulk CSV & Reports Modal */}
      <BulkOperationsModal
        isOpen={isBulkOpsOpen}
        onClose={() => setIsBulkOpsOpen(false)}
        orgId={activeOrgId}
        onImportSuccess={loadAllData}
      />

      {/* Manual Quotation & Versioning Modal */}
      {editingQuoteId && (
        <QuotationEditorModal
          quotationId={editingQuoteId}
          quoteNumber={`Q-${editingQuoteId.slice(0, 8)}`}
          isOpen={!!editingQuoteId}
          onClose={() => setEditingQuoteId(null)}
          onSuccess={() => {
            setEditingQuoteId(null);
            loadAllData();
          }}
          currentUserId={user?.id}
          currentUserName={user?.organization_name || 'Procurement User'}
        />
      )}
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <ThemeProvider>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </ThemeProvider>
  );
};

export default App;
