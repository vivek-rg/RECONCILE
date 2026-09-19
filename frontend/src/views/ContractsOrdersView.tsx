import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import {
  EnterpriseContract,
  Shipment,
  EnterpriseDocItem,
} from '../types';

interface ContractsOrdersViewProps {
  orgId: string;
}

export const ContractsOrdersView: React.FC<ContractsOrdersViewProps> = ({ orgId }) => {
  const [activeTab, setActiveTab] = useState<'contracts' | 'orders' | 'shipments' | 'documents'>('contracts');

  // Contracts state
  const [contracts, setContracts] = useState<EnterpriseContract[]>([]);
  const [loadingContracts, setLoadingContracts] = useState<boolean>(true);
  const [showCreateContract, setShowCreateContract] = useState<boolean>(false);
  const [newContractForm, setNewContractForm] = useState({
    contract_number: `CTR-2026-${Math.floor(1000 + Math.random() * 9000)}`,
    title: 'High-Volume AMOLED Display Supply Agreement',
    supplier_profile_id: '',
    component_id: '',
    seller_org_id: '',
    contracted_unit_price: 805,
    volume_commitment: 100000,
    start_date: new Date().toISOString().split('T')[0],
    end_date: new Date(Date.now() + 365 * 86400000).toISOString().split('T')[0],
    discount_percent: 5.0,
    payment_terms: 'Net 45',
    delivery_terms: 'DDP Factory Floor',
    notes: 'Annual volume tier commitment with guaranteed 7-day SLA.',
  });

  // Purchase Orders state
  const [purchaseOrders, setPurchaseOrders] = useState<any[]>([]);
  const [loadingPOs, setLoadingPOs] = useState<boolean>(true);
  const [selectedPOForShipment, setSelectedPOForShipment] = useState<string | null>(null);

  // Shipments state
  const [shipments, setShipments] = useState<Shipment[]>([]);
  const [loadingShipments, setLoadingShipments] = useState<boolean>(false);
  const [showShipmentModal, setShowShipmentModal] = useState<boolean>(false);
  const [shipmentForm, setShipmentForm] = useState({
    purchase_order_id: '',
    carrier_name: 'BlueDart Express Cargo',
    shipping_method: 'Dedicated Temperature-Controlled Freight',
    origin_location: 'Shenzhen Tech Hub, Guangdong',
    destination_location: 'Foxconn Assembly Hub, Sriperumbudur, TN',
    quantity_shipped: 25000,
    transit_days: 3,
    estimated_delivery_at: new Date(Date.now() + 3 * 86400000).toISOString(),
  });

  // Documents state
  const [documents, setDocuments] = useState<EnterpriseDocItem[]>([]);
  const [loadingDocs, setLoadingDocs] = useState<boolean>(false);
  const [selectedDocType, setSelectedDocType] = useState<string>('');
  const [showDocUploadModal, setShowDocUploadModal] = useState<boolean>(false);
  const [docUploadForm, setDocUploadForm] = useState({
    title: 'ISO-9001 & IATF-16949 Master Quality Certificate',
    doc_type: 'certification',
    file_url: 'https://docs.reconcile.enterprise/certifications/iso9001_apex_2026.pdf',
    version_number: 1,
    is_confidential: true,
  });

  // Metadata dropdown options
  const [suppliersList, setSuppliersList] = useState<any[]>([]);
  const [componentsList, setComponentsList] = useState<any[]>([]);
  const [notificationMsg, setNotificationMsg] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  useEffect(() => {
    loadContracts();
    loadPurchaseOrders();
    loadDocuments();
    loadDropdowns();
  }, [orgId]);

  const loadDropdowns = async () => {
    try {
      const [supList, cList] = await Promise.all([
        api.getSuppliers(),
        api.getComponents(),
      ]);
      setSuppliersList(supList || []);
      setComponentsList(cList || []);
      if (supList && supList.length > 0 && !newContractForm.supplier_profile_id) {
        setNewContractForm((prev) => ({
          ...prev,
          supplier_profile_id: supList[0].id,
          seller_org_id: supList[0].id, // fallback
        }));
      }
      if (cList && cList.length > 0 && !newContractForm.component_id) {
        setNewContractForm((prev) => ({
          ...prev,
          component_id: cList[0].id,
        }));
      }
    } catch (e) {
      console.error(e);
    }
  };

  const loadContracts = async () => {
    setLoadingContracts(true);
    try {
      const res = await api.getContracts(orgId);
      setContracts(res.contracts || []);
    } catch (err: any) {
      setNotificationMsg({ type: 'error', text: err.message || 'Failed to load contracts' });
    } finally {
      setLoadingContracts(false);
    }
  };

  const loadPurchaseOrders = async () => {
    setLoadingPOs(true);
    try {
      const res = await api.getPurchaseOrders();
      const pos = res.purchase_orders || [];
      setPurchaseOrders(pos);
      if (pos.length > 0) {
        loadShipmentsForPO(pos[0].id);
      }
    } catch (err: any) {
      console.error('Failed to load purchase orders', err);
    } finally {
      setLoadingPOs(false);
    }
  };

  const loadShipmentsForPO = async (poId: string) => {
    setSelectedPOForShipment(poId);
    setLoadingShipments(true);
    try {
      const res = await api.getPOShipments(poId);
      setShipments(res.shipments || []);
    } catch (err: any) {
      console.error('Failed to load shipments', err);
    } finally {
      setLoadingShipments(false);
    }
  };

  const loadDocuments = async (docType = selectedDocType) => {
    setLoadingDocs(true);
    try {
      const res = await api.getDocuments(orgId, docType || undefined);
      setDocuments(res.documents || []);
    } catch (err: any) {
      console.error('Failed to load documents', err);
    } finally {
      setLoadingDocs(false);
    }
  };

  const handleCreateContract = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createContract({
        ...newContractForm,
        buyer_org_id: orgId,
        seller_org_id: newContractForm.seller_org_id || newContractForm.supplier_profile_id,
        contracted_unit_price: Number(newContractForm.contracted_unit_price),
        volume_commitment: Number(newContractForm.volume_commitment),
        discount_percent: Number(newContractForm.discount_percent),
        start_date: new Date(newContractForm.start_date).toISOString(),
        end_date: new Date(newContractForm.end_date).toISOString(),
      });
      setShowCreateContract(false);
      setNotificationMsg({ type: 'success', text: 'Enterprise contract registered & audited successfully.' });
      loadContracts();
    } catch (err: any) {
      setNotificationMsg({ type: 'error', text: err.message || 'Failed to create contract' });
    }
  };

  const handleAdvancePOStatus = async (poId: string, nextStatus: string) => {
    try {
      await api.updatePOLifecycle(poId, {
        new_status: nextStatus,
        reason: `Advancement to ${nextStatus.toUpperCase()} recorded in procurement ledger`,
      });
      setNotificationMsg({ type: 'success', text: `Purchase order updated to: ${nextStatus.toUpperCase()}` });
      loadPurchaseOrders();
    } catch (err: any) {
      setNotificationMsg({ type: 'error', text: err.message || 'Failed to update order status' });
    }
  };

  const handleCreateShipment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!shipmentForm.purchase_order_id) return;
    try {
      await api.createPOShipment(shipmentForm.purchase_order_id, {
        carrier_name: shipmentForm.carrier_name,
        shipping_method: shipmentForm.shipping_method,
        origin_location: shipmentForm.origin_location,
        destination_location: shipmentForm.destination_location,
        quantity_shipped: Number(shipmentForm.quantity_shipped),
        transit_days: Number(shipmentForm.transit_days),
        estimated_delivery_at: new Date(shipmentForm.estimated_delivery_at).toISOString(),
      });
      setShowShipmentModal(false);
      setNotificationMsg({ type: 'success', text: 'Carrier consignment tracking created & dispatched.' });
      loadShipmentsForPO(shipmentForm.purchase_order_id);
      loadPurchaseOrders();
    } catch (err: any) {
      setNotificationMsg({ type: 'error', text: err.message || 'Failed to register shipment' });
    }
  };

  const handleUploadDocument = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.uploadDocument({
        ...docUploadForm,
        org_id: orgId,
      });
      setShowDocUploadModal(false);
      setNotificationMsg({ type: 'success', text: 'Document registered in enterprise vault.' });
      loadDocuments();
    } catch (err: any) {
      setNotificationMsg({ type: 'error', text: err.message || 'Failed to register document' });
    }
  };

  return (
    <div className="space-y-6 animate-fade-in pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white dark:bg-slate-900/60 p-6 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">
              Enterprise Contracts, Orders & Operations
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-mono bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20">
              SUPPLY LEDGER
            </span>
          </div>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Active master service agreements, volume commitments, multi-stage PO state machines, and logistics tracking.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowCreateContract(true)}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-600/20 flex items-center gap-2 transition"
          >
            <span>📜</span> New Master Contract
          </button>
        </div>
      </div>

      {notificationMsg && (
        <div
          className={`p-4 rounded-xl border flex items-center justify-between text-xs ${
            notificationMsg.type === 'success'
              ? 'bg-emerald-50 dark:bg-emerald-500/10 border-emerald-200 dark:border-emerald-500/30 text-emerald-800 dark:text-emerald-300'
              : 'bg-rose-50 dark:bg-rose-500/10 border-rose-200 dark:border-rose-500/30 text-rose-800 dark:text-rose-300'
          }`}
        >
          <div className="flex items-center gap-2">
            <span>{notificationMsg.type === 'success' ? '✅' : '⚠️'}</span>
            <span className="font-medium">{notificationMsg.text}</span>
          </div>
          <button onClick={() => setNotificationMsg(null)} className="text-slate-400 hover:text-slate-700 dark:hover:text-white">
            ✕
          </button>
        </div>
      )}

      {/* Tabs */}
      <div className="flex border-b border-slate-200 dark:border-slate-800 gap-6 text-sm font-medium">
        {[
          { id: 'contracts', label: 'Master Contracts & Commitments', icon: '📄' },
          { id: 'orders', label: 'Purchase Orders & Milestones', icon: '📦' },
          { id: 'shipments', label: 'Carrier Logistics & Transit', icon: '🚚' },
          { id: 'documents', label: 'Document Vault', icon: '🔐' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id as any)}
            className={`pb-3.5 flex items-center gap-2 transition-all relative ${
              activeTab === t.id
                ? 'text-indigo-600 dark:text-indigo-400 font-semibold border-b-2 border-indigo-600 dark:border-indigo-500'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
            }`}
          >
            <span>{t.icon}</span>
            <span>{t.label}</span>
          </button>
        ))}
      </div>

      {/* TAB 1: MASTER CONTRACTS */}
      {activeTab === 'contracts' && (
        <div className="space-y-4">
          {loadingContracts ? (
            <div className="p-12 text-center text-slate-500 text-sm">Loading enterprise contracts...</div>
          ) : contracts.length === 0 ? (
            <div className="p-12 text-center text-slate-500 text-sm border border-slate-200 dark:border-slate-800 rounded-2xl bg-white dark:bg-slate-900/30">
              No contracts found for this organization.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {contracts.map((c) => {
                const isExpiring = c.status === 'expiring_soon';
                const isExpired = c.status === 'expired';
                const statusBadge = isExpired
                  ? 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/30'
                  : isExpiring
                  ? 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30'
                  : 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30';

                return (
                  <div
                    key={c.id}
                    className="p-5 rounded-2xl bg-white dark:bg-slate-900/40 border border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 transition space-y-4 shadow-sm"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-xs font-bold text-indigo-600 dark:text-indigo-400">{c.contract_number}</span>
                          <span className={`text-[10px] uppercase font-mono px-2 py-0.5 rounded-full border ${statusBadge}`}>
                            {c.status.replace('_', ' ')}
                          </span>
                        </div>
                        <h3 className="text-base font-bold text-slate-900 dark:text-white mt-1">{c.title}</h3>
                        <p className="text-xs text-slate-600 dark:text-slate-400">
                          Supplier: <strong className="text-slate-900 dark:text-slate-200">{c.supplier_name}</strong> • Item:{' '}
                          <strong className="text-slate-900 dark:text-slate-200">{c.component_name}</strong>
                        </p>
                      </div>

                      <div className="text-right">
                        <div className="text-xs text-slate-500 dark:text-slate-400 font-mono">Contracted Unit Price</div>
                        <div className="text-lg font-bold text-emerald-600 dark:text-emerald-400 font-mono">₹{c.contracted_unit_price}</div>
                        {c.discount_percent > 0 && (
                          <div className="text-[10px] text-indigo-600 dark:text-indigo-400 font-mono">{c.discount_percent}% tier discount</div>
                        )}
                      </div>
                    </div>

                    {/* Volume Commitment Progress */}
                    <div className="space-y-1.5 bg-slate-50 dark:bg-slate-950/50 p-3 rounded-xl border border-slate-200 dark:border-slate-800/80">
                      <div className="flex justify-between text-xs font-mono">
                        <span className="text-slate-600 dark:text-slate-400">Volume Commitment Fulfillment</span>
                        <span className="text-slate-900 dark:text-white font-bold">
                          {c.fulfilled_volume.toLocaleString()} / {c.volume_commitment.toLocaleString()} units (
                          {c.fulfillment_percent}%)
                        </span>
                      </div>
                      <div className="w-full bg-slate-200 dark:bg-slate-800 h-2 rounded-full overflow-hidden">
                        <div
                          className="bg-gradient-to-r from-indigo-500 to-emerald-400 h-full rounded-full transition-all duration-500"
                          style={{ width: `${Math.min(100, c.fulfillment_percent)}%` }}
                        />
                      </div>
                    </div>

                    {/* Terms & Expiration Alert */}
                    <div className="grid grid-cols-2 gap-2 text-xs text-slate-600 dark:text-slate-400 font-mono pt-1">
                      <div>Payment: <span className="text-slate-900 dark:text-slate-200">{c.payment_terms}</span></div>
                      <div>Delivery: <span className="text-slate-900 dark:text-slate-200">{c.delivery_terms}</span></div>
                      <div>
                        Valid Through:{' '}
                        <span className="text-slate-900 dark:text-slate-200">{new Date(c.end_date).toLocaleDateString()}</span>
                      </div>
                      <div>
                        Days Remaining:{' '}
                        <span className={c.days_until_expiry <= 30 ? 'text-amber-600 dark:text-amber-400 font-bold' : 'text-slate-900 dark:text-slate-200'}>
                          {c.days_until_expiry} days
                        </span>
                      </div>
                    </div>

                    {isExpiring && (
                      <div className="p-2.5 rounded-lg bg-amber-50 dark:bg-amber-500/10 border border-amber-200 dark:border-amber-500/20 text-amber-800 dark:text-amber-300 text-xs flex items-center gap-2">
                        <span>⚠️</span>
                        <span>Contract expiring within 30 days. Renewal or RFQ negotiation recommended.</span>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: PURCHASE ORDERS */}
      {activeTab === 'orders' && (
        <div className="space-y-4">
          {loadingPOs ? (
            <div className="p-12 text-center text-slate-500 text-sm">Loading purchase orders...</div>
          ) : purchaseOrders.length === 0 ? (
            <div className="p-12 text-center text-slate-500 text-sm border border-slate-200 dark:border-slate-800 rounded-2xl bg-white dark:bg-slate-900/30">
              No purchase orders recorded.
            </div>
          ) : (
            <div className="overflow-x-auto border border-slate-200 dark:border-slate-800 rounded-2xl bg-white dark:bg-slate-900/40 shadow-sm">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-950/80 text-slate-500 dark:text-slate-400 uppercase text-[10px] font-mono border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="p-3">PO Number</th>
                    <th className="p-3">Component / Spec</th>
                    <th className="p-3">Quantity & Price</th>
                    <th className="p-3">Total Landed Amount</th>
                    <th className="p-3">Lifecycle Milestone</th>
                    <th className="p-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800/60">
                  {purchaseOrders.map((po) => {
                    const status = po.status;
                    const statusColor =
                      status === 'delivered'
                        ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30'
                        : status === 'in_transit'
                        ? 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/30'
                        : status === 'acknowledged'
                        ? 'bg-purple-500/10 text-purple-600 dark:text-purple-400 border-purple-500/30'
                        : status === 'approved'
                        ? 'bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border-indigo-500/30'
                        : 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30';

                    return (
                      <tr key={po.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/20 transition-colors">
                        <td className="p-3">
                          <div className="font-bold text-slate-900 dark:text-white font-mono">{po.po_number || `PO-${po.id.slice(0, 8)}`}</div>
                          <div className="text-[11px] text-slate-500 dark:text-slate-400">{new Date(po.created_at).toLocaleDateString()}</div>
                        </td>
                        <td className="p-3">
                          <div className="font-semibold text-slate-800 dark:text-slate-200">{po.component_name || 'Component'}</div>
                          <div className="text-[11px] text-slate-500">{po.buyer_organization_name || 'Buyer Org'}</div>
                        </td>
                        <td className="p-3 font-mono">
                          <div className="text-slate-900 dark:text-white font-medium">{po.quantity?.toLocaleString()} units</div>
                          <div className="text-[11px] text-slate-500 dark:text-slate-400">@ ₹{po.unit_price} / unit</div>
                        </td>
                        <td className="p-3 font-mono">
                          <div className="font-bold text-emerald-600 dark:text-emerald-400">
                            ₹{(po.total_amount || po.quantity * po.unit_price).toLocaleString()}
                          </div>
                          <div className="text-[10px] text-slate-400 dark:text-slate-500">Tax & Logistics included</div>
                        </td>
                        <td className="p-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-mono uppercase font-bold border ${statusColor}`}>
                            {status.replace('_', ' ')}
                          </span>
                        </td>
                        <td className="p-3 text-right">
                          <div className="flex items-center justify-end gap-2">
                            {status === 'approved' && (
                              <button
                                onClick={() => handleAdvancePOStatus(po.id, 'acknowledged')}
                                className="px-2.5 py-1 rounded bg-purple-600/20 hover:bg-purple-600/30 text-purple-600 dark:text-purple-300 text-[11px] font-semibold border border-purple-500/30 transition"
                              >
                                Acknowledge
                              </button>
                            )}
                            {status === 'acknowledged' && (
                              <button
                                onClick={() => {
                                  setShipmentForm((prev) => ({
                                    ...prev,
                                    purchase_order_id: po.id,
                                    quantity_shipped: po.quantity,
                                  }));
                                  setShowShipmentModal(true);
                                }}
                                className="px-2.5 py-1 rounded bg-blue-600/20 hover:bg-blue-600/30 text-blue-600 dark:text-blue-300 text-[11px] font-semibold border border-blue-500/30 transition"
                              >
                                Dispatch Consignment
                              </button>
                            )}
                            {status === 'in_transit' && (
                              <button
                                onClick={() => handleAdvancePOStatus(po.id, 'delivered')}
                                className="px-2.5 py-1 rounded bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-600 dark:text-emerald-300 text-[11px] font-semibold border border-emerald-500/30 transition"
                              >
                                Mark Delivered
                              </button>
                            )}
                            <button
                              onClick={() => {
                                setSelectedPOForShipment(po.id);
                                loadShipmentsForPO(po.id);
                                setActiveTab('shipments');
                              }}
                              className="px-2.5 py-1 rounded bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 text-[11px] font-medium border border-slate-300 dark:border-slate-700 transition"
                            >
                              Track
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: CARRIER LOGISTICS & TRANSIT */}
      {activeTab === 'shipments' && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Consignment Carrier Tracking</h3>
              <p className="text-xs text-slate-600 dark:text-slate-400">
                Real-time transit milestones, carrier updates, customs clearance, and SLA delivery tracking.
              </p>
            </div>

            {selectedPOForShipment && (
              <button
                onClick={() => {
                  setShipmentForm((prev) => ({
                    ...prev,
                    purchase_order_id: selectedPOForShipment,
                  }));
                  setShowShipmentModal(true);
                }}
                className="px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-600/20 flex items-center gap-1.5 transition"
              >
                <span>🚚</span> Add Carrier Shipment
              </button>
            )}
          </div>

          {loadingShipments ? (
            <div className="p-12 text-center text-slate-500 text-sm">Loading shipments...</div>
          ) : shipments.length === 0 ? (
            <div className="p-12 text-center text-slate-500 text-sm border border-slate-200 dark:border-slate-800 rounded-2xl bg-white dark:bg-slate-900/30 space-y-2">
              <p>No active carrier shipments found for this purchase order.</p>
              <button
                onClick={() => setShowShipmentModal(true)}
                className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-indigo-600 dark:text-indigo-400 text-xs font-semibold border border-slate-300 dark:border-slate-700 transition"
              >
                Create First Carrier Shipment
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4">
              {shipments.map((s) => (
                <div
                  key={s.id}
                  className="p-5 rounded-2xl bg-white dark:bg-slate-900/40 border border-slate-200 dark:border-slate-800 space-y-4 shadow-sm"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-xl bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-500 dark:text-blue-400 text-lg">
                        ✈️
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-sm font-bold text-slate-900 dark:text-white">{s.tracking_number}</span>
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20 uppercase font-semibold">
                            {s.status.replace('_', ' ')}
                          </span>
                        </div>
                        <div className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
                          Carrier: <strong className="text-slate-900 dark:text-slate-200">{s.carrier_name}</strong> • Mode:{' '}
                          <strong className="text-slate-900 dark:text-slate-200">{s.shipping_method}</strong>
                        </div>
                      </div>
                    </div>

                    <div className="text-right">
                      <div className="text-xs text-slate-500 dark:text-slate-400 font-mono">Shipped Consignment</div>
                      <div className="text-sm font-bold text-emerald-600 dark:text-emerald-400 font-mono">
                        {s.quantity_shipped?.toLocaleString()} units
                      </div>
                    </div>
                  </div>

                  {/* Route & ETA */}
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 bg-slate-50 dark:bg-slate-950/60 p-3 rounded-xl border border-slate-200 dark:border-slate-800/80 text-xs font-mono">
                    <div>
                      <div className="text-[10px] text-slate-500 uppercase">Origin</div>
                      <div className="text-slate-800 dark:text-slate-200 truncate mt-0.5">{s.origin_location}</div>
                    </div>
                    <div>
                      <div className="text-[10px] text-slate-500 uppercase">Destination Hub</div>
                      <div className="text-slate-800 dark:text-slate-200 truncate mt-0.5">{s.destination_location}</div>
                    </div>
                    <div>
                      <div className="text-[10px] text-slate-500 uppercase">Estimated Delivery</div>
                      <div className="text-indigo-600 dark:text-indigo-400 font-bold mt-0.5">
                        {new Date(s.estimated_delivery_at).toLocaleString()}
                      </div>
                    </div>
                  </div>

                  {/* Timeline Events */}
                  {s.tracking_events_json && s.tracking_events_json.length > 0 && (
                    <div className="pt-2 border-t border-slate-200 dark:border-slate-800/80">
                      <div className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-2 font-mono">
                        Carrier Tracking Timeline
                      </div>
                      <div className="space-y-2">
                        {s.tracking_events_json.map((ev, i) => (
                          <div key={i} className="flex items-center gap-3 text-xs">
                            <span className="w-2 h-2 rounded-full bg-indigo-500" />
                            <span className="text-slate-500 font-mono">{new Date(ev.timestamp).toLocaleTimeString()}</span>
                            <span className="font-semibold text-slate-700 dark:text-slate-300">{ev.event}</span>
                            <span className="text-slate-400 dark:text-slate-500 font-mono text-[11px]">• {ev.location}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 4: ENTERPRISE DOCUMENT VAULT */}
      {activeTab === 'documents' && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Enterprise Document Vault</h3>
              <p className="text-xs text-slate-600 dark:text-slate-400">
                Audited ISO certifications, material test reports, master contracts, and signed purchase specifications.
              </p>
            </div>

            <div className="flex items-center gap-2">
              <select
                value={selectedDocType}
                onChange={(e) => {
                  setSelectedDocType(e.target.value);
                  loadDocuments(e.target.value);
                }}
                className="bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-xs text-slate-900 dark:text-white rounded-lg px-3 py-1.5 focus:outline-none focus:border-indigo-500 shadow-sm"
              >
                <option value="">All Document Types</option>
                <option value="certification">Certifications (ISO / RoHS)</option>
                <option value="contract">Master Contracts</option>
                <option value="product_specification">Product Specifications</option>
                <option value="purchase_order">Purchase Orders</option>
                <option value="quotation">Quotations</option>
                <option value="quality_report">Quality Reports</option>
              </select>

              <button
                onClick={() => setShowDocUploadModal(true)}
                className="px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-600/20 flex items-center gap-1.5 transition"
              >
                <span>➕</span> Register Doc
              </button>
            </div>
          </div>

          {loadingDocs ? (
            <div className="p-12 text-center text-slate-500 text-sm">Loading document repository...</div>
          ) : documents.length === 0 ? (
            <div className="p-12 text-center text-slate-500 text-sm border border-slate-200 dark:border-slate-800 rounded-2xl bg-white dark:bg-slate-900/30">
              No documents stored in this vault category.
            </div>
          ) : (
            <div className="overflow-x-auto border border-slate-200 dark:border-slate-800 rounded-2xl bg-white dark:bg-slate-900/40 shadow-sm">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-950/80 text-slate-500 dark:text-slate-400 uppercase text-[10px] font-mono border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="p-3">Document Title</th>
                    <th className="p-3">Classification</th>
                    <th className="p-3">Version</th>
                    <th className="p-3">Access Tier</th>
                    <th className="p-3">Uploaded At</th>
                    <th className="p-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800/60">
                  {documents.map((doc) => (
                    <tr key={doc.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/20 transition-colors">
                      <td className="p-3">
                        <div className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
                          <span>📄</span>
                          <span>{doc.title}</span>
                        </div>
                        <div className="text-[11px] font-mono text-slate-500">{doc.file_url}</div>
                      </td>
                      <td className="p-3 font-mono text-indigo-600 dark:text-indigo-300">
                        {doc.doc_type.replace('_', ' ').toUpperCase()}
                      </td>
                      <td className="p-3 font-mono text-slate-700 dark:text-slate-300">v{doc.version_number}</td>
                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-mono uppercase font-semibold border ${
                          doc.is_confidential
                            ? 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20'
                            : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border-slate-300 dark:border-slate-700'
                        }`}>
                          {doc.is_confidential ? 'CONFIDENTIAL' : 'PUBLIC'}
                        </span>
                      </td>
                      <td className="p-3 font-mono text-slate-500 dark:text-slate-400">
                        {new Date(doc.created_at).toLocaleDateString()}
                      </td>
                      <td className="p-3 text-right">
                        <a
                          href={doc.file_url}
                          target="_blank"
                          rel="noreferrer"
                          className="px-2.5 py-1 rounded bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-indigo-600 dark:text-indigo-300 hover:text-indigo-800 dark:hover:text-white text-[11px] font-medium border border-slate-300 dark:border-slate-700 transition"
                        >
                          View Link
                        </a>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Create Contract Modal */}
      {showCreateContract && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 dark:bg-slate-950/80 backdrop-blur-sm">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl w-full max-w-xl p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Create Enterprise Contract</h3>
              <button onClick={() => setShowCreateContract(false)} className="text-slate-400 hover:text-slate-700 dark:hover:text-white text-sm">
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateContract} className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Contract Number</label>
                  <input
                    type="text"
                    required
                    value={newContractForm.contract_number}
                    onChange={(e) => setNewContractForm({ ...newContractForm, contract_number: e.target.value })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Title</label>
                  <input
                    type="text"
                    required
                    value={newContractForm.title}
                    onChange={(e) => setNewContractForm({ ...newContractForm, title: e.target.value })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Supplier Profile</label>
                  <select
                    value={newContractForm.supplier_profile_id}
                    onChange={(e) => setNewContractForm({ ...newContractForm, supplier_profile_id: e.target.value, seller_org_id: e.target.value })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white focus:outline-none focus:border-indigo-500"
                  >
                    {suppliersList.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name} ({s.tier})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Component</label>
                  <select
                    value={newContractForm.component_id}
                    onChange={(e) => setNewContractForm({ ...newContractForm, component_id: e.target.value })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white focus:outline-none focus:border-indigo-500"
                  >
                    {componentsList.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name} ({c.sku})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Price (₹/unit)</label>
                  <input
                    type="number"
                    required
                    value={newContractForm.contracted_unit_price}
                    onChange={(e) => setNewContractForm({ ...newContractForm, contracted_unit_price: Number(e.target.value) })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Commitment Qty</label>
                  <input
                    type="number"
                    required
                    value={newContractForm.volume_commitment}
                    onChange={(e) => setNewContractForm({ ...newContractForm, volume_commitment: Number(e.target.value) })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Discount %</label>
                  <input
                    type="number"
                    value={newContractForm.discount_percent}
                    onChange={(e) => setNewContractForm({ ...newContractForm, discount_percent: Number(e.target.value) })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Start Date</label>
                  <input
                    type="date"
                    required
                    value={newContractForm.start_date}
                    onChange={(e) => setNewContractForm({ ...newContractForm, start_date: e.target.value })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">End Date</label>
                  <input
                    type="date"
                    required
                    value={newContractForm.end_date}
                    onChange={(e) => setNewContractForm({ ...newContractForm, end_date: e.target.value })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-200 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowCreateContract(false)}
                  className="px-4 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold shadow-lg shadow-indigo-600/20"
                >
                  Commit Contract
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Shipment Modal */}
      {showShipmentModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 dark:bg-slate-950/80 backdrop-blur-sm">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl w-full max-w-lg p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Create Carrier Consignment</h3>
              <button onClick={() => setShowShipmentModal(false)} className="text-slate-400 hover:text-slate-700 dark:hover:text-white text-sm">
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateShipment} className="space-y-3 text-xs">
              <div>
                <label className="text-slate-600 dark:text-slate-400 block mb-1">Carrier Name</label>
                <input
                  type="text"
                  required
                  value={shipmentForm.carrier_name}
                  onChange={(e) => setShipmentForm({ ...shipmentForm, carrier_name: e.target.value })}
                  className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Origin</label>
                  <input
                    type="text"
                    required
                    value={shipmentForm.origin_location}
                    onChange={(e) => setShipmentForm({ ...shipmentForm, origin_location: e.target.value })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Destination</label>
                  <input
                    type="text"
                    required
                    value={shipmentForm.destination_location}
                    onChange={(e) => setShipmentForm({ ...shipmentForm, destination_location: e.target.value })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Quantity Shipped</label>
                  <input
                    type="number"
                    required
                    value={shipmentForm.quantity_shipped}
                    onChange={(e) => setShipmentForm({ ...shipmentForm, quantity_shipped: Number(e.target.value) })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Transit Days</label>
                  <input
                    type="number"
                    required
                    value={shipmentForm.transit_days}
                    onChange={(e) => setShipmentForm({ ...shipmentForm, transit_days: Number(e.target.value) })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-200 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowShipmentModal(false)}
                  className="px-4 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold shadow-lg shadow-indigo-600/20"
                >
                  Dispatch Tracking
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Doc Upload Modal */}
      {showDocUploadModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 dark:bg-slate-950/80 backdrop-blur-sm">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl w-full max-w-lg p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
              <h3 className="text-base font-bold text-slate-900 dark:text-white">Register Document in Vault</h3>
              <button onClick={() => setShowDocUploadModal(false)} className="text-slate-400 hover:text-slate-700 dark:hover:text-white text-sm">
                ✕
              </button>
            </div>

            <form onSubmit={handleUploadDocument} className="space-y-3 text-xs">
              <div>
                <label className="text-slate-600 dark:text-slate-400 block mb-1">Document Title</label>
                <input
                  type="text"
                  required
                  value={docUploadForm.title}
                  onChange={(e) => setDocUploadForm({ ...docUploadForm, title: e.target.value })}
                  className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Document Type</label>
                  <select
                    value={docUploadForm.doc_type}
                    onChange={(e) => setDocUploadForm({ ...docUploadForm, doc_type: e.target.value })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white focus:outline-none focus:border-indigo-500"
                  >
                    <option value="certification">Certification</option>
                    <option value="contract">Contract</option>
                    <option value="product_specification">Product Specification</option>
                    <option value="purchase_order">Purchase Order</option>
                    <option value="quotation">Quotation</option>
                    <option value="quality_report">Quality Report</option>
                  </select>
                </div>
                <div>
                  <label className="text-slate-600 dark:text-slate-400 block mb-1">Version Number</label>
                  <input
                    type="number"
                    value={docUploadForm.version_number}
                    onChange={(e) => setDocUploadForm({ ...docUploadForm, version_number: Number(e.target.value) })}
                    className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div>
                <label className="text-slate-600 dark:text-slate-400 block mb-1">File URL / Storage URI</label>
                <input
                  type="text"
                  required
                  value={docUploadForm.file_url}
                  onChange={(e) => setDocUploadForm({ ...docUploadForm, file_url: e.target.value })}
                  className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg p-2 text-slate-900 dark:text-white font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex items-center gap-2 pt-2">
                <input
                  type="checkbox"
                  id="confidential_chk"
                  checked={docUploadForm.is_confidential}
                  onChange={(e) => setDocUploadForm({ ...docUploadForm, is_confidential: e.target.checked })}
                  className="rounded bg-slate-100 dark:bg-slate-800 border-slate-300 dark:border-slate-700 text-indigo-600 focus:ring-0"
                />
                <label htmlFor="confidential_chk" className="text-slate-700 dark:text-slate-300">
                  Mark as Confidential (Restricted to Tenant Organization)
                </label>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-200 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowDocUploadModal(false)}
                  className="px-4 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold shadow-lg shadow-indigo-600/20"
                >
                  Register Document
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
