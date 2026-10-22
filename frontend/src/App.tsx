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
  const [activeTab, setActiveTab] = useState<TabType>('dashboard');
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
      setActiveTab('dashboard');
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

  const tabMetadata: Record<TabType, { category: string; title: string; subtitle: string }> = {
    'dashboard': { category: 'Executive & Sourcing', title: 'Executive Intelligence & Decision Overview', subtitle: 'Live supply chain telemetry, autonomous MILP mitigations & commercial savings' },
    'components': { category: 'Executive & Sourcing', title: 'Component Intelligence & Inventory Risk', subtitle: 'SKU bills of materials, tier-1 inventory buffers, and lead-time analytics' },
    'rfqs': { category: 'Executive & Sourcing', title: 'RFQ Matrix & Sourcing Benchmarks', subtitle: 'Competitive bid comparisons, volume pricing tiers, and vendor quotas' },
    'scorecards': { category: 'Executive & Sourcing', title: 'Supplier Scorecards & MCDA Weighting', subtitle: 'Multi-criteria decision analysis across quality, delivery, and compliance' },
    'suppliers': { category: 'Executive & Sourcing', title: 'Supplier 360° Directory', subtitle: 'Enterprise vendor ledger, audited certifications, and contact directory' },
    'decision-ledger': { category: 'Decision & Risk Engine', title: 'Autonomous Decision Ledger', subtitle: 'Cryptographically immutable record of autonomous optimization choices' },
    'simulator': { category: 'Decision & Risk Engine', title: 'Monte Carlo & Scenario Simulator', subtitle: 'Real-time supply disruption injection and automated re-routing solver' },
    'risk-graph': { category: 'Decision & Risk Engine', title: 'Multi-Tier Risk Dependency Graph', subtitle: 'Graph neural network topology of geopolitical, shipping & tier-2 bottlenecks' },
    'recommendations': { category: 'Decision & Risk Engine', title: 'AI Recommendation Fleet', subtitle: 'Autonomous actions generated by OR-Tools solver awaiting approval' },
    'negotiations': { category: 'Commerce & Execution', title: 'Autonomous Negotiation Center', subtitle: 'AI negotiation transcripts, target concessions, and agreed terms' },
    'contracts-orders': { category: 'Commerce & Execution', title: 'Contracts, Purchase Orders & Consignments', subtitle: 'Enterprise commercial commitments and multi-modal shipment tracking' },
    'reconciliation': { category: 'Commerce & Execution', title: '4-Way Financial Reconciliation', subtitle: 'Automated 4-way matching across PO, GRN, Inspection, and Supplier Invoice' },
    'executions': { category: 'Commerce & Execution', title: 'Execution Log & ERP Dispatch', subtitle: 'Live streaming dispatch logs into downstream SAP/Oracle/WMS' },
    'governance': { category: 'Governance & Infrastructure', title: 'Policy Engine & Human-in-the-Loop Approvals', subtitle: 'Enterprise guardrails, spend limits, and multi-signature authorization' },
    'ai-governance': { category: 'Governance & Infrastructure', title: 'AI Fleet Governance & LLM Guardrails', subtitle: 'Latency telemetry, hallucination detectors, and model validation' },
    'data-quality': { category: 'Governance & Infrastructure', title: 'Master Data Quality & Integrity Engine', subtitle: 'Anomaly detection across ERP ingestion pipelines and schema constraints' },
    'agent-activity': { category: 'Governance & Infrastructure', title: 'Agent Swarm Telemetry & Traces', subtitle: 'Real-time event streams from sourcing, pricing & risk agents' },
    'operations': { category: 'Governance & Infrastructure', title: 'System Operations & Infrastructure Traces', subtitle: 'Distributed tracing, service health, and database connection pool' },
    'audit': { category: 'Governance & Infrastructure', title: 'Cryptographic Audit Trail', subtitle: 'Immutable audit logs with hash verification for compliance and SOC2' },
    'seller-workspace': { category: 'Commercial Operations', title: 'Supplier Catalog & Order Fulfillment', subtitle: 'Seller workspace for catalog items, incoming POs, and shipment manifests' },
  };

  const currentMeta = tabMetadata[activeTab] || {
    category: 'Enterprise Intelligence',
    title: 'Workspace Overview',
    subtitle: 'Unified enterprise supply chain intelligence',
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-50 dark:bg-[#070b14] text-slate-900 dark:text-slate-100 transition-colors duration-200">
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

        {/* Enterprise View Breadcrumb & Context Header */}
        <div className="px-6 py-2.5 border-b border-slate-200/80 dark:border-slate-800/80 bg-white/60 dark:bg-[#0b1120]/60 backdrop-blur-md flex flex-col sm:flex-row sm:items-center justify-between gap-2 shrink-0">
          <div>
            <div className="flex items-center gap-2 text-[11px] font-mono text-slate-400 dark:text-slate-500">
              <span className="font-semibold text-slate-600 dark:text-slate-300">RECONCILE</span>
              <span>/</span>
              <span>{currentMeta.category}</span>
              <span>/</span>
              <span className="text-cyan-600 dark:text-cyan-400 font-bold">{currentMeta.title}</span>
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5 hidden sm:block font-medium">
              {currentMeta.subtitle}
            </div>
          </div>
          <div className="flex items-center gap-2.5 text-[10px] font-mono text-slate-500 dark:text-slate-400 shrink-0">
            <span className="flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 font-semibold border border-emerald-500/20">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
              Cluster HA: 99.99%
            </span>
            <span className="hidden md:inline px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
              p99 14ms
            </span>
          </div>
        </div>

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
