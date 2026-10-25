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
import { IntelligenceReportsView } from './views/IntelligenceReportsView';
import { BuyerProfileSettingsView } from './views/BuyerProfileSettingsView';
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
import {
  Cpu,
  FileText,
  Building2,
  Sliders,
  Bot,
  Activity,
  Sparkles,
  Share2,
  History,
  Scale,
  ShieldCheck,
  FileCheck,
  Terminal,
  Lock,
  Database,
  Zap,
} from 'lucide-react';

type SourcingSubTab = 'components' | 'rfqs' | 'suppliers' | 'scorecards';
type NegotiationSubTab = 'negotiations' | 'agent-activity';
type ReportsSubTab = 'reports-hub' | 'recommendations' | 'simulator' | 'risk-graph' | 'decision-ledger' | 'reconciliation';
type CompanySubTab = 'buyer-profile' | 'governance' | 'ai-governance' | 'contracts-orders' | 'operations' | 'audit' | 'data-quality' | 'executions';

const AppContent: React.FC = () => {
  const { user, isSeller } = useAuth();
  const [activeTab, setActiveTab] = useState<TabType>('dashboard');
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [isMobileOpen, setIsMobileOpen] = useState(false);

  // Sub-navigation state per primary workspace
  const [sourcingSubTab, setSourcingSubTab] = useState<SourcingSubTab>('components');
  const [negotiationSubTab, setNegotiationSubTab] = useState<NegotiationSubTab>('negotiations');
  const [reportsSubTab, setReportsSubTab] = useState<ReportsSubTab>('reports-hub');
  const [companySubTab, setCompanySubTab] = useState<CompanySubTab>('governance');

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

  // Central Navigation Handler with sub-tab alignment
  const handleNavigate = (tab: TabType | string) => {
    const target = tab as TabType;
    if (['components', 'rfqs', 'suppliers', 'scorecards'].includes(target)) {
      setSourcingSubTab(target as SourcingSubTab);
    } else if (['negotiations', 'agent-activity'].includes(target)) {
      setNegotiationSubTab(target as NegotiationSubTab);
    } else if (['reports-hub', 'recommendations', 'simulator', 'risk-graph', 'decision-ledger', 'reconciliation'].includes(target)) {
      setReportsSubTab(target as ReportsSubTab);
    } else if (['buyer-profile', 'governance', 'ai-governance', 'contracts-orders', 'operations', 'audit', 'data-quality', 'executions'].includes(target)) {
      setCompanySubTab(target as CompanySubTab);
    }
    setActiveTab(target);
  };

  const handleRecommendationGenerated = (newRec: Recommendation) => {
    setRecommendations((prev) => [newRec, ...prev]);
    setSelectedRec(newRec);
    handleNavigate('recommendations');
  };

  const handleExecute = async (recId: string) => {
    try {
      await api.executeRecommendation(recId);
      alert('Recommendation executed successfully into simulated downstream ERP & WMS!');
      loadAllData();
      handleNavigate('executions');
    } catch (err: any) {
      alert(`Execution error: ${err.message}`);
    }
  };

  const handleOpenRfqFromComponent = (_componentId: string, _componentName?: string, _targetQty?: number) => {
    handleNavigate('rfqs');
  };

  const handleStartNegotiationFromQuote = (quotationId: string, _supplierName?: string) => {
    setActiveQuotationId(quotationId);
    handleNavigate('negotiations');
  };

  const handleEditQuote = (quotationId: string) => {
    setEditingQuoteId(quotationId);
  };

  const pendingApprovals = recommendations.filter(
    (r) => r.status === 'PROPOSED' || r.status === 'UNDER_REVIEW'
  );

  const activeOrgId = user?.organization_id || 'org-buyer-01';

  // Workspace Determination
  const activeWorkspace: 'dashboard' | 'sourcing' | 'negotiation' | 'reports' | 'company-policies' | 'seller-workspace' = (() => {
    if (isSeller) return 'seller-workspace';
    if (activeTab === 'dashboard') return 'dashboard';
    if (activeTab === 'sourcing' || ['components', 'rfqs', 'suppliers', 'scorecards'].includes(activeTab)) return 'sourcing';
    if (activeTab === 'negotiation' || ['negotiations', 'agent-activity'].includes(activeTab)) return 'negotiation';
    if (activeTab === 'reports' || ['reports-hub', 'recommendations', 'simulator', 'risk-graph', 'decision-ledger', 'reconciliation'].includes(activeTab)) return 'reports';
    if (activeTab === 'company-policies' || ['governance', 'ai-governance', 'contracts-orders', 'operations', 'audit', 'data-quality', 'executions'].includes(activeTab)) return 'company-policies';
    return 'dashboard';
  })();

  // Effective sub-tab determination
  const currentSourcingTab: SourcingSubTab = ['components', 'rfqs', 'suppliers', 'scorecards'].includes(activeTab)
    ? (activeTab as SourcingSubTab)
    : sourcingSubTab;

  const currentNegotiationTab: NegotiationSubTab = ['negotiations', 'agent-activity'].includes(activeTab)
    ? (activeTab as NegotiationSubTab)
    : negotiationSubTab;

  const currentReportsTab: ReportsSubTab = ['reports-hub', 'recommendations', 'simulator', 'risk-graph', 'decision-ledger', 'reconciliation'].includes(activeTab)
    ? (activeTab as ReportsSubTab)
    : reportsSubTab;

  const currentCompanyTab: CompanySubTab = ['buyer-profile', 'governance', 'ai-governance', 'contracts-orders', 'operations', 'audit', 'data-quality', 'executions'].includes(activeTab)
    ? (activeTab as CompanySubTab)
    : companySubTab;

  // Tab Metadata for breadcrumbs
  const tabMetadata: Record<string, { category: string; title: string; subtitle: string }> = {
    // Workspaces
    'dashboard': { category: 'Executive Workspace', title: 'Executive Intelligence & Disruption Overview', subtitle: 'Live supply chain telemetry, autonomous MILP mitigations & commercial savings' },
    'sourcing': { category: 'Component Sourcing', title: 'Smartphone Hardware BOM & Directory', subtitle: 'SKU bills of materials, RFQ matrix, supplier directory & MCDA scorecards' },
    'negotiation': { category: 'AI Negotiation', title: 'Autonomous Negotiation Center', subtitle: 'Autonomous buyer-supplier negotiation sessions, price concessions & multi-turn transcripts' },
    'reports': { category: 'Intelligence Reports', title: 'Sourcing Recommendations & Disruption Simulator', subtitle: 'MILP solver recommendations, Monte Carlo simulations, risk graph & 4-way reconciliation' },
    'company-policies': { category: 'Company & Policies', title: 'Policy Engine & AI Fleet Governance', subtitle: 'Procurement policy guardrails, human approvals, contracts, audit logs & system health' },
    // Sourcing Sub-Tabs
    'components': { category: 'Component Sourcing', title: 'Component Sourcing Intelligence & Directory', subtitle: 'Discover, compare and evaluate smartphone hardware suppliers, deterministic landed costs & Top 3/5 recommendations' },
    'rfqs': { category: 'Component Sourcing', title: 'RFQ Matrix & Sourcing Benchmarks', subtitle: 'Competitive bid comparisons, volume pricing tiers, and vendor quotas' },
    'suppliers': { category: 'Component Sourcing', title: 'Supplier 360° Directory', subtitle: 'Enterprise vendor ledger, audited certifications, and contact directory' },
    'scorecards': { category: 'Component Sourcing', title: 'Supplier Scorecards & MCDA Weighting', subtitle: 'Multi-criteria decision analysis across quality, delivery, and compliance' },
    // Negotiation Sub-Tabs
    'negotiations': { category: 'AI Negotiation', title: 'Autonomous Negotiation Sessions', subtitle: 'AI negotiation transcripts, target concessions, and agreed terms' },
    'agent-activity': { category: 'AI Negotiation', title: 'Agent Swarm Telemetry & Traces', subtitle: 'Real-time event streams from sourcing, pricing & risk agents' },
    // Reports Sub-Tabs
    'reports-hub': { category: 'Intelligence Reports', title: 'Intelligence Reports & Decision Analytics', subtitle: 'Deterministic sourcing analysis, negotiation telemetry, supplier risk & spend analytics' },
    'recommendations': { category: 'Intelligence Reports', title: 'AI Recommendation Fleet', subtitle: 'Autonomous actions generated by OR-Tools solver awaiting approval' },
    'simulator': { category: 'Intelligence Reports', title: 'Monte Carlo & Scenario Simulator', subtitle: 'Real-time supply disruption injection and automated re-routing solver' },
    'risk-graph': { category: 'Intelligence Reports', title: 'Multi-Tier Risk Dependency Graph', subtitle: 'Graph neural network topology of geopolitical, shipping & tier-2 bottlenecks' },
    'decision-ledger': { category: 'Intelligence Reports', title: 'Autonomous Decision Ledger', subtitle: 'Cryptographically immutable record of autonomous optimization choices' },
    'reconciliation': { category: 'Intelligence Reports', title: '4-Way Financial Reconciliation', subtitle: 'Automated 4-way matching across PO, GRN, Inspection, and Supplier Invoice' },
    // Company & Policies Sub-Tabs
    'buyer-profile': { category: 'Company & Policies', title: 'Buyer Profile & Multi-Hub Delivery Locations', subtitle: 'MCA corporate registration, Indian registered office, and multi-hub inbound logistics facilities' },
    'governance': { category: 'Company & Policies', title: 'Policy Engine & Human Approvals', subtitle: 'Enterprise guardrails, spend limits, and multi-signature authorization' },
    'ai-governance': { category: 'Company & Policies', title: 'AI Fleet Governance & Safety', subtitle: 'Latency telemetry, hallucination detectors, and model validation' },
    'contracts-orders': { category: 'Company & Policies', title: 'Contracts, Purchase Orders & Consignments', subtitle: 'Enterprise commercial commitments and multi-modal shipment tracking' },
    'operations': { category: 'Company & Policies', title: 'System Operations & Telemetry', subtitle: 'Distributed tracing, service health, and database connection pool' },
    'audit': { category: 'Company & Policies', title: 'Cryptographic Audit Trail', subtitle: 'Immutable audit logs with hash verification for compliance and SOC2' },
    'data-quality': { category: 'Company & Policies', title: 'Master Data Quality & Integrity Engine', subtitle: 'Anomaly detection across ERP ingestion pipelines and schema constraints' },
    'executions': { category: 'Company & Policies', title: 'Execution Log & ERP Dispatch', subtitle: 'Live streaming dispatch logs into downstream SAP/Oracle/WMS' },
    // Seller Portal
    'seller-workspace': { category: 'Seller Operations', title: 'Supplier Catalog & Order Fulfillment', subtitle: 'Seller workspace for catalog items, incoming POs, and shipment manifests' },
  };

  const effectiveMetaKey = isSeller
    ? activeTab
    : activeWorkspace === 'sourcing'
    ? currentSourcingTab
    : activeWorkspace === 'negotiation'
    ? currentNegotiationTab
    : activeWorkspace === 'reports'
    ? currentReportsTab
    : activeWorkspace === 'company-policies'
    ? currentCompanyTab
    : activeTab;

  const currentMeta = tabMetadata[effectiveMetaKey] || tabMetadata[activeTab] || {
    category: 'Enterprise Intelligence',
    title: 'Workspace Overview',
    subtitle: 'Unified enterprise supply chain intelligence',
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-50 dark:bg-[#070b14] text-slate-900 dark:text-slate-100 transition-colors duration-200">
      {/* Persistent Left Sidebar */}
      <Sidebar
        activeTab={activeTab}
        setActiveTab={handleNavigate}
        pendingCount={pendingApprovals.length}
        activeRfqCount={4}
        activeNegCount={1}
        isMobileOpen={isMobileOpen}
        onCloseMobile={() => setIsMobileOpen(false)}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header
          onRefresh={loadAllData}
          isRefreshing={isRefreshing}
          onOpenCommandPalette={() => setIsCommandPaletteOpen(true)}
          onOpenCopilot={() => setIsCopilotOpen(true)}
          onOpenBulkOps={() => setIsBulkOpsOpen(true)}
          onOpenMobileMenu={() => setIsMobileOpen(true)}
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
          {/* =========================================================================
              SELLER WORKSPACE (Tenant Isolation)
              ========================================================================= */}
          {isSeller && (
            <>
              {activeTab === 'seller-workspace' && <SellerWorkspaceView />}
              {activeTab === 'rfqs' && (
                <RfqQuotesView
                  initialRfqId={activeRfqId}
                  onStartNegotiation={handleStartNegotiationFromQuote}
                  onEditQuote={handleEditQuote}
                />
              )}
              {activeTab === 'negotiations' && (
                <NegotiationCenterView initialQuotationId={activeQuotationId} />
              )}
              {activeTab === 'contracts-orders' && (
                <ContractsOrdersView orgId={activeOrgId} />
              )}
              {activeTab === 'scorecards' && (
                <SupplierScorecardView orgId={activeOrgId} />
              )}
            </>
          )}

          {/* =========================================================================
              BUYER OEM WORKSPACES (5 Primary Workspaces)
              ========================================================================= */}
          {!isSeller && (
            <>
              {/* WORKSPACE 1: Dashboard */}
              {activeWorkspace === 'dashboard' && (
                <DashboardView
                  recommendations={recommendations}
                  risks={risks}
                  suppliers={suppliers}
                  analytics={analytics}
                  onNavigate={handleNavigate}
                  onSelectRec={setSelectedRec}
                />
              )}

              {/* WORKSPACE 2: Component Sourcing */}
              {activeWorkspace === 'sourcing' && (
                <div>
                  {/* Sourcing Sub-Navigation Bar */}
                  <div className="mb-6 flex flex-wrap items-center justify-between gap-3 bg-white/70 dark:bg-slate-900/70 p-2 rounded-2xl border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-md shadow-sm">
                    <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar py-0.5">
                      {[
                        { id: 'components', label: 'Component Sourcing Intelligence', icon: Cpu, badge: 7 },
                        { id: 'rfqs', label: 'RFQ Matrix & Quotations', icon: FileText, badge: 4 },
                        { id: 'suppliers', label: 'Supplier 360° Directory', icon: Building2, badge: 58 },
                        { id: 'scorecards', label: 'Scorecards & MCDA Weights', icon: Sliders },
                      ].map((tab) => {
                        const Icon = tab.icon;
                        const isActive = currentSourcingTab === tab.id;
                        return (
                          <button
                            key={tab.id}
                            onClick={() => handleNavigate(tab.id as SourcingSubTab)}
                            className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold transition-all ${
                              isActive
                                ? 'bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border border-cyan-500/30 shadow-sm shadow-cyan-500/10'
                                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/60 border border-transparent'
                            }`}
                          >
                            <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-cyan-600 dark:text-cyan-400' : 'text-slate-400'}`} />
                            <span>{tab.label}</span>
                            {tab.badge !== undefined && (
                              <span className={`px-1.5 py-0.5 rounded-full text-[10px] font-bold ${
                                isActive ? 'bg-cyan-500 text-white dark:bg-cyan-400 dark:text-slate-950' : 'bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                              }`}>
                                {tab.badge}
                              </span>
                            )}
                          </button>
                        );
                      })}
                    </div>
                    <div className="hidden lg:flex items-center gap-2 text-[11px] font-mono text-slate-400 dark:text-slate-500 px-2">
                      <span>BOM Sourcing Engine</span>
                    </div>
                  </div>

                  {/* Sourcing Active Sub-Tab View */}
                  {currentSourcingTab === 'components' && (
                    <ComponentIntelligenceView onOpenRfq={handleOpenRfqFromComponent} />
                  )}
                  {currentSourcingTab === 'rfqs' && (
                    <RfqQuotesView
                      initialRfqId={activeRfqId}
                      onStartNegotiation={handleStartNegotiationFromQuote}
                      onEditQuote={handleEditQuote}
                    />
                  )}
                  {currentSourcingTab === 'suppliers' && (
                    <SuppliersView suppliers={suppliers} />
                  )}
                  {currentSourcingTab === 'scorecards' && (
                    <SupplierScorecardView orgId={activeOrgId} />
                  )}
                </div>
              )}

              {/* WORKSPACE 3: AI Negotiation */}
              {activeWorkspace === 'negotiation' && (
                <div>
                  {/* Negotiation Sub-Navigation Bar */}
                  <div className="mb-6 flex flex-wrap items-center justify-between gap-3 bg-white/70 dark:bg-slate-900/70 p-2 rounded-2xl border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-md shadow-sm">
                    <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar py-0.5">
                      {[
                        { id: 'negotiations', label: 'Autonomous Negotiation Center', icon: Bot, badge: 1 },
                        { id: 'agent-activity', label: 'Agent Swarm Telemetry & Traces', icon: Activity },
                      ].map((tab) => {
                        const Icon = tab.icon;
                        const isActive = currentNegotiationTab === tab.id;
                        return (
                          <button
                            key={tab.id}
                            onClick={() => handleNavigate(tab.id as NegotiationSubTab)}
                            className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold transition-all ${
                              isActive
                                ? 'bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border border-cyan-500/30 shadow-sm shadow-cyan-500/10'
                                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/60 border border-transparent'
                            }`}
                          >
                            <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-cyan-600 dark:text-cyan-400' : 'text-slate-400'}`} />
                            <span>{tab.label}</span>
                            {tab.badge !== undefined && (
                              <span className={`px-1.5 py-0.5 rounded-full text-[10px] font-bold ${
                                isActive ? 'bg-cyan-500 text-white dark:bg-cyan-400 dark:text-slate-950' : 'bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                              }`}>
                                {tab.badge}
                              </span>
                            )}
                          </button>
                        );
                      })}
                    </div>
                    <div className="hidden lg:flex items-center gap-2 text-[11px] font-mono text-slate-400 dark:text-slate-500 px-2">
                      <span>Autonomous Procurement Agent</span>
                    </div>
                  </div>

                  {/* Negotiation Active Sub-Tab View */}
                  {currentNegotiationTab === 'negotiations' && (
                    <NegotiationCenterView initialQuotationId={activeQuotationId} />
                  )}
                  {currentNegotiationTab === 'agent-activity' && (
                    <AgentActivityView />
                  )}
                </div>
              )}

              {/* WORKSPACE 4: Intelligence Reports */}
              {activeWorkspace === 'reports' && (
                <div>
                  {/* Reports Sub-Navigation Bar */}
                  <div className="mb-6 flex flex-wrap items-center justify-between gap-3 bg-white/70 dark:bg-slate-900/70 p-2 rounded-2xl border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-md shadow-sm">
                    <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar py-0.5">
                      {[
                        { id: 'reports-hub', label: 'Intelligence Reports & Analytics', icon: FileText },
                        {
                          id: 'recommendations',
                          label: 'AI Sourcing Recommendations',
                          icon: Sparkles,
                          badge: pendingApprovals.length > 0 ? pendingApprovals.length : undefined,
                        },
                        { id: 'simulator', label: 'Disruption & Scenario Simulator', icon: Sliders },
                        { id: 'risk-graph', label: 'Multi-Tier Risk Dependency Graph', icon: Share2 },
                        { id: 'decision-ledger', label: 'Autonomous Decision Ledger', icon: History },
                        { id: 'reconciliation', label: '4-Way Financial Matching', icon: Scale },
                      ].map((tab) => {
                        const Icon = tab.icon;
                        const isActive = currentReportsTab === tab.id;
                        return (
                          <button
                            key={tab.id}
                            onClick={() => handleNavigate(tab.id as ReportsSubTab)}
                            className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold transition-all ${
                              isActive
                                ? 'bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border border-cyan-500/30 shadow-sm shadow-cyan-500/10'
                                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/60 border border-transparent'
                            }`}
                          >
                            <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-cyan-600 dark:text-cyan-400' : 'text-slate-400'}`} />
                            <span>{tab.label}</span>
                            {tab.badge !== undefined && (
                              <span className="px-1.5 py-0.5 rounded-full text-[10px] font-bold bg-amber-500 text-white animate-pulse">
                                {tab.badge}
                              </span>
                            )}
                          </button>
                        );
                      })}
                    </div>
                    <div className="hidden lg:flex items-center gap-2 text-[11px] font-mono text-slate-400 dark:text-slate-500 px-2">
                      <span>MILP Solver & Risk Analytics</span>
                    </div>
                  </div>

                  {/* Reports Active Sub-Tab View */}
                  {currentReportsTab === 'reports-hub' && (
                    <IntelligenceReportsView />
                  )}
                  {currentReportsTab === 'recommendations' && (
                    <RecommendationsView
                      recommendations={recommendations}
                      selectedRec={selectedRec}
                      onSelectRec={setSelectedRec}
                      onRefresh={loadAllData}
                      onExecute={handleExecute}
                    />
                  )}
                  {currentReportsTab === 'simulator' && (
                    <SimulatorView
                      suppliers={suppliers}
                      onRecommendationGenerated={handleRecommendationGenerated}
                    />
                  )}
                  {currentReportsTab === 'risk-graph' && (
                    <RiskGraphView />
                  )}
                  {currentReportsTab === 'decision-ledger' && (
                    <DecisionLedgerView />
                  )}
                  {currentReportsTab === 'reconciliation' && (
                    <FinancialReconciliationView />
                  )}
                </div>
              )}

              {/* WORKSPACE 5: Company & Policies */}
              {activeWorkspace === 'company-policies' && (
                <div>
                  {/* Company & Policies Sub-Navigation Bar */}
                  <div className="mb-6 flex flex-wrap items-center justify-between gap-3 bg-white/70 dark:bg-slate-900/70 p-2 rounded-2xl border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-md shadow-sm">
                    <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar py-0.5">
                      {[
                        { id: 'buyer-profile', label: 'Buyer Profile & Delivery Hubs', icon: Building2 },
                        {
                          id: 'governance',
                          label: 'Policy Engine & Approvals',
                          icon: ShieldCheck,
                          badge: pendingApprovals.length > 0 ? pendingApprovals.length : undefined,
                        },
                        { id: 'ai-governance', label: 'AI Fleet Governance & Safety', icon: Bot },
                        { id: 'contracts-orders', label: 'Contracts, POs & Consignments', icon: FileCheck, badge: 5 },
                        { id: 'operations', label: 'System Operations & Telemetry', icon: Terminal },
                        { id: 'audit', label: 'Cryptographic Audit Trail', icon: Lock },
                        { id: 'data-quality', label: 'Master Data Quality', icon: Database },
                        { id: 'executions', label: 'ERP Dispatch Logs', icon: Zap },
                      ].map((tab) => {
                        const Icon = tab.icon;
                        const isActive = currentCompanyTab === tab.id;
                        return (
                          <button
                            key={tab.id}
                            onClick={() => handleNavigate(tab.id as CompanySubTab)}
                            className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold transition-all ${
                              isActive
                                ? 'bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border border-cyan-500/30 shadow-sm shadow-cyan-500/10'
                                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/60 border border-transparent'
                            }`}
                          >
                            <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-cyan-600 dark:text-cyan-400' : 'text-slate-400'}`} />
                            <span>{tab.label}</span>
                            {tab.badge !== undefined && (
                              <span className="px-1.5 py-0.5 rounded-full text-[10px] font-bold bg-amber-500 text-white animate-pulse">
                                {tab.badge}
                              </span>
                            )}
                          </button>
                        );
                      })}
                    </div>
                    <div className="hidden lg:flex items-center gap-2 text-[11px] font-mono text-slate-400 dark:text-slate-500 px-2">
                      <span>Enterprise Guardrails</span>
                    </div>
                  </div>

                  {/* Company & Policies Active Sub-Tab View */}
                  {currentCompanyTab === 'buyer-profile' && (
                    <BuyerProfileSettingsView />
                  )}
                  {currentCompanyTab === 'governance' && (
                    <GovernanceView
                      policies={policies}
                      pendingRecommendations={pendingApprovals}
                      onRefresh={loadAllData}
                    />
                  )}
                  {currentCompanyTab === 'ai-governance' && (
                    <AiGovernanceView />
                  )}
                  {currentCompanyTab === 'contracts-orders' && (
                    <ContractsOrdersView orgId={activeOrgId} />
                  )}
                  {currentCompanyTab === 'operations' && (
                    <OperationsCenterView />
                  )}
                  {currentCompanyTab === 'audit' && (
                    <AuditView recommendations={recommendations} />
                  )}
                  {currentCompanyTab === 'data-quality' && (
                    <DataQualityView />
                  )}
                  {currentCompanyTab === 'executions' && (
                    <ExecutionsView />
                  )}
                </div>
              )}
            </>
          )}
        </main>
      </div>

      {/* Global Command Palette (Ctrl+K) */}
      <CommandPalette
        isOpen={isCommandPaletteOpen}
        onClose={() => setIsCommandPaletteOpen(false)}
        onNavigate={handleNavigate}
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
