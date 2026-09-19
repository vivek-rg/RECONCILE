import React, { useState, useEffect } from 'react';
import {
  Cpu,
  CheckCircle2,
  IndianRupee,
  ShieldCheck,
  FileText,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { SellerOverviewData, SellerCatalogItem, SellerOrder } from '../types';

export const SellerWorkspaceView: React.FC = () => {
  const { user } = useAuth();
  const [overview, setOverview] = useState<SellerOverviewData | null>(null);
  const [catalog, setCatalog] = useState<SellerCatalogItem[]>([]);
  const [orders, setOrders] = useState<SellerOrder[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [activeTab, setActiveTab] = useState<'catalog' | 'orders'>('catalog');

  useEffect(() => {
    loadSellerData();
  }, [user]);

  const loadSellerData = async () => {
    try {
      setLoading(true);
      const [overviewData, catalogData, ordersData] = await Promise.all([
        api.getSellerOverview(),
        api.getSellerCatalog(),
        api.getSellerOrders(),
      ]);
      setOverview(overviewData);
      setCatalog(catalogData);
      setOrders(ordersData);
    } catch (err) {
      console.error('Failed to load seller data:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="p-16 text-center text-slate-500 font-mono text-sm animate-pulse">
        Loading private seller workspace and catalog...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-indigo-950 p-6 rounded-2xl border border-slate-700/60 shadow-xl text-white">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-500/20 text-indigo-400 border border-indigo-500/30">
                Supplier Tenant Workspace
              </span>
              <span className="text-xs text-slate-400 font-mono">
                {overview?.seller_organization || user?.organization_name}
              </span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight">Supplier Operations & Commercial Catalog</h1>
            <p className="text-slate-300 text-sm mt-1 max-w-2xl">
              Strictly tenant-isolated workspace. Private internal unit costs and floor margins are never exposed
              to buyer agents or other suppliers.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <div className="px-3 py-1.5 rounded-xl bg-slate-800/80 border border-slate-700 text-xs font-mono">
              <span className="text-slate-400">Reliability Score:</span>{' '}
              <span className="text-emerald-400 font-bold">{overview?.reliability_rating || 96}%</span>
            </div>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Total Commercial Revenue</span>
            <IndianRupee className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-mono font-bold text-slate-900 dark:text-white mt-1">
            ₹{(overview?.total_revenue || 0).toLocaleString()}
          </div>
          <div className="text-[11px] text-emerald-600 dark:text-emerald-400 mt-1">Confirmed Purchase Orders</div>
        </div>

        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Production Capacity</span>
            <Cpu className="w-4 h-4 text-cyan-500" />
          </div>
          <div className="text-2xl font-mono font-bold text-slate-900 dark:text-white mt-1">
            {(overview?.total_monthly_capacity || 0).toLocaleString()} <span className="text-xs font-normal">units/mo</span>
          </div>
          <div className="text-[11px] text-cyan-600 dark:text-cyan-400 mt-1">
            {overview?.capacity_utilization_pct || 0}% Committed
          </div>
        </div>

        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Active RFQs</span>
            <FileText className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="text-2xl font-mono font-bold text-slate-900 dark:text-white mt-1">
            {overview?.pending_rfqs_count || 0}
          </div>
          <div className="text-[11px] text-slate-500 mt-1">Targeted RFQs received</div>
        </div>

        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Submitted Quotations</span>
            <CheckCircle2 className="w-4 h-4 text-purple-500" />
          </div>
          <div className="text-2xl font-mono font-bold text-slate-900 dark:text-white mt-1">
            {overview?.total_quotations_submitted || 0}
          </div>
          <div className="text-[11px] text-purple-600 dark:text-purple-400 mt-1">Generated by Seller Agent</div>
        </div>
      </div>

      {/* Tabs: Private Catalog vs Purchase Orders */}
      <div className="space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-200 dark:border-slate-800 pb-2">
          <button
            onClick={() => setActiveTab('catalog')}
            className={`px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
              activeTab === 'catalog'
                ? 'bg-cyan-500 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900'
            }`}
          >
            Private Product Catalog & Margin Guards
          </button>
          <button
            onClick={() => setActiveTab('orders')}
            className={`px-4 py-2 rounded-lg text-xs font-semibold transition-all ${
              activeTab === 'orders'
                ? 'bg-cyan-500 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900'
            }`}
          >
            Active Purchase Orders ({orders.length})
          </button>
        </div>

        {activeTab === 'catalog' ? (
          <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-bold text-sm text-slate-900 dark:text-white">
                  Catalog Pricing & Capacity Thresholds
                </h3>
                <p className="text-xs text-slate-500">
                  Defines the commercial bounds that your Seller Agent autonomously obeys during RFQs and negotiations
                </p>
              </div>
              <div className="flex items-center gap-1.5 text-xs text-emerald-600 dark:text-emerald-400 font-semibold">
                <ShieldCheck className="w-4 h-4" /> Tenant Isolated
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 uppercase font-mono text-[10px]">
                    <th className="py-2.5 px-3">Product Name</th>
                    <th className="py-2.5 px-3">Public List Price</th>
                    <th className="py-2.5 px-3">Private Unit Cost</th>
                    <th className="py-2.5 px-3">Floor Margin %</th>
                    <th className="py-2.5 px-3">Monthly Capacity</th>
                    <th className="py-2.5 px-3">Lead Time</th>
                    <th className="py-2.5 px-3">MOQ</th>
                    <th className="py-2.5 px-3 text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                  {catalog.map((item) => (
                    <tr key={item.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                      <td className="py-3 px-3">
                        <div className="font-semibold text-slate-900 dark:text-white">{item.component_name}</div>
                        <div className="text-[10px] font-mono text-slate-500">{item.component_sku}</div>
                      </td>
                      <td className="py-3 px-3 font-mono font-bold text-slate-900 dark:text-white">
                        ₹{item.unit_price}
                      </td>
                      <td className="py-3 px-3 font-mono text-rose-600 dark:text-rose-400 font-semibold">
                        ₹{item.internal_unit_cost || (item.unit_price * 0.82).toFixed(2)}
                      </td>
                      <td className="py-3 px-3 font-mono text-indigo-600 dark:text-indigo-400 font-bold">
                        {item.floor_margin_percent || 12.0}%
                      </td>
                      <td className="py-3 px-3 font-mono">{item.monthly_capacity.toLocaleString()} /mo</td>
                      <td className="py-3 px-3 font-mono">{item.lead_time_days} days</td>
                      <td className="py-3 px-3 font-mono">{item.min_order_qty.toLocaleString()}</td>
                      <td className="py-3 px-3 text-right">
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                          Active
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
            <h3 className="font-bold text-sm text-slate-900 dark:text-white">
              Incoming Buyer Purchase Orders
            </h3>

            {orders.length === 0 ? (
              <div className="p-8 text-center text-slate-500 text-xs border border-dashed rounded-xl">
                No active orders for this organization.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 uppercase font-mono text-[10px]">
                      <th className="py-2.5 px-3">PO Number</th>
                      <th className="py-2.5 px-3">Buyer Organization</th>
                      <th className="py-2.5 px-3">Component</th>
                      <th className="py-2.5 px-3">Quantity</th>
                      <th className="py-2.5 px-3">Unit Price</th>
                      <th className="py-2.5 px-3">Total Amount</th>
                      <th className="py-2.5 px-3 text-right">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                    {orders.map((order) => (
                      <tr key={order.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                        <td className="py-3 px-3 font-mono font-bold text-slate-900 dark:text-white">
                          {order.po_number}
                        </td>
                        <td className="py-3 px-3 text-slate-700 dark:text-slate-300">
                          {order.buyer_organization_name}
                        </td>
                        <td className="py-3 px-3 font-medium text-slate-900 dark:text-white">
                          {order.component_name}
                        </td>
                        <td className="py-3 px-3 font-mono">{order.quantity.toLocaleString()}</td>
                        <td className="py-3 px-3 font-mono">₹{order.unit_price}</td>
                        <td className="py-3 px-3 font-mono font-bold text-emerald-600 dark:text-emerald-400">
                          ₹{order.total_amount.toLocaleString()}
                        </td>
                        <td className="py-3 px-3 text-right">
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-cyan-500/15 text-cyan-600 dark:text-cyan-400">
                            {order.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
