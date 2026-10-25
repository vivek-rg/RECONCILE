import React, { useState, useEffect, useMemo } from 'react';
import {
  Building2,
  MapPin,
  Bot,
  Award,
  Users,
  IndianRupee,
  FileCheck2,
  History,
  CheckCircle2,
  AlertTriangle,
  Plus,
  Trash2,
  Edit2,
  RefreshCw,
  Sliders,
  ShieldCheck,
  Check,
  X,
  Info,
  Truck,
  Search,
  Filter,
  Download,
} from 'lucide-react';
import { api } from '../api/client';

export type ControlCenterSection =
  | 'company-profile'
  | 'locations-logistics'
  | 'procurement-rules'
  | 'ai-agent-authority'
  | 'quality-compliance'
  | 'supplier-management'
  | 'finance-terms'
  | 'approvals-governance'
  | 'audit-history';

interface CompanyControlCenterViewProps {
  initialSection?: ControlCenterSection;
  onRefreshGlobalData?: () => void;
}

export const CompanyControlCenterView: React.FC<CompanyControlCenterViewProps> = ({
  initialSection = 'company-profile',
  onRefreshGlobalData,
}) => {
  const [activeSection, setActiveSection] = useState<ControlCenterSection>(initialSection);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [toastMessage, setToastMessage] = useState<{ type: 'success' | 'error' | 'info'; text: string } | null>(null);

  // Summary State
  const [summary, setSummary] = useState<any>(null);

  // 1. Company Profile State
  const [profile, setProfile] = useState<any>({
    legal_name: '',
    display_name: '',
    cin: '',
    gstin: '',
    pan: '',
    dpiit_recognition_number: '',
    website: '',
    year_established: 2018,
    primary_contact: {
      name: '',
      role: '',
      email: '',
      phone: '',
    },
    registered_office: {
      address_line1: '',
      address_line2: '',
      city: '',
      state: 'Karnataka',
      pin_code: '',
      country: 'India',
    },
  });

  // 2. Locations & Logistics State
  const [locationsData, setLocationsData] = useState<any>({
    destinations: [],
    active_default: null,
    logistics_preferences: {
      default_freight_mode: 'road_express',
      receiving_buffer_days: 1,
      business_days_only: true,
      transit_insurance_mandatory: true,
      max_tolerable_lead_time_days: 21,
    },
  });
  const [indianStates, setIndianStates] = useState<any[]>([]);
  const [isLocationModalOpen, setIsLocationModalOpen] = useState(false);
  const [editingLocation, setEditingLocation] = useState<any | null>(null);
  const [newLocationForm, setNewLocationForm] = useState({
    name: '',
    type: 'assembly_plant',
    street_address: '',
    city: '',
    state: 'Karnataka',
    pin_code: '',
    contact_name: '',
    contact_phone: '',
    contact_email: '',
    receiving_hours: 'Mon-Sat 08:00 - 18:00 IST',
    handling_constraints: 'Overhead gantry crane 10T. ESD protected bays.',
    is_default: false,
  });

  // Interactive Logistics Estimator State
  const [estimatorOrigin, setEstimatorOrigin] = useState('Chennai, Tamil Nadu');
  const [estimatorDestId, setEstimatorDestId] = useState('');
  const [estimatorMode, setEstimatorMode] = useState('road_express');
  const [estimatorQuantity, setEstimatorQuantity] = useState(10000);
  const [estimatorResult, setEstimatorResult] = useState<any | null>(null);
  const [estimating, setEstimating] = useState(false);

  // 3. Procurement Rules State
  const [procurementRules, setProcurementRules] = useState<any>({
    policy_name: 'SmartDevice High-Volume Hardware Procurement Policy',
    policy_version: 'v2.4-strict',
    single_source_spend_cap_pct: 35.0,
    po_approval_threshold_inr: 1000000.0,
    price_variance_escalation_pct: 5.0,
    min_qualified_suppliers_per_category: 2,
    lead_time_buffer_days: 7,
    require_bis_certification: true,
    require_rohs_compliance: true,
    require_ppap_level_3: true,
    require_dual_sourcing_above_inr: 5000000.0,
    dual_sourcing_primary_ratio: 0.7,
    dual_sourcing_secondary_ratio: 0.3,
  });

  // Rule Simulation State
  const [simPoAmount, setSimPoAmount] = useState<number>(3500000);
  const [simConcentration, setSimConcentration] = useState<number>(42);
  const [simPriceVariance, setSimPriceVariance] = useState<number>(6.5);
  const [simHasBis, setSimHasBis] = useState<boolean>(true);
  const [simResult, setSimResult] = useState<any | null>(null);
  const [simulating, setSimulating] = useState(false);

  // 4. AI Agent Authority State
  const [agentAuthority, setAgentAuthority] = useState<any>({
    authority_level: 'autonomous_within_limits',
    autonomous_spend_cap_inr: 1500000.0,
    autonomous_price_concession_pct_cap: 4.5,
    prohibited_terms: [
      '100% advance payment prior to dispatch',
      'Unverified supplier-arranged air cargo',
      'Non-standard 30-day warranty without replacement clause',
      'Foreign currency settlement without hedging approval',
    ],
    require_human_counteroffer_approval: false,
    require_human_award_signoff: true,
    agent_confidence_threshold_pct: 92.0,
  });
  const [newProhibitedTerm, setNewProhibitedTerm] = useState('');

  // 5. Quality & Compliance State
  const [qualityCompliance, setQualityCompliance] = useState<any>({
    max_defect_rate_ppm: 150.0,
    min_otif_delivery_pct: 95.0,
    min_vendor_quality_rating: 85.0,
    mandatory_certifications: ['ISO 9001', 'ISO 14001', 'BIS CRS', 'RoHS'],
    ppap_minimum_level: 'Level 3',
    batch_sampling_inspection_required: true,
    reject_disposition_penalty_clause: true,
  });

  // 6. Supplier Management State
  const [supplierManagement, setSupplierManagement] = useState<any>({
    policy: {
      max_supplier_spend_concentration_pct: 35.0,
      min_alternative_suppliers_per_category: 2,
      supplier_risk_tolerance: 'low',
      require_supplier_audit_within_months: 12,
    },
    suppliers: [],
    preferred_count: 0,
    blocked_count: 0,
    total_suppliers: 0,
  });
  const [supplierSearchQuery, setSupplierSearchQuery] = useState('');
  const [supplierCategoryFilter, setSupplierCategoryFilter] = useState('ALL');

  // 7. Finance & Commercial Terms State
  const [financeCommercial, setFinanceCommercial] = useState<any>({
    default_currency: 'INR',
    standard_tax_rate_gst_pct: 18.0,
    freight_allocation_policy: 'buyer_arranged',
    permitted_payment_terms: [
      'Net 30',
      'Net 45',
      'Net 60',
      'Net 90',
      'Letter of Credit (LC)',
      'Advance 15% + Net 30',
    ],
    default_payment_term: 'Net 45',
    approval_spend_tiers: {
      tier1_max_inr: 500000.0,
      tier1_role: 'Procurement Manager',
      tier2_max_inr: 2500000.0,
      tier2_role: 'Head of Sourcing / Director',
      tier3_role: 'VP Supply Chain / Chief Financial Officer (CFO)',
    },
    fiscal_year_start: 'April',
    fiscal_year_end: 'March',
    quarterly_budget_inr: 250000000.0,
  });

  // 8. Approvals & Governance State
  const [approvalRequests, setApprovalRequests] = useState<any[]>([]);
  const [approvalFilterStatus, setApprovalFilterStatus] = useState<'all' | 'pending' | 'approved' | 'rejected'>('all');
  const [selectedApprovalForAction, setSelectedApprovalForAction] = useState<any | null>(null);
  const [approvalActionType, setApprovalActionType] = useState<'approve' | 'reject'>('approve');
  const [approvalCommentInput, setApprovalCommentInput] = useState('');

  // 9. Audit History State
  const [auditEvents, setAuditEvents] = useState<any[]>([]);
  const [auditEntityFilter, setAuditEntityFilter] = useState<string>('ALL');
  const [selectedAuditEventDetail, setSelectedAuditEventDetail] = useState<any | null>(null);

  const showToast = (type: 'success' | 'error' | 'info', text: string) => {
    setToastMessage({ type, text });
    setTimeout(() => setToastMessage(null), 4000);
  };

  // Load all data
  const loadControlCenterData = async () => {
    setLoading(true);
    try {
      const [
        summaryRes,
        profileRes,
        locationsRes,
        procurementRes,
        agentRes,
        qualityRes,
        supplierRes,
        financeRes,
        approvalsRes,
        auditRes,
        statesRes,
      ] = await Promise.all([
        api.getControlCenterSummary().catch(() => null),
        api.getCompanyProfile().catch(() => null),
        api.getControlCenterLocations().catch(() => null),
        api.getProcurementRules().catch(() => null),
        api.getAgentAuthority().catch(() => null),
        api.getQualityCompliance().catch(() => null),
        api.getSupplierManagement().catch(() => null),
        api.getFinanceCommercial().catch(() => null),
        api.getApprovalRequests().catch(() => ({ requests: [] })),
        api.getAuditHistory(100).catch(() => ({ events: [] })),
        api.getIndianStates().catch(() => ({ states: [] })),
      ]);

      if (summaryRes) setSummary(summaryRes);
      if (profileRes?.profile) setProfile(profileRes.profile);
      if (locationsRes) {
        setLocationsData(locationsRes);
        if (locationsRes.active_default) {
          setEstimatorDestId(locationsRes.active_default.id);
        } else if (locationsRes.destinations?.length > 0) {
          setEstimatorDestId(locationsRes.destinations[0].id);
        }
      }
      if (procurementRes?.rules) setProcurementRules(procurementRes.rules);
      if (agentRes?.agent_authority) setAgentAuthority(agentRes.agent_authority);
      if (qualityRes?.quality_compliance) setQualityCompliance(qualityRes.quality_compliance);
      if (supplierRes) setSupplierManagement(supplierRes);
      if (financeRes?.finance_commercial) setFinanceCommercial(financeRes.finance_commercial);
      if (approvalsRes?.requests) setApprovalRequests(approvalsRes.requests);
      if (auditRes?.events) setAuditEvents(auditRes.events);
      if (statesRes?.states) setIndianStates(statesRes.states);
    } catch (err: any) {
      showToast('error', `Failed to load control center data: ${err.message || 'Unknown error'}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadControlCenterData();
  }, []);

  useEffect(() => {
    if (initialSection) {
      setActiveSection(initialSection);
    }
  }, [initialSection]);

  // Format currency in Indian Lakhs / Crores
  const formatINR = (val: number | string | undefined | null) => {
    const num = Number(val) || 0;
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0,
    }).format(num);
  };

  // Section 1: Save Company Profile
  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await api.updateCompanyProfile(profile);
      showToast('success', res.message || 'Company profile updated and cryptographically audited.');
      setProfile(res.profile);
      loadControlCenterData();
      if (onRefreshGlobalData) onRefreshGlobalData();
    } catch (err: any) {
      showToast('error', `Save failed: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  // Section 2: Locations & Logistics Handlers
  const handleSaveLocation = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (editingLocation) {
        await api.updateControlCenterLocation(editingLocation.id, newLocationForm);
        showToast('success', `Delivery hub '${newLocationForm.name}' updated successfully.`);
      } else {
        await api.addControlCenterLocation(newLocationForm);
        showToast('success', `Delivery hub '${newLocationForm.name}' added successfully.`);
      }
      setIsLocationModalOpen(false);
      setEditingLocation(null);
      const locRes = await api.getControlCenterLocations();
      setLocationsData(locRes);
      if (onRefreshGlobalData) onRefreshGlobalData();
    } catch (err: any) {
      showToast('error', `Hub operation failed: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleSetDefaultLocation = async (destId: string, name: string) => {
    try {
      const res = await api.setDefaultControlCenterLocation(destId);
      showToast('success', res.message || `'${name}' is now the primary delivery destination.`);
      const locRes = await api.getControlCenterLocations();
      setLocationsData(locRes);
      if (onRefreshGlobalData) onRefreshGlobalData();
    } catch (err: any) {
      showToast('error', `Failed to set default hub: ${err.message}`);
    }
  };

  const handleDeleteLocation = async (destId: string, name: string) => {
    if (!window.confirm(`Are you sure you want to delete delivery hub '${name}'?`)) return;
    try {
      await api.deleteControlCenterLocation(destId);
      showToast('success', `Delivery hub '${name}' removed.`);
      const locRes = await api.getControlCenterLocations();
      setLocationsData(locRes);
      if (onRefreshGlobalData) onRefreshGlobalData();
    } catch (err: any) {
      showToast('error', `Failed to delete hub: ${err.message}`);
    }
  };

  const handleSaveLogisticsPrefs = async () => {
    setSaving(true);
    try {
      const res = await api.updateControlCenterLogistics(locationsData.logistics_preferences);
      showToast('success', res.message || 'Logistics preferences saved.');
      loadControlCenterData();
    } catch (err: any) {
      showToast('error', `Failed to save preferences: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleRunEstimator = async () => {
    if (!estimatorDestId) {
      showToast('info', 'Please select a destination delivery hub.');
      return;
    }
    setEstimating(true);
    try {
      const res = await api.estimateControlCenterLogistics({
        origin: estimatorOrigin,
        destination_id: estimatorDestId,
        transport_mode: estimatorMode,
        quantity: Number(estimatorQuantity),
      });
      setEstimatorResult(res.estimate);
    } catch (err: any) {
      showToast('error', `Estimation failed: ${err.message}`);
    } finally {
      setEstimating(false);
    }
  };

  // Section 3: Procurement Rules Handlers
  const handleSaveProcurementRules = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await api.updateProcurementRules(procurementRules);
      showToast('success', `Procurement rules updated to policy version ${res.policy_version}.`);
      setProcurementRules(res.rules);
      loadControlCenterData();
      if (onRefreshGlobalData) onRefreshGlobalData();
    } catch (err: any) {
      showToast('error', `Failed to update rules: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleRunRuleSimulation = async () => {
    setSimulating(true);
    try {
      const res = await api.simulateProcurementRule({
        purchase_order_amount_inr: Number(simPoAmount),
        supplier_concentration_pct: Number(simConcentration),
        price_variance_pct: Number(simPriceVariance),
        has_bis_certification: Boolean(simHasBis),
      });
      setSimResult(res.simulation);
    } catch (err: any) {
      showToast('error', `Simulation failed: ${err.message}`);
    } finally {
      setSimulating(false);
    }
  };

  // Section 4: AI Agent Authority Handlers
  const handleSaveAgentAuthority = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await api.updateAgentAuthority(agentAuthority);
      showToast('success', res.message || 'AI agent authority guardrails updated.');
      setAgentAuthority(res.agent_authority);
      loadControlCenterData();
      if (onRefreshGlobalData) onRefreshGlobalData();
    } catch (err: any) {
      showToast('error', `Failed to save agent authority: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleAddProhibitedTerm = () => {
    if (!newProhibitedTerm.trim()) return;
    setAgentAuthority({
      ...agentAuthority,
      prohibited_terms: [...agentAuthority.prohibited_terms, newProhibitedTerm.trim()],
    });
    setNewProhibitedTerm('');
  };

  const handleRemoveProhibitedTerm = (termToRemove: string) => {
    setAgentAuthority({
      ...agentAuthority,
      prohibited_terms: agentAuthority.prohibited_terms.filter((t: string) => t !== termToRemove),
    });
  };

  // Section 5: Quality & Compliance Handlers
  const handleSaveQualityCompliance = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await api.updateQualityCompliance(qualityCompliance);
      showToast('success', res.message || 'Quality & compliance policy updated.');
      setQualityCompliance(res.quality_compliance);
      loadControlCenterData();
      if (onRefreshGlobalData) onRefreshGlobalData();
    } catch (err: any) {
      showToast('error', `Failed to update quality policy: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  // Section 6: Supplier Management Handlers
  const handleSetSupplierStatus = async (supplierId: string, status: string, supplierName: string) => {
    try {
      const res = await api.setSupplierControlStatus(supplierId, {
        status,
        notes: `Updated by Procurement Executive from Control Center`,
      });
      showToast('success', res.message || `Supplier '${supplierName}' marked as ${status}.`);
      const suppRes = await api.getSupplierManagement();
      setSupplierManagement(suppRes);
      loadControlCenterData();
    } catch (err: any) {
      showToast('error', `Failed to change status: ${err.message}`);
    }
  };

  // Section 7: Finance & Commercial Terms Handlers
  const handleSaveFinanceCommercial = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await api.updateFinanceCommercial(financeCommercial);
      showToast('success', res.message || 'Finance and commercial terms updated.');
      setFinanceCommercial(res.finance_commercial);
      loadControlCenterData();
      if (onRefreshGlobalData) onRefreshGlobalData();
    } catch (err: any) {
      showToast('error', `Failed to update finance terms: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  // Section 8: Approvals & Governance Handlers
  const handleTakeApprovalAction = async () => {
    if (!selectedApprovalForAction) return;
    setSaving(true);
    try {
      const res = await api.takeApprovalAction(selectedApprovalForAction.id, {
        action: approvalActionType,
        comments: approvalCommentInput || `Actioned by Corporate Procurement Director`,
      });
      showToast('success', res.message || `Approval request ${approvalActionType}ed.`);
      setSelectedApprovalForAction(null);
      setApprovalCommentInput('');
      const appRes = await api.getApprovalRequests();
      setApprovalRequests(appRes.requests || []);
      loadControlCenterData();
      if (onRefreshGlobalData) onRefreshGlobalData();
    } catch (err: any) {
      showToast('error', `Approval action failed: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  // Filtered Suppliers
  const filteredSuppliers = useMemo(() => {
    const list = supplierManagement.suppliers || [];
    return list.filter((s: any) => {
      const matchesSearch =
        s.name?.toLowerCase().includes(supplierSearchQuery.toLowerCase()) ||
        s.category?.toLowerCase().includes(supplierSearchQuery.toLowerCase()) ||
        s.city?.toLowerCase().includes(supplierSearchQuery.toLowerCase());
      const matchesCategory =
        supplierCategoryFilter === 'ALL' || s.category === supplierCategoryFilter;
      return matchesSearch && matchesCategory;
    });
  }, [supplierManagement.suppliers, supplierSearchQuery, supplierCategoryFilter]);

  // Unique categories for supplier filter
  const supplierCategories = useMemo(() => {
    const set = new Set<string>();
    (supplierManagement.suppliers || []).forEach((s: any) => {
      if (s.category) set.add(s.category);
    });
    return Array.from(set);
  }, [supplierManagement.suppliers]);

  // Filtered Approvals
  const filteredApprovals = useMemo(() => {
    if (approvalFilterStatus === 'all') return approvalRequests;
    return approvalRequests.filter((r) => r.status === approvalFilterStatus);
  }, [approvalRequests, approvalFilterStatus]);

  // Filtered Audits
  const filteredAudits = useMemo(() => {
    if (auditEntityFilter === 'ALL') return auditEvents;
    return auditEvents.filter((ev) => ev.entity_type === auditEntityFilter);
  }, [auditEvents, auditEntityFilter]);

  // Export Audit CSV
  const handleExportAuditCsv = () => {
    if (!auditEvents.length) return;
    const headers = ['Timestamp', 'Action', 'Entity Type', 'Entity ID', 'Actor Email', 'Reason'];
    const rows = auditEvents.map((ev) => [
      ev.created_at,
      ev.action,
      ev.entity_type,
      ev.entity_id || '',
      ev.user_email || '',
      `"${(ev.reason || '').replace(/"/g, '""')}"`,
    ]);
    const csvContent =
      'data:text/csv;charset=utf-8,' +
      [headers.join(','), ...rows.map((e) => e.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `reconcile_audit_trail_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const navSections = [
    { id: 'company-profile', label: 'Company Profile', icon: Building2, count: null },
    { id: 'locations-logistics', label: 'Locations & Logistics', icon: MapPin, count: locationsData.destinations?.length || 0 },
    { id: 'procurement-rules', label: 'Procurement Rules', icon: Sliders, count: null },
    { id: 'ai-agent-authority', label: 'AI Agent Authority', icon: Bot, count: null },
    { id: 'quality-compliance', label: 'Quality & Compliance', icon: Award, count: null },
    { id: 'supplier-management', label: 'Supplier Management', icon: Users, count: supplierManagement.total_suppliers || 0 },
    { id: 'finance-terms', label: 'Finance & Terms', icon: IndianRupee, count: null },
    {
      id: 'approvals-governance',
      label: 'Approvals & Governance',
      icon: FileCheck2,
      count: approvalRequests.filter((r) => r.status === 'pending').length,
      alert: approvalRequests.some((r) => r.status === 'pending'),
    },
    { id: 'audit-history', label: 'Audit History', icon: History, count: auditEvents.length },
  ];

  return (
    <div className="space-y-6 pb-20">
      {/* Toast Notification */}
      {toastMessage && (
        <div
          className={`fixed top-4 right-4 z-50 flex items-center gap-3 px-5 py-3 rounded-2xl shadow-xl border backdrop-blur-md transition-all ${
            toastMessage.type === 'success'
              ? 'bg-emerald-50/95 border-emerald-200 text-emerald-800'
              : toastMessage.type === 'error'
              ? 'bg-rose-50/95 border-rose-200 text-rose-800'
              : 'bg-blue-50/95 border-blue-200 text-blue-800'
          }`}
        >
          {toastMessage.type === 'success' ? (
            <CheckCircle2 className="w-5 h-5 text-emerald-600" />
          ) : toastMessage.type === 'error' ? (
            <AlertTriangle className="w-5 h-5 text-rose-600" />
          ) : (
            <Info className="w-5 h-5 text-blue-600" />
          )}
          <span className="text-xs font-semibold">{toastMessage.text}</span>
          <button
            onClick={() => setToastMessage(null)}
            className="ml-2 text-slate-400 hover:text-slate-600 text-sm font-bold"
          >
            ×
          </button>
        </div>
      )}

      {/* TOP HEADER: Apple-Inspired Executive Control Center Header */}
      <div className="relative overflow-hidden rounded-3xl bg-white border border-slate-200/80 shadow-sm p-6 lg:p-8">
        <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200/60 shadow-xs">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                Verified Enterprise OEM
              </span>
              <span className="inline-flex items-center px-3 py-1 rounded-full text-[11px] font-semibold bg-blue-50 text-blue-700 border border-blue-200/60">
                PMP & PLI Domestic Smartphone Manufacturing
              </span>
              <span className="text-[11px] font-mono text-slate-500 bg-slate-100 px-2.5 py-1 rounded-md border border-slate-200">
                CIN: {profile.cin || 'L32204KA2018PLC114820'}
              </span>
            </div>
            <h1 className="text-2xl lg:text-3xl font-extrabold tracking-tight text-slate-900">
              {profile.legal_name || 'Apex Mobile Devices India Private Limited'}
            </h1>
            <p className="text-xs lg:text-sm text-slate-500 max-w-3xl leading-relaxed">
              Enterprise Control Center governing corporate registration, multi-hub Indian receiving logistics,
              procurement spend thresholds, autonomous AI negotiation boundaries, and cryptographic compliance audit trails.
            </p>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <button
              onClick={loadControlCenterData}
              disabled={loading}
              className="flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold transition-all shadow-xs"
            >
              <RefreshCw className={`w-3.5 h-3.5 text-slate-500 ${loading ? 'animate-spin' : ''}`} />
              <span>Refresh Control State</span>
            </button>
            <div className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-900 text-white text-xs font-semibold shadow-xs">
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              <span>Guardrails Enforced</span>
            </div>
          </div>
        </div>

        {/* Live Executive Metric Badges */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mt-6 pt-6 border-t border-slate-100">
          <div className="bg-slate-50/80 rounded-2xl p-3 border border-slate-100">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Default Delivery Hub</div>
            <div className="text-sm font-bold text-slate-900 truncate mt-1">
              {locationsData.active_default?.city || 'Bengaluru'}, {locationsData.active_default?.state || 'Karnataka'}
            </div>
            <div className="text-[10px] text-slate-500 truncate">
              PIN {locationsData.active_default?.pin_code || '562110'}
            </div>
          </div>

          <div className="bg-slate-50/80 rounded-2xl p-3 border border-slate-100">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Active Delivery Hubs</div>
            <div className="text-sm font-bold text-slate-900 mt-1">
              {summary?.total_locations ?? locationsData.destinations?.length ?? 4} Certified Hubs
            </div>
            <div className="text-[10px] text-emerald-600 font-medium">Pan-India Network</div>
          </div>

          <div className="bg-slate-50/80 rounded-2xl p-3 border border-slate-100">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Procurement Policy</div>
            <div className="text-sm font-bold text-slate-900 mt-1">
              {procurementRules.policy_version || 'v2.4-strict'}
            </div>
            <div className="text-[10px] text-slate-500">
              PO Limit: {formatINR(procurementRules.po_approval_threshold_inr)}
            </div>
          </div>

          <div className="bg-slate-50/80 rounded-2xl p-3 border border-slate-100">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">AI Agent Mode</div>
            <div className="text-sm font-bold text-indigo-600 mt-1 truncate capitalize">
              {(agentAuthority.authority_level || 'autonomous_within_limits').replace(/_/g, ' ')}
            </div>
            <div className="text-[10px] text-slate-500">
              Cap: {formatINR(agentAuthority.autonomous_spend_cap_inr)}
            </div>
          </div>

          <div className="bg-slate-50/80 rounded-2xl p-3 border border-slate-100">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Pending Approvals</div>
            <div className="flex items-center gap-2 mt-1">
              <span className="text-sm font-bold text-amber-600">
                {summary?.pending_approvals ?? approvalRequests.filter((r) => r.status === 'pending').length} Actions
              </span>
              {approvalRequests.some((r) => r.status === 'pending') && (
                <span className="w-2 h-2 rounded-full bg-amber-500 animate-ping" />
              )}
            </div>
            <div className="text-[10px] text-slate-500">Dual-signoff active</div>
          </div>
        </div>
      </div>

      {/* APPLE-INSPIRED SECTION NAVIGATION SEGMENTED PILL BAR */}
      <div className="bg-white/80 p-2 rounded-2xl border border-slate-200/80 shadow-xs backdrop-blur-md sticky top-2 z-40">
        <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar py-0.5">
          {navSections.map((sec) => {
            const Icon = sec.icon;
            const isActive = activeSection === sec.id;
            return (
              <button
                key={sec.id}
                onClick={() => setActiveSection(sec.id as ControlCenterSection)}
                className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-all duration-150 ${
                  isActive
                    ? 'bg-slate-900 text-white shadow-sm shadow-slate-900/10'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100/80'
                }`}
              >
                <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-cyan-400' : 'text-slate-400'}`} />
                <span>{sec.label}</span>
                {sec.count !== null && sec.count > 0 && (
                  <span
                    className={`px-1.5 py-0.5 rounded-full text-[10px] font-bold ${
                      isActive
                        ? 'bg-white/20 text-white'
                        : sec.alert
                        ? 'bg-amber-100 text-amber-800'
                        : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    {sec.count}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* ---------------- 1. COMPANY PROFILE SECTION ---------------- */}
      {activeSection === 'company-profile' && (
        <form onSubmit={handleSaveProfile} className="space-y-6">
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Corporate Entity & Government Registrations</h2>
                <p className="text-xs text-slate-500">Statutory Indian corporate identification, GSTIN, PAN, and DPIIT information.</p>
              </div>
              <button
                type="submit"
                disabled={saving}
                className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition-all shadow-xs"
              >
                <Check className="w-3.5 h-3.5 text-emerald-400" />
                <span>{saving ? 'Persisting...' : 'Save Company Profile'}</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Corporate Legal Name (MCA)</label>
                <input
                  type="text"
                  value={profile.legal_name || ''}
                  onChange={(e) => setProfile({ ...profile, legal_name: e.target.value })}
                  required
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Display / Brand Name</label>
                <input
                  type="text"
                  value={profile.display_name || ''}
                  onChange={(e) => setProfile({ ...profile, display_name: e.target.value })}
                  required
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Corporate Identity Number (CIN)</label>
                <input
                  type="text"
                  value={profile.cin || ''}
                  onChange={(e) => setProfile({ ...profile, cin: e.target.value })}
                  placeholder="L32204KA2018PLC114820"
                  required
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-mono focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">GSTIN (Goods & Services Tax ID)</label>
                <input
                  type="text"
                  value={profile.gstin || ''}
                  onChange={(e) => setProfile({ ...profile, gstin: e.target.value.toUpperCase() })}
                  placeholder="29AABCA1234F1Z5"
                  required
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-mono focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Income Tax PAN</label>
                <input
                  type="text"
                  value={profile.pan || ''}
                  onChange={(e) => setProfile({ ...profile, pan: e.target.value.toUpperCase() })}
                  placeholder="AABCA1234F"
                  required
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-mono focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">DPIIT / Startup India Number</label>
                <input
                  type="text"
                  value={profile.dpiit_recognition_number || ''}
                  onChange={(e) => setProfile({ ...profile, dpiit_recognition_number: e.target.value })}
                  placeholder="DIPP89240"
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-mono focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Official Website</label>
                <input
                  type="url"
                  value={profile.website || ''}
                  onChange={(e) => setProfile({ ...profile, website: e.target.value })}
                  placeholder="https://apexdevices.in"
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Year Established</label>
                <input
                  type="number"
                  value={profile.year_established || 2018}
                  onChange={(e) => setProfile({ ...profile, year_established: Number(e.target.value) })}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                />
              </div>
            </div>

            {/* Registered Office Address */}
            <div className="pt-6 border-t border-slate-100">
              <h3 className="text-sm font-bold text-slate-900 mb-1">Registered Office Address (India)</h3>
              <p className="text-xs text-slate-500 mb-4">Official domicile address recognized by Ministry of Corporate Affairs (MCA).</p>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                <div className="md:col-span-2">
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Address Line 1</label>
                  <input
                    type="text"
                    value={profile.registered_office?.address_line1 || ''}
                    onChange={(e) =>
                      setProfile({
                        ...profile,
                        registered_office: { ...profile.registered_office, address_line1: e.target.value },
                      })
                    }
                    placeholder="Tower B, Prestige Tech Park, Marathahalli-Sarjapur Outer Ring Road"
                    required
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Address Line 2 (Optional)</label>
                  <input
                    type="text"
                    value={profile.registered_office?.address_line2 || ''}
                    onChange={(e) =>
                      setProfile({
                        ...profile,
                        registered_office: { ...profile.registered_office, address_line2: e.target.value },
                      })
                    }
                    placeholder="Suite 401, 4th Floor"
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">State / Union Territory</label>
                  <select
                    value={profile.registered_office?.state || 'Karnataka'}
                    onChange={(e) =>
                      setProfile({
                        ...profile,
                        registered_office: { ...profile.registered_office, state: e.target.value },
                      })
                    }
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  >
                    {indianStates.map((st) => (
                      <option key={st.code || st.name} value={st.name}>
                        {st.name} ({st.type === 'UT' ? 'UT' : 'State'})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">City</label>
                  <input
                    type="text"
                    value={profile.registered_office?.city || ''}
                    onChange={(e) =>
                      setProfile({
                        ...profile,
                        registered_office: { ...profile.registered_office, city: e.target.value },
                      })
                    }
                    placeholder="Bengaluru"
                    required
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Postal PIN Code (6 digits)</label>
                  <input
                    type="text"
                    maxLength={6}
                    value={profile.registered_office?.pin_code || ''}
                    onChange={(e) =>
                      setProfile({
                        ...profile,
                        registered_office: { ...profile.registered_office, pin_code: e.target.value.replace(/\D/g, '') },
                      })
                    }
                    placeholder="560103"
                    required
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-mono focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>
              </div>
            </div>

            {/* Primary Procurement Contact */}
            <div className="pt-6 border-t border-slate-100">
              <h3 className="text-sm font-bold text-slate-900 mb-1">Primary Procurement & Operations Contact</h3>
              <p className="text-xs text-slate-500 mb-4">Authorized signatory for PO releases, supplier negotiations, and compliance audits.</p>

              <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
                  <input
                    type="text"
                    value={profile.primary_contact?.name || ''}
                    onChange={(e) =>
                      setProfile({
                        ...profile,
                        primary_contact: { ...profile.primary_contact, name: e.target.value },
                      })
                    }
                    placeholder="Vikramaditya Sengupta"
                    required
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Role / Designation</label>
                  <input
                    type="text"
                    value={profile.primary_contact?.role || ''}
                    onChange={(e) =>
                      setProfile({
                        ...profile,
                        primary_contact: { ...profile.primary_contact, role: e.target.value },
                      })
                    }
                    placeholder="Head of Strategic Procurement"
                    required
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Official Email</label>
                  <input
                    type="email"
                    value={profile.primary_contact?.email || ''}
                    onChange={(e) =>
                      setProfile({
                        ...profile,
                        primary_contact: { ...profile.primary_contact, email: e.target.value },
                      })
                    }
                    placeholder="v.sengupta@apex-mobile.in"
                    required
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Phone Number</label>
                  <input
                    type="text"
                    value={profile.primary_contact?.phone || ''}
                    onChange={(e) =>
                      setProfile({
                        ...profile,
                        primary_contact: { ...profile.primary_contact, phone: e.target.value },
                      })
                    }
                    placeholder="+91 98450 12345"
                    required
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-mono focus:outline-hidden focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  />
                </div>
              </div>
            </div>
          </div>
        </form>
      )}

      {/* ---------------- 2. LOCATIONS & LOGISTICS SECTION ---------------- */}
      {activeSection === 'locations-logistics' && (
        <div className="space-y-6">
          {/* Hubs Listing */}
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Authorized Inbound Delivery Hubs</h2>
                <p className="text-xs text-slate-500">
                  Designate manufacturing assembly plants, regional bonded warehouses, and quality inspection centers in India.
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setEditingLocation(null);
                  setNewLocationForm({
                    name: '',
                    type: 'assembly_plant',
                    street_address: '',
                    city: '',
                    state: 'Karnataka',
                    pin_code: '',
                    contact_name: '',
                    contact_phone: '',
                    contact_email: '',
                    receiving_hours: 'Mon-Sat 08:00 - 18:00 IST',
                    handling_constraints: 'Overhead gantry crane 10T. ESD protected bays.',
                    is_default: false,
                  });
                  setIsLocationModalOpen(true);
                }}
                className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Add Delivery Facility</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {(locationsData.destinations || []).map((dest: any) => {
                const isDefault = dest.is_default;
                return (
                  <div
                    key={dest.id}
                    className={`rounded-2xl p-5 border transition-all ${
                      isDefault
                        ? 'bg-blue-50/40 border-blue-200/80 ring-1 ring-blue-500/20 shadow-xs'
                        : 'bg-slate-50/60 border-slate-200/80 hover:bg-white hover:shadow-xs'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="text-sm font-bold text-slate-900">{dest.name}</h3>
                          {isDefault && (
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-600 text-white shadow-xs">
                              Default Receiving Hub
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-slate-500 mt-0.5">
                          {dest.type?.replace(/_/g, ' ').toUpperCase()} • {dest.city}, {dest.state} (PIN {dest.pin_code})
                        </p>
                      </div>
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => {
                            setEditingLocation(dest);
                            setNewLocationForm({ ...dest });
                            setIsLocationModalOpen(true);
                          }}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-200/60 transition-all"
                          title="Edit Hub"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        {!isDefault && (
                          <button
                            onClick={() => handleDeleteLocation(dest.id, dest.name)}
                            className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition-all"
                            title="Delete Hub"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </div>
                    </div>

                    <div className="mt-4 pt-3 border-t border-slate-200/60 text-xs space-y-1.5 text-slate-600">
                      <div className="flex items-center gap-2">
                        <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                        <span className="truncate">{dest.street_address}</span>
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-slate-500 pt-1">
                        <span>Receiving: {dest.receiving_hours || 'Mon-Sat 08:00 - 18:00 IST'}</span>
                        <span>Contact: {dest.contact_name}</span>
                      </div>
                      {dest.handling_constraints && (
                        <div className="text-[11px] text-slate-400 italic">
                          Handling: {dest.handling_constraints}
                        </div>
                      )}
                    </div>

                    {!isDefault && (
                      <div className="mt-4 pt-2">
                        <button
                          onClick={() => handleSetDefaultLocation(dest.id, dest.name)}
                          className="w-full py-1.5 px-3 rounded-xl border border-slate-300 hover:border-slate-400 bg-white text-slate-700 hover:text-slate-900 text-xs font-semibold transition-all shadow-2xs"
                        >
                          Promote to Canonical Default Destination
                        </button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Logistics Cost & Lead-Time Estimation Calculator */}
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="border-b border-slate-100 pb-4">
              <div className="flex items-center gap-2">
                <Truck className="w-4 h-4 text-blue-600" />
                <h2 className="text-base font-bold text-slate-900">Deterministic Freight & Transit Lead-Time Simulator</h2>
              </div>
              <p className="text-xs text-slate-500 mt-0.5">
                Calculate real Indian inter-state freight rates, fuel surcharges, and road express transit durations from domestic suppliers.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Supplier Dispatch Origin</label>
                <select
                  value={estimatorOrigin}
                  onChange={(e) => setEstimatorOrigin(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20"
                >
                  <option value="Chennai, Tamil Nadu">VisionTech Displays (Sriperumbudur, Tamil Nadu)</option>
                  <option value="Bengaluru, Karnataka">BOE Technology Hub (Whitefield, Karnataka)</option>
                  <option value="Noida, Uttar Pradesh">Sunwoda Lithium Battery Co. (Sector 63, Noida)</option>
                  <option value="Mumbai, Maharashtra">Murata Electronics (Bhiwandi Logistics Park, MH)</option>
                  <option value="Hyderabad, Telangana">Qualcomm Semiconductor Park (Gachibowli, TS)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Destination Facility</label>
                <select
                  value={estimatorDestId}
                  onChange={(e) => setEstimatorDestId(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20"
                >
                  {(locationsData.destinations || []).map((d: any) => (
                    <option key={d.id} value={d.id}>
                      {d.name} ({d.city}, {d.state})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Transport Mode</label>
                <select
                  value={estimatorMode}
                  onChange={(e) => setEstimatorMode(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20"
                >
                  <option value="road_express">Road Express (Dedicated Container Truck)</option>
                  <option value="air_express">Air Express Domestic Cargo (BOM/DEL/BLR/MAA)</option>
                  <option value="surface_cargo">Standard Surface Heavy Cargo</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Batch Units</label>
                <div className="flex gap-2">
                  <input
                    type="number"
                    value={estimatorQuantity}
                    onChange={(e) => setEstimatorQuantity(Number(e.target.value))}
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-blue-500/20"
                  />
                  <button
                    type="button"
                    onClick={handleRunEstimator}
                    disabled={estimating}
                    className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shrink-0 shadow-xs"
                  >
                    {estimating ? 'Calculating...' : 'Estimate'}
                  </button>
                </div>
              </div>
            </div>

            {/* Estimator Breakdown Result */}
            {estimatorResult && (
              <div className="bg-slate-50 rounded-2xl p-5 border border-slate-200 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 pb-3">
                  <div>
                    <div className="text-xs font-bold text-slate-900">
                      Route: {estimatorResult.origin} → {estimatorResult.destination_name}
                    </div>
                    <div className="text-[11px] text-slate-500">
                      Calculated Road Distance: <span className="font-semibold text-slate-800">{estimatorResult.distance_km} km</span> • Transit Duration:{' '}
                      <span className="font-semibold text-slate-800">{estimatorResult.transit_duration_hours} hrs ({estimatorResult.transit_duration_days} days)</span>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-[11px] uppercase tracking-wider text-slate-500 font-bold">Total Freight Landed</div>
                    <div className="text-lg font-black text-slate-900">
                      {formatINR(estimatorResult.cost_breakdown_inr?.total_landed_logistics_cost_inr)}
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-2 md:grid-cols-5 gap-3 text-xs">
                  <div className="bg-white p-3 rounded-xl border border-slate-200/60">
                    <div className="text-[10px] text-slate-500">Base Freight</div>
                    <div className="font-bold text-slate-800 mt-0.5">
                      {formatINR(estimatorResult.cost_breakdown_inr?.base_freight_inr)}
                    </div>
                  </div>
                  <div className="bg-white p-3 rounded-xl border border-slate-200/60">
                    <div className="text-[10px] text-slate-500">Fuel Surcharge (12%)</div>
                    <div className="font-bold text-slate-800 mt-0.5">
                      {formatINR(estimatorResult.cost_breakdown_inr?.fuel_surcharge_inr)}
                    </div>
                  </div>
                  <div className="bg-white p-3 rounded-xl border border-slate-200/60">
                    <div className="text-[10px] text-slate-500">GST on Freight (18%)</div>
                    <div className="font-bold text-slate-800 mt-0.5">
                      {formatINR(estimatorResult.cost_breakdown_inr?.gst_on_freight_inr)}
                    </div>
                  </div>
                  <div className="bg-white p-3 rounded-xl border border-slate-200/60">
                    <div className="text-[10px] text-slate-500">Cargo Handling</div>
                    <div className="font-bold text-slate-800 mt-0.5">
                      {formatINR(estimatorResult.cost_breakdown_inr?.handling_charges_inr)}
                    </div>
                  </div>
                  <div className="bg-white p-3 rounded-xl border border-slate-200/60">
                    <div className="text-[10px] text-slate-500">Cost per Unit</div>
                    <div className="font-bold text-blue-600 mt-0.5">
                      ₹{estimatorResult.cost_breakdown_inr?.cost_per_unit_inr?.toFixed(2)} / unit
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Inbound Logistics Preferences */}
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Inbound Logistics Policy & Buffer Rules</h2>
                <p className="text-xs text-slate-500">Standard lead-time assumptions and risk buffers applied to BOM scheduling.</p>
              </div>
              <button
                type="button"
                onClick={handleSaveLogisticsPrefs}
                disabled={saving}
                className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs"
              >
                <Check className="w-3.5 h-3.5 text-emerald-400" />
                <span>{saving ? 'Saving...' : 'Save Logistics Preferences'}</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Default Freight Mode</label>
                <select
                  value={locationsData.logistics_preferences?.default_freight_mode || 'road_express'}
                  onChange={(e) =>
                    setLocationsData({
                      ...locationsData,
                      logistics_preferences: {
                        ...locationsData.logistics_preferences,
                        default_freight_mode: e.target.value,
                      },
                    })
                  }
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                >
                  <option value="road_express">Road Express</option>
                  <option value="air_express">Air Express</option>
                  <option value="surface_cargo">Surface Heavy</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Receiving Buffer Days</label>
                <input
                  type="number"
                  min={0}
                  max={7}
                  value={locationsData.logistics_preferences?.receiving_buffer_days || 1}
                  onChange={(e) =>
                    setLocationsData({
                      ...locationsData,
                      logistics_preferences: {
                        ...locationsData.logistics_preferences,
                        receiving_buffer_days: Number(e.target.value),
                      },
                    })
                  }
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Max Tolerable Lead Time</label>
                <input
                  type="number"
                  value={locationsData.logistics_preferences?.max_tolerable_lead_time_days || 21}
                  onChange={(e) =>
                    setLocationsData({
                      ...locationsData,
                      logistics_preferences: {
                        ...locationsData.logistics_preferences,
                        max_tolerable_lead_time_days: Number(e.target.value),
                      },
                    })
                  }
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                />
              </div>

              <div className="flex flex-col justify-end space-y-2">
                <label className="flex items-center gap-2 cursor-pointer text-xs font-semibold text-slate-700">
                  <input
                    type="checkbox"
                    checked={locationsData.logistics_preferences?.transit_insurance_mandatory ?? true}
                    onChange={(e) =>
                      setLocationsData({
                        ...locationsData,
                        logistics_preferences: {
                          ...locationsData.logistics_preferences,
                          transit_insurance_mandatory: e.target.checked,
                        },
                      })
                    }
                    className="w-4 h-4 text-blue-600 rounded-sm"
                  />
                  <span>Mandatory Transit Insurance</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer text-xs font-semibold text-slate-700">
                  <input
                    type="checkbox"
                    checked={locationsData.logistics_preferences?.business_days_only ?? true}
                    onChange={(e) =>
                      setLocationsData({
                        ...locationsData,
                        logistics_preferences: {
                          ...locationsData.logistics_preferences,
                          business_days_only: e.target.checked,
                        },
                      })
                    }
                    className="w-4 h-4 text-blue-600 rounded-sm"
                  />
                  <span>Business Days Only (Excl. Sun/Holidays)</span>
                </label>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ---------------- 3. PROCUREMENT RULES SECTION ---------------- */}
      {activeSection === 'procurement-rules' && (
        <div className="space-y-6">
          <form onSubmit={handleSaveProcurementRules} className="space-y-6">
            <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
              <div className="flex items-center justify-between border-b border-slate-100 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-base font-bold text-slate-900">Procurement Policy & Threshold Guardrails</h2>
                    <span className="px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold bg-slate-100 text-slate-700 border border-slate-200">
                      {procurementRules.policy_version || 'v2.4'}
                    </span>
                  </div>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Configure automated spending limits, single-source caps, and mandatory certification prerequisites.
                  </p>
                </div>
                <button
                  type="submit"
                  disabled={saving}
                  className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs"
                >
                  <Check className="w-3.5 h-3.5 text-emerald-400" />
                  <span>{saving ? 'Saving...' : 'Deploy Policy Version'}</span>
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Single-Source Spend Cap (%)
                  </label>
                  <div className="relative">
                    <input
                      type="number"
                      step={0.5}
                      min={10}
                      max={100}
                      value={procurementRules.single_source_spend_cap_pct}
                      onChange={(e) =>
                        setProcurementRules({
                          ...procurementRules,
                          single_source_spend_cap_pct: Number(e.target.value),
                        })
                      }
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-semibold"
                    />
                    <span className="absolute right-3 top-2.5 text-xs text-slate-400 font-bold">%</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1">Maximum allocation permitted with any single vendor.</p>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    PO Executive Sign-Off Threshold (INR)
                  </label>
                  <input
                    type="number"
                    step={100000}
                    value={procurementRules.po_approval_threshold_inr}
                    onChange={(e) =>
                      setProcurementRules({
                        ...procurementRules,
                        po_approval_threshold_inr: Number(e.target.value),
                      })
                    }
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-semibold font-mono"
                  />
                  <p className="text-[11px] text-slate-400 mt-1">
                    POs above this limit trigger Director sign-off ({formatINR(procurementRules.po_approval_threshold_inr)}).
                  </p>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Price Variance Escalation Threshold (%)
                  </label>
                  <div className="relative">
                    <input
                      type="number"
                      step={0.5}
                      value={procurementRules.price_variance_escalation_pct}
                      onChange={(e) =>
                        setProcurementRules({
                          ...procurementRules,
                          price_variance_escalation_pct: Number(e.target.value),
                        })
                      }
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-semibold"
                    />
                    <span className="absolute right-3 top-2.5 text-xs text-slate-400 font-bold">%</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1">Tolerance over target price before flagging review.</p>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Min Qualified Suppliers Per Category
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={10}
                    value={procurementRules.min_qualified_suppliers_per_category}
                    onChange={(e) =>
                      setProcurementRules({
                        ...procurementRules,
                        min_qualified_suppliers_per_category: Number(e.target.value),
                      })
                    }
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-semibold"
                  />
                  <p className="text-[11px] text-slate-400 mt-1">Required alternative sources for active SKUs.</p>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Dual Sourcing Threshold (INR)
                  </label>
                  <input
                    type="number"
                    step={500000}
                    value={procurementRules.require_dual_sourcing_above_inr}
                    onChange={(e) =>
                      setProcurementRules({
                        ...procurementRules,
                        require_dual_sourcing_above_inr: Number(e.target.value),
                      })
                    }
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-semibold font-mono"
                  />
                  <p className="text-[11px] text-slate-400 mt-1">Split 70/30 primary-secondary beyond this spend.</p>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Lead Time Risk Buffer (Days)
                  </label>
                  <input
                    type="number"
                    value={procurementRules.lead_time_buffer_days}
                    onChange={(e) =>
                      setProcurementRules({
                        ...procurementRules,
                        lead_time_buffer_days: Number(e.target.value),
                      })
                    }
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-semibold"
                  />
                  <p className="text-[11px] text-slate-400 mt-1">Buffer added to solver ETA calculations.</p>
                </div>
              </div>

              {/* Mandatory Flags */}
              <div className="pt-4 border-t border-slate-100 flex flex-wrap items-center gap-6">
                <label className="flex items-center gap-2 cursor-pointer text-xs font-semibold text-slate-800">
                  <input
                    type="checkbox"
                    checked={procurementRules.require_bis_certification ?? true}
                    onChange={(e) =>
                      setProcurementRules({ ...procurementRules, require_bis_certification: e.target.checked })
                    }
                    className="w-4 h-4 text-blue-600 rounded-sm"
                  />
                  <span>Require Bureau of Indian Standards (BIS) Registration</span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-xs font-semibold text-slate-800">
                  <input
                    type="checkbox"
                    checked={procurementRules.require_rohs_compliance ?? true}
                    onChange={(e) =>
                      setProcurementRules({ ...procurementRules, require_rohs_compliance: e.target.checked })
                    }
                    className="w-4 h-4 text-blue-600 rounded-sm"
                  />
                  <span>Require RoHS Environmental Compliance</span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer text-xs font-semibold text-slate-800">
                  <input
                    type="checkbox"
                    checked={procurementRules.require_ppap_level_3 ?? true}
                    onChange={(e) =>
                      setProcurementRules({ ...procurementRules, require_ppap_level_3: e.target.checked })
                    }
                    className="w-4 h-4 text-blue-600 rounded-sm"
                  />
                  <span>Require PPAP Level 3 Qualification</span>
                </label>
              </div>
            </div>
          </form>

          {/* Interactive Procurement Policy Rule Simulator */}
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="border-b border-slate-100 pb-4">
              <div className="flex items-center gap-2">
                <Sliders className="w-4 h-4 text-indigo-600" />
                <h2 className="text-base font-bold text-slate-900">Procurement Policy Engine Live Simulator</h2>
              </div>
              <p className="text-xs text-slate-500 mt-0.5">
                Test how hypothetical purchase order values and supplier parameters evaluate against enterprise guardrails.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Simulated PO Amount (INR)</label>
                <input
                  type="number"
                  step={100000}
                  value={simPoAmount}
                  onChange={(e) => setSimPoAmount(Number(e.target.value))}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-mono font-bold"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Supplier Spend Share (%)</label>
                <input
                  type="number"
                  value={simConcentration}
                  onChange={(e) => setSimConcentration(Number(e.target.value))}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-bold"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Price Variance vs Target (%)</label>
                <input
                  type="number"
                  step={0.5}
                  value={simPriceVariance}
                  onChange={(e) => setSimPriceVariance(Number(e.target.value))}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-bold"
                />
              </div>

              <div className="flex items-end gap-3">
                <label className="flex items-center gap-2 cursor-pointer pb-2 text-xs font-semibold text-slate-700">
                  <input
                    type="checkbox"
                    checked={simHasBis}
                    onChange={(e) => setSimHasBis(e.target.checked)}
                    className="w-4 h-4 text-indigo-600 rounded-sm"
                  />
                  <span>BIS Certified</span>
                </label>
                <button
                  type="button"
                  onClick={handleRunRuleSimulation}
                  disabled={simulating}
                  className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shrink-0 shadow-xs ml-auto"
                >
                  {simulating ? 'Evaluating...' : 'Evaluate Rules'}
                </button>
              </div>
            </div>

            {simResult && (
              <div
                className={`p-5 rounded-2xl border ${
                  simResult.is_compliant
                    ? 'bg-emerald-50/70 border-emerald-200'
                    : 'bg-amber-50/70 border-amber-200'
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    {simResult.is_compliant ? (
                      <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                    ) : (
                      <AlertTriangle className="w-5 h-5 text-amber-600" />
                    )}
                    <span className="text-sm font-bold text-slate-900">
                      Evaluation Outcome: {simResult.is_compliant ? 'Compliant (Auto-Approval Eligible)' : 'Policy Exceptions Triggered'}
                    </span>
                  </div>
                  <span className="text-xs font-mono font-bold px-3 py-1 rounded-full bg-white text-slate-800 border border-slate-200">
                    Required Authority: {simResult.recommended_approval_level}
                  </span>
                </div>

                {simResult.triggered_rules?.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-amber-200/60 space-y-1.5">
                    <div className="text-xs font-semibold text-amber-900">Triggered Policy Exceptions:</div>
                    {simResult.triggered_rules.map((rule: any, i: number) => (
                      <div key={i} className="flex items-center gap-2 text-xs text-amber-800 font-medium">
                        <span className="w-1.5 h-1.5 rounded-full bg-amber-600" />
                        <span>{rule.name}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* ---------------- 4. AI AGENT AUTHORITY SECTION ---------------- */}
      {activeSection === 'ai-agent-authority' && (
        <form onSubmit={handleSaveAgentAuthority} className="space-y-6">
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Autonomous AI Negotiation Boundaries & Authority</h2>
                <p className="text-xs text-slate-500">
                  Control how RECONCILE's AI negotiation agents converse, counteroffer, and award contracts with supplier swarms.
                </p>
              </div>
              <button
                type="submit"
                disabled={saving}
                className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs"
              >
                <Check className="w-3.5 h-3.5 text-emerald-400" />
                <span>{saving ? 'Saving...' : 'Deploy Agent Boundaries'}</span>
              </button>
            </div>

            {/* 4 Authority Modes */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              {[
                {
                  id: 'advisory',
                  title: 'Advisory Mode',
                  desc: 'Agent recommends optimal prices and terms. Every single transmission requires manual user approval.',
                  badge: 'Human Controlled',
                },
                {
                  id: 'assisted',
                  title: 'Assisted Mode',
                  desc: 'Agent drafts RFQs and counters automatically. Humans confirm before dispatching to suppliers.',
                  badge: 'Co-Pilot',
                },
                {
                  id: 'autonomous_within_limits',
                  title: 'Autonomous within Limits',
                  desc: 'Agent negotiates and executes deals up to predefined spend caps and variance thresholds automatically.',
                  badge: 'Recommended',
                },
                {
                  id: 'strict_governance',
                  title: 'Strict Dual Sign-Off',
                  desc: 'Multi-signature human authorization required for every final award regardless of value.',
                  badge: 'Highest Security',
                },
              ].map((mode) => {
                const isSelected = agentAuthority.authority_level === mode.id;
                return (
                  <div
                    key={mode.id}
                    onClick={() => setAgentAuthority({ ...agentAuthority, authority_level: mode.id })}
                    className={`cursor-pointer rounded-2xl p-4 border transition-all ${
                      isSelected
                        ? 'bg-blue-50/50 border-blue-500/80 ring-2 ring-blue-500/20 shadow-xs'
                        : 'bg-slate-50/60 border-slate-200 hover:bg-white hover:border-slate-300'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-bold text-slate-900">{mode.title}</span>
                      <span
                        className={`text-[9px] font-bold px-2 py-0.5 rounded-full ${
                          isSelected ? 'bg-blue-600 text-white' : 'bg-slate-200 text-slate-700'
                        }`}
                      >
                        {mode.badge}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-500 leading-relaxed">{mode.desc}</p>
                  </div>
                );
              })}
            </div>

            {/* Specific Parameter Caps */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-5 pt-4 border-t border-slate-100">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Autonomous Transaction Cap (INR)
                </label>
                <input
                  type="number"
                  step={100000}
                  value={agentAuthority.autonomous_spend_cap_inr}
                  onChange={(e) =>
                    setAgentAuthority({
                      ...agentAuthority,
                      autonomous_spend_cap_inr: Number(e.target.value),
                    })
                  }
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-mono font-bold"
                />
                <p className="text-[11px] text-slate-400 mt-1">
                  Deals exceeding {formatINR(agentAuthority.autonomous_spend_cap_inr)} require human approval.
                </p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Max Autonomous Price Concession Cap (%)
                </label>
                <div className="relative">
                  <input
                    type="number"
                    step={0.5}
                    value={agentAuthority.autonomous_price_concession_pct_cap}
                    onChange={(e) =>
                      setAgentAuthority({
                        ...agentAuthority,
                        autonomous_price_concession_pct_cap: Number(e.target.value),
                      })
                    }
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-bold"
                  />
                  <span className="absolute right-3 top-2.5 text-xs text-slate-400 font-bold">%</span>
                </div>
                <p className="text-[11px] text-slate-400 mt-1">Max concession the buyer agent can concede without human override.</p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Agent Hallucination & Confidence Threshold (%)
                </label>
                <div className="relative">
                  <input
                    type="number"
                    step={1}
                    min={70}
                    max={99}
                    value={agentAuthority.agent_confidence_threshold_pct}
                    onChange={(e) =>
                      setAgentAuthority({
                        ...agentAuthority,
                        agent_confidence_threshold_pct: Number(e.target.value),
                      })
                    }
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-bold"
                  />
                  <span className="absolute right-3 top-2.5 text-xs text-slate-400 font-bold">%</span>
                </div>
                <p className="text-[11px] text-slate-400 mt-1">If LLM grounding confidence drops below this, fallback to human.</p>
              </div>
            </div>

            {/* Prohibited Terms List */}
            <div className="pt-4 border-t border-slate-100">
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Strictly Prohibited Negotiation Contract Terms
              </label>
              <p className="text-xs text-slate-500 mb-3">
                Agent will automatically reject or terminate any round if the supplier demands these terms.
              </p>

              <div className="flex flex-wrap gap-2 mb-3">
                {(agentAuthority.prohibited_terms || []).map((term: string, idx: number) => (
                  <span
                    key={idx}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium bg-rose-50 text-rose-800 border border-rose-200"
                  >
                    <span>{term}</span>
                    <button
                      type="button"
                      onClick={() => handleRemoveProhibitedTerm(term)}
                      className="text-rose-400 hover:text-rose-600"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </span>
                ))}
              </div>

              <div className="flex gap-2 max-w-xl">
                <input
                  type="text"
                  placeholder="Add non-negotiable term (e.g. 'No penalty for transit delay')"
                  value={newProhibitedTerm}
                  onChange={(e) => setNewProhibitedTerm(e.target.value)}
                  className="w-full px-3.5 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                />
                <button
                  type="button"
                  onClick={handleAddProhibitedTerm}
                  className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shrink-0"
                >
                  Add Term
                </button>
              </div>
            </div>
          </div>
        </form>
      )}

      {/* ---------------- 5. QUALITY & COMPLIANCE SECTION ---------------- */}
      {activeSection === 'quality-compliance' && (
        <form onSubmit={handleSaveQualityCompliance} className="space-y-6">
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Smartphone Hardware Quality Standards & Compliance Gates</h2>
                <p className="text-xs text-slate-500">Defect rate caps, PPAP submission levels, and statutory regulatory requirements.</p>
              </div>
              <button
                type="submit"
                disabled={saving}
                className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs"
              >
                <Check className="w-3.5 h-3.5 text-emerald-400" />
                <span>{saving ? 'Saving...' : 'Save Quality Policy'}</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Maximum Allowable Defect Rate (PPM)
                </label>
                <input
                  type="number"
                  value={qualityCompliance.max_defect_rate_ppm}
                  onChange={(e) =>
                    setQualityCompliance({
                      ...qualityCompliance,
                      max_defect_rate_ppm: Number(e.target.value),
                    })
                  }
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-bold"
                />
                <p className="text-[11px] text-slate-400 mt-1">Parts Per Million limit for electronic sub-assemblies.</p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Minimum On-Time In-Full Rate (%)
                </label>
                <div className="relative">
                  <input
                    type="number"
                    step={0.5}
                    value={qualityCompliance.min_otif_delivery_pct}
                    onChange={(e) =>
                      setQualityCompliance({
                        ...qualityCompliance,
                        min_otif_delivery_pct: Number(e.target.value),
                      })
                    }
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-bold"
                  />
                  <span className="absolute right-3 top-2.5 text-xs text-slate-400 font-bold">%</span>
                </div>
                <p className="text-[11px] text-slate-400 mt-1">Historical delivery track record threshold.</p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Minimum Vendor Quality Rating (1-100)
                </label>
                <input
                  type="number"
                  value={qualityCompliance.min_vendor_quality_rating}
                  onChange={(e) =>
                    setQualityCompliance({
                      ...qualityCompliance,
                      min_vendor_quality_rating: Number(e.target.value),
                    })
                  }
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-bold"
                />
                <p className="text-[11px] text-slate-400 mt-1">Composite QA audit score baseline.</p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  PPAP (Production Part Approval) Level
                </label>
                <select
                  value={qualityCompliance.ppap_minimum_level}
                  onChange={(e) =>
                    setQualityCompliance({
                      ...qualityCompliance,
                      ppap_minimum_level: e.target.value,
                    })
                  }
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-semibold"
                >
                  <option value="Level 1">Level 1: Part Submission Warrant (PSW) only</option>
                  <option value="Level 2">Level 2: PSW with product samples and limited data</option>
                  <option value="Level 3">Level 3: Complete data package and representative samples (Industry Standard)</option>
                  <option value="Level 4">Level 4: PSW and other requirements defined by customer</option>
                  <option value="Level 5">Level 5: Complete data package and on-site audit review</option>
                </select>
              </div>
            </div>

            {/* Mandatory Certifications */}
            <div className="pt-4 border-t border-slate-100">
              <label className="block text-xs font-semibold text-slate-700 mb-2">
                Mandatory Supplier Hardware Certifications
              </label>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {[
                  'ISO 9001 (Quality Management)',
                  'ISO 14001 (Environmental)',
                  'IATF 16949 (Automotive/High Reliability)',
                  'BIS CRS (Compulsory Registration Scheme India)',
                  'RoHS (Restriction of Hazardous Substances)',
                  'REACH (Chemical Compliance)',
                  'CE Mark (European Conformity)',
                  'UL 94V-0 (Flame Retardant Standard)',
                ].map((cert) => {
                  const certCode = cert.split(' ')[0] + (cert.includes('CRS') ? ' CRS' : '');
                  const isChecked = qualityCompliance.mandatory_certifications?.some((c: string) =>
                    c.includes(certCode.trim())
                  );
                  return (
                    <label
                      key={cert}
                      className={`flex items-center gap-2 p-3 rounded-xl border cursor-pointer text-xs transition-all ${
                        isChecked ? 'bg-blue-50/60 border-blue-200 text-blue-900 font-semibold' : 'bg-slate-50/50 border-slate-200 text-slate-600'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={(e) => {
                          const current = qualityCompliance.mandatory_certifications || [];
                          if (e.target.checked) {
                            setQualityCompliance({
                              ...qualityCompliance,
                              mandatory_certifications: [...current, certCode.trim()],
                            });
                          } else {
                            setQualityCompliance({
                              ...qualityCompliance,
                              mandatory_certifications: current.filter((c: string) => !c.includes(certCode.trim())),
                            });
                          }
                        }}
                        className="w-4 h-4 text-blue-600 rounded-sm"
                      />
                      <span>{cert}</span>
                    </label>
                  );
                })}
              </div>
            </div>
          </div>
        </form>
      )}

      {/* ---------------- 6. SUPPLIER MANAGEMENT SECTION ---------------- */}
      {activeSection === 'supplier-management' && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Enterprise Supplier Directory & Governance Tiering</h2>
                <p className="text-xs text-slate-500">
                  Control vendor approval statuses, designate preferred partners, and block non-compliant manufacturers.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold text-slate-500">
                  {supplierManagement.preferred_count || 0} Preferred • {supplierManagement.blocked_count || 0} Blocked
                </span>
              </div>
            </div>

            {/* Filter bar */}
            <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
              <div className="relative w-full sm:w-80">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-3" />
                <input
                  type="text"
                  placeholder="Search suppliers by name, category, or city..."
                  value={supplierSearchQuery}
                  onChange={(e) => setSupplierSearchQuery(e.target.value)}
                  className="w-full pl-9 pr-3.5 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                />
              </div>

              <div className="flex items-center gap-2 w-full sm:w-auto">
                <Filter className="w-3.5 h-3.5 text-slate-400" />
                <select
                  value={supplierCategoryFilter}
                  onChange={(e) => setSupplierCategoryFilter(e.target.value)}
                  className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                >
                  <option value="ALL">All Categories</option>
                  {supplierCategories.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Suppliers Table */}
            <div className="overflow-x-auto rounded-2xl border border-slate-200">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50/80 border-b border-slate-200 text-slate-500 font-semibold uppercase text-[10px] tracking-wider">
                  <tr>
                    <th className="py-3 px-4">Supplier Partner</th>
                    <th className="py-3 px-4">Category</th>
                    <th className="py-3 px-4">Manufacturing Hub</th>
                    <th className="py-3 px-4">Quality & Defect PPM</th>
                    <th className="py-3 px-4">OTIF Delivery</th>
                    <th className="py-3 px-4">Status Tier</th>
                    <th className="py-3 px-4 text-right">Governance Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredSuppliers.map((supp: any) => {
                    const tier = supp.tier || 'approved';
                    return (
                      <tr key={supp.id} className="hover:bg-slate-50/50 transition-colors">
                        <td className="py-3 px-4 font-bold text-slate-900">{supp.name}</td>
                        <td className="py-3 px-4 text-slate-600">{supp.category || 'Electronic Component'}</td>
                        <td className="py-3 px-4 text-slate-500">
                          {supp.city}, {supp.state}
                        </td>
                        <td className="py-3 px-4">
                          <div className="font-semibold text-slate-800">{supp.quality_rating || 92}%</div>
                          <div className="text-[10px] text-slate-400">{supp.defect_ppm || 120} PPM</div>
                        </td>
                        <td className="py-3 px-4 font-semibold text-slate-800">
                          {supp.otif_delivery_rate || 96.5}%
                        </td>
                        <td className="py-3 px-4">
                          <span
                            className={`px-2.5 py-1 rounded-full text-[10px] font-bold ${
                              tier === 'preferred'
                                ? 'bg-emerald-100 text-emerald-800'
                                : tier === 'blocked'
                                ? 'bg-rose-100 text-rose-800'
                                : tier === 'conditional'
                                ? 'bg-amber-100 text-amber-800'
                                : 'bg-blue-100 text-blue-800'
                            }`}
                          >
                            {tier.toUpperCase()}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-right space-x-1">
                          {tier !== 'preferred' && (
                            <button
                              onClick={() => handleSetSupplierStatus(supp.id, 'preferred', supp.name)}
                              className="px-2.5 py-1 rounded-lg bg-emerald-50 hover:bg-emerald-100 text-emerald-700 font-semibold text-[11px] transition-all"
                            >
                              Set Preferred
                            </button>
                          )}
                          {tier !== 'approved' && (
                            <button
                              onClick={() => handleSetSupplierStatus(supp.id, 'approved', supp.name)}
                              className="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-[11px] transition-all"
                            >
                              Standard
                            </button>
                          )}
                          {tier !== 'blocked' && (
                            <button
                              onClick={() => handleSetSupplierStatus(supp.id, 'blocked', supp.name)}
                              className="px-2.5 py-1 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 font-semibold text-[11px] transition-all"
                            >
                              Block
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ---------------- 7. FINANCE & COMMERCIAL TERMS SECTION ---------------- */}
      {activeSection === 'finance-terms' && (
        <form onSubmit={handleSaveFinanceCommercial} className="space-y-6">
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Finance & Commercial Terms Configuration</h2>
                <p className="text-xs text-slate-500">Standard Indian payment cycles, GST assumptions, and spend approval hierarchies.</p>
              </div>
              <button
                type="submit"
                disabled={saving}
                className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs"
              >
                <Check className="w-3.5 h-3.5 text-emerald-400" />
                <span>{saving ? 'Saving...' : 'Save Finance Terms'}</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Domestic Currency</label>
                <input
                  type="text"
                  value="INR (Indian Rupee)"
                  disabled
                  className="w-full px-3.5 py-2.5 bg-slate-100 border border-slate-200 rounded-xl text-xs text-slate-700 font-bold"
                />
                <p className="text-[11px] text-slate-400 mt-1">Domestic Indian manufacturing transactions must settle in INR.</p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Standard Hardware GST Rate (%)</label>
                <input
                  type="number"
                  step={0.5}
                  value={financeCommercial.standard_tax_rate_gst_pct}
                  onChange={(e) =>
                    setFinanceCommercial({
                      ...financeCommercial,
                      standard_tax_rate_gst_pct: Number(e.target.value),
                    })
                  }
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-bold"
                />
                <p className="text-[11px] text-slate-400 mt-1">Standard GST for telecommunications & electronic components (18%).</p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Default Payment Term</label>
                <select
                  value={financeCommercial.default_payment_term}
                  onChange={(e) =>
                    setFinanceCommercial({
                      ...financeCommercial,
                      default_payment_term: e.target.value,
                    })
                  }
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-semibold"
                >
                  {(financeCommercial.permitted_payment_terms || []).map((t: string) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Spend Approval Tiers */}
            <div className="pt-4 border-t border-slate-100 space-y-4">
              <h3 className="text-sm font-bold text-slate-900">Statutory Spend Approval Hierarchy</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200 space-y-2">
                  <div className="text-xs font-bold text-slate-900">Tier 1: Up to ₹5,00,000</div>
                  <div className="text-[11px] text-slate-500">Signatory Authority:</div>
                  <input
                    type="text"
                    value={financeCommercial.approval_spend_tiers?.tier1_role || 'Procurement Manager'}
                    onChange={(e) =>
                      setFinanceCommercial({
                        ...financeCommercial,
                        approval_spend_tiers: {
                          ...financeCommercial.approval_spend_tiers,
                          tier1_role: e.target.value,
                        },
                      })
                    }
                    className="w-full px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-xs text-slate-900 font-medium"
                  />
                </div>

                <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200 space-y-2">
                  <div className="text-xs font-bold text-slate-900">Tier 2: ₹5,00,000 to ₹25,00,000</div>
                  <div className="text-[11px] text-slate-500">Signatory Authority:</div>
                  <input
                    type="text"
                    value={financeCommercial.approval_spend_tiers?.tier2_role || 'Head of Sourcing / Director'}
                    onChange={(e) =>
                      setFinanceCommercial({
                        ...financeCommercial,
                        approval_spend_tiers: {
                          ...financeCommercial.approval_spend_tiers,
                          tier2_role: e.target.value,
                        },
                      })
                    }
                    className="w-full px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-xs text-slate-900 font-medium"
                  />
                </div>

                <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200 space-y-2">
                  <div className="text-xs font-bold text-slate-900">Tier 3: Above ₹25,00,000</div>
                  <div className="text-[11px] text-slate-500">Signatory Authority:</div>
                  <input
                    type="text"
                    value={financeCommercial.approval_spend_tiers?.tier3_role || 'VP Supply Chain / CFO'}
                    onChange={(e) =>
                      setFinanceCommercial({
                        ...financeCommercial,
                        approval_spend_tiers: {
                          ...financeCommercial.approval_spend_tiers,
                          tier3_role: e.target.value,
                        },
                      })
                    }
                    className="w-full px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-xs text-slate-900 font-medium"
                  />
                </div>
              </div>
            </div>
          </div>
        </form>
      )}

      {/* ---------------- 8. APPROVALS & GOVERNANCE SECTION ---------------- */}
      {activeSection === 'approvals-governance' && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Executive Approval Requests & PO Sign-Offs</h2>
                <p className="text-xs text-slate-500">
                  Review and digitally sign high-value Purchase Orders, policy exceptions, and dual-sourcing splits.
                </p>
              </div>

              {/* Status filter tabs */}
              <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-xl">
                {(['all', 'pending', 'approved', 'rejected'] as const).map((st) => (
                  <button
                    key={st}
                    onClick={() => setApprovalFilterStatus(st)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize transition-all ${
                      approvalFilterStatus === st
                        ? 'bg-white text-slate-900 shadow-xs'
                        : 'text-slate-500 hover:text-slate-800'
                    }`}
                  >
                    {st}
                  </button>
                ))}
              </div>
            </div>

            {/* Approval Cards */}
            <div className="space-y-3">
              {filteredApprovals.length === 0 ? (
                <div className="text-center py-12 text-slate-400 text-xs">
                  No approval requests matching the current status filter.
                </div>
              ) : (
                filteredApprovals.map((req: any) => {
                  const isPending = req.status === 'pending';
                  const riskLevel = req.risk_level?.toLowerCase() || 'medium';
                  return (
                    <div
                      key={req.id}
                      className="p-5 rounded-2xl border border-slate-200/80 bg-slate-50/50 hover:bg-white hover:shadow-xs transition-all flex flex-col md:flex-row items-start md:items-center justify-between gap-4"
                    >
                      <div className="space-y-1.5 max-w-2xl">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                              riskLevel === 'high'
                                ? 'bg-rose-100 text-rose-800'
                                : riskLevel === 'medium'
                                ? 'bg-amber-100 text-amber-800'
                                : 'bg-emerald-100 text-emerald-800'
                            }`}
                          >
                            {riskLevel} Risk
                          </span>
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                              req.status === 'approved'
                                ? 'bg-emerald-100 text-emerald-800'
                                : req.status === 'rejected'
                                ? 'bg-rose-100 text-rose-800'
                                : 'bg-blue-100 text-blue-800'
                            }`}
                          >
                            {req.status}
                          </span>
                          <span className="text-xs font-mono text-slate-400">
                            {new Date(req.created_at).toLocaleString('en-IN')}
                          </span>
                        </div>

                        <h3 className="text-sm font-bold text-slate-900">{req.title}</h3>
                        <p className="text-xs text-slate-600 leading-relaxed">{req.comments}</p>

                        {/* Triggered Rules */}
                        {req.triggered_rules?.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 pt-1">
                            {req.triggered_rules.map((rule: any, idx: number) => (
                              <span
                                key={idx}
                                className="px-2 py-0.5 rounded-md bg-amber-50 text-amber-800 border border-amber-200/60 text-[10px] font-medium"
                              >
                                {rule.name || rule.rule_id}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>

                      <div className="flex flex-col md:items-end gap-3 shrink-0 w-full md:w-auto pt-3 md:pt-0 border-t md:border-t-0 border-slate-200">
                        <div className="text-left md:text-right">
                          <div className="text-[10px] text-slate-400 font-bold uppercase">Requested Value</div>
                          <div className="text-lg font-black text-slate-900">{formatINR(req.amount)}</div>
                        </div>

                        {isPending && (
                          <div className="flex items-center gap-2">
                            <button
                              onClick={() => {
                                setSelectedApprovalForAction(req);
                                setApprovalActionType('approve');
                              }}
                              className="px-4 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs transition-all shadow-xs"
                            >
                              Approve Deal
                            </button>
                            <button
                              onClick={() => {
                                setSelectedApprovalForAction(req);
                                setApprovalActionType('reject');
                              }}
                              className="px-3 py-1.5 rounded-xl border border-slate-300 hover:bg-slate-100 text-slate-700 font-semibold text-xs transition-all"
                            >
                              Reject
                            </button>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      )}

      {/* ---------------- 9. AUDIT HISTORY SECTION ---------------- */}
      {activeSection === 'audit-history' && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 lg:p-8 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Cryptographic Governance Audit Trail</h2>
                <p className="text-xs text-slate-500">
                  Immutable chronological log of all organization configuration updates, supplier tier toggles, and approval actions.
                </p>
              </div>

              <div className="flex items-center gap-3">
                <select
                  value={auditEntityFilter}
                  onChange={(e) => setAuditEntityFilter(e.target.value)}
                  className="px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                >
                  <option value="ALL">All Event Entities</option>
                  <option value="Organization">Organization Profile</option>
                  <option value="DeliveryDestination">Delivery Destinations</option>
                  <option value="ProcurementRules">Procurement Rules</option>
                  <option value="AgentAuthority">Agent Authority</option>
                  <option value="QualityCompliance">Quality Compliance</option>
                  <option value="SupplierProfile">Supplier Status</option>
                  <option value="FinanceCommercial">Finance Terms</option>
                  <option value="ApprovalRequest">Approval Decisions</option>
                </select>

                <button
                  onClick={handleExportAuditCsv}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold shadow-2xs"
                >
                  <Download className="w-3.5 h-3.5 text-slate-500" />
                  <span>Export CSV</span>
                </button>
              </div>
            </div>

            {/* Audit Event Feed */}
            <div className="space-y-2.5">
              {filteredAudits.length === 0 ? (
                <div className="text-center py-12 text-slate-400 text-xs">No audit events recorded yet.</div>
              ) : (
                filteredAudits.map((ev: any) => (
                  <div
                    key={ev.id}
                    className="p-4 rounded-xl border border-slate-200/70 bg-slate-50/50 hover:bg-white transition-all flex items-start justify-between gap-4 text-xs"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-900 font-mono text-[11px]">{ev.action}</span>
                        <span className="px-2 py-0.5 rounded-md bg-slate-200/80 text-slate-700 text-[10px] font-semibold">
                          {ev.entity_type}
                        </span>
                        <span className="text-slate-400 font-mono text-[10px]">
                          {new Date(ev.created_at).toLocaleString('en-IN')}
                        </span>
                      </div>
                      <p className="text-slate-600">{ev.reason || 'Configuration update committed'}</p>
                      <div className="text-[10px] text-slate-400">Actor: {ev.user_email || 'System Executive'}</div>
                    </div>

                    {(ev.old_values || ev.new_values) && (
                      <button
                        onClick={() => setSelectedAuditEventDetail(ev)}
                        className="px-2.5 py-1 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-[11px] font-semibold shrink-0 shadow-2xs"
                      >
                        Inspect Payload
                      </button>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* MODAL: Add / Edit Delivery Hub */}
      {isLocationModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="bg-white rounded-3xl max-w-xl w-full p-6 shadow-2xl border border-slate-200 space-y-5 animate-in fade-in zoom-in-95">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <h3 className="text-base font-bold text-slate-900">
                {editingLocation ? 'Edit Delivery Facility' : 'Register New Inbound Delivery Facility'}
              </h3>
              <button
                onClick={() => setIsLocationModalOpen(false)}
                className="text-slate-400 hover:text-slate-600 font-bold"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveLocation} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Facility Name</label>
                <input
                  type="text"
                  value={newLocationForm.name}
                  onChange={(e) => setNewLocationForm({ ...newLocationForm, name: e.target.value })}
                  placeholder="e.g. Pune Electronics Assembly Hub"
                  required
                  className="w-full px-3.5 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Facility Type</label>
                  <select
                    value={newLocationForm.type}
                    onChange={(e) => setNewLocationForm({ ...newLocationForm, type: e.target.value })}
                    className="w-full px-3.5 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                  >
                    <option value="assembly_plant">Assembly Plant</option>
                    <option value="warehouse">Bonded Warehouse</option>
                    <option value="testing_facility">Testing & QA Lab</option>
                    <option value="distribution_center">Distribution Center</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">State / UT</label>
                  <select
                    value={newLocationForm.state}
                    onChange={(e) => setNewLocationForm({ ...newLocationForm, state: e.target.value })}
                    className="w-full px-3.5 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                  >
                    {indianStates.map((st) => (
                      <option key={st.code || st.name} value={st.name}>
                        {st.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">City</label>
                  <input
                    type="text"
                    value={newLocationForm.city}
                    onChange={(e) => setNewLocationForm({ ...newLocationForm, city: e.target.value })}
                    placeholder="Pune"
                    required
                    className="w-full px-3.5 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">6-digit PIN Code</label>
                  <input
                    type="text"
                    maxLength={6}
                    value={newLocationForm.pin_code}
                    onChange={(e) =>
                      setNewLocationForm({ ...newLocationForm, pin_code: e.target.value.replace(/\D/g, '') })
                    }
                    placeholder="412209"
                    required
                    className="w-full px-3.5 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-mono"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Street Address</label>
                <input
                  type="text"
                  value={newLocationForm.street_address}
                  onChange={(e) => setNewLocationForm({ ...newLocationForm, street_address: e.target.value })}
                  placeholder="Plot 18, MIDC Ranjangaon Industrial Area Phase 2"
                  required
                  className="w-full px-3.5 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Contact Officer Name</label>
                  <input
                    type="text"
                    value={newLocationForm.contact_name}
                    onChange={(e) => setNewLocationForm({ ...newLocationForm, contact_name: e.target.value })}
                    placeholder="Ajit Kulkarni"
                    required
                    className="w-full px-3.5 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Contact Phone</label>
                  <input
                    type="text"
                    value={newLocationForm.contact_phone}
                    onChange={(e) => setNewLocationForm({ ...newLocationForm, contact_phone: e.target.value })}
                    placeholder="+91 98220 54321"
                    required
                    className="w-full px-3.5 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 font-mono"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setIsLocationModalOpen(false)}
                  className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold shadow-xs"
                >
                  {saving ? 'Saving...' : 'Save Hub'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: Action on Approval Request */}
      {selectedApprovalForAction && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="bg-white rounded-3xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 space-y-4 animate-in fade-in zoom-in-95">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <h3 className="text-base font-bold text-slate-900 capitalize">
                {approvalActionType} Request: {selectedApprovalForAction.title}
              </h3>
              <button
                onClick={() => setSelectedApprovalForAction(null)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="text-xs text-slate-600 space-y-2">
              <div className="flex justify-between font-bold text-sm text-slate-900">
                <span>Total PO Amount:</span>
                <span>{formatINR(selectedApprovalForAction.amount)}</span>
              </div>
              <p>{selectedApprovalForAction.comments}</p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Executive Review Notes & Justification
              </label>
              <textarea
                rows={3}
                value={approvalCommentInput}
                onChange={(e) => setApprovalCommentInput(e.target.value)}
                placeholder="Enter executive reasoning, audit note, or conditions..."
                className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-900 focus:outline-hidden"
              />
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
              <button
                type="button"
                onClick={() => setSelectedApprovalForAction(null)}
                className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleTakeApprovalAction}
                disabled={saving}
                className={`px-5 py-2 rounded-xl text-white text-xs font-semibold shadow-xs ${
                  approvalActionType === 'approve'
                    ? 'bg-emerald-600 hover:bg-emerald-700'
                    : 'bg-rose-600 hover:bg-rose-700'
                }`}
              >
                {saving ? 'Processing...' : `Confirm ${approvalActionType === 'approve' ? 'Approval' : 'Rejection'}`}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* MODAL: Inspect Audit Payload */}
      {selectedAuditEventDetail && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="bg-white rounded-3xl max-w-2xl w-full p-6 shadow-2xl border border-slate-200 space-y-4 animate-in fade-in zoom-in-95">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-sm font-bold text-slate-900 font-mono">
                  {selectedAuditEventDetail.action} ({selectedAuditEventDetail.entity_type})
                </h3>
                <div className="text-[11px] text-slate-400 font-mono">
                  {selectedAuditEventDetail.created_at} • {selectedAuditEventDetail.user_email}
                </div>
              </div>
              <button
                onClick={() => setSelectedAuditEventDetail(null)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid grid-cols-2 gap-4 text-xs">
              <div>
                <div className="font-bold text-slate-700 mb-1">Previous Values</div>
                <pre className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-[10px] font-mono overflow-auto max-h-60 text-slate-600">
                  {JSON.stringify(selectedAuditEventDetail.old_values || {}, null, 2)}
                </pre>
              </div>
              <div>
                <div className="font-bold text-slate-700 mb-1">Committed New Values</div>
                <pre className="p-3 bg-blue-50/50 border border-blue-200 rounded-xl text-[10px] font-mono overflow-auto max-h-60 text-blue-900">
                  {JSON.stringify(selectedAuditEventDetail.new_values || {}, null, 2)}
                </pre>
              </div>
            </div>

            <div className="flex justify-end pt-2 border-t border-slate-100">
              <button
                type="button"
                onClick={() => setSelectedAuditEventDetail(null)}
                className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
