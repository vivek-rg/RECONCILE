import React from 'react';
import { Supplier } from '../lib/api';
import { DataProvenanceBadge } from './DataProvenanceBadge';

interface SupplierProfileProps {
  supplier: Supplier;
  onClose?: () => void;
}

export const SupplierProfile: React.FC<SupplierProfileProps> = ({
  supplier,
  onClose,
}) => {
  const products = supplier.supplier_products || [];
  const contract = supplier.contract;

  return (
    <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6">
      <div className="flex items-start justify-between pb-4 border-b border-slate-100 dark:border-slate-800">
        <div>
          <div className="flex items-center space-x-2">
            <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">
              {supplier.name}
            </h3>
            <DataProvenanceBadge provenance={supplier.data_provenance} size="md" />
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            {supplier.location} • Coordinates: [{supplier.lat.toFixed(4)}, {supplier.lng.toFixed(4)}]
          </p>
        </div>

        {onClose && (
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            ✕
          </button>
        )}
      </div>

      {/* KPI Metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 my-4">
        <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 text-center">
          <div className="text-[10px] uppercase font-bold text-slate-500">Reliability</div>
          <div className="text-lg font-bold font-mono text-indigo-600 dark:text-indigo-400">
            {(supplier.reliability_score * 100).toFixed(0)}%
          </div>
        </div>
        <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 text-center">
          <div className="text-[10px] uppercase font-bold text-slate-500">Monthly Capacity</div>
          <div className="text-lg font-bold font-mono text-slate-900 dark:text-slate-100">
            {supplier.capacity.toLocaleString()}
          </div>
        </div>
        <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 text-center">
          <div className="text-[10px] uppercase font-bold text-slate-500">Catalog SKUs</div>
          <div className="text-lg font-bold font-mono text-slate-900 dark:text-slate-100">
            {products.length}
          </div>
        </div>
        <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 text-center">
          <div className="text-[10px] uppercase font-bold text-slate-500">Status</div>
          <div className="text-lg font-bold font-mono text-emerald-600 dark:text-emerald-400 uppercase">
            {supplier.status}
          </div>
        </div>
      </div>

      {/* Contract Details */}
      {contract && (
        <div className="mb-4 p-3 rounded-lg bg-indigo-50/50 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900 text-xs">
          <div className="font-bold text-indigo-900 dark:text-indigo-200 mb-1">
            Master Contract Terms (PostgreSQL Master Agreement)
          </div>
          <div className="grid grid-cols-2 gap-2 text-slate-600 dark:text-slate-300 font-mono text-[11px]">
            <div>Min Order Qty: {contract.min_order_qty.toLocaleString()} units</div>
            <div>Max Order Cap: {contract.max_order_qty.toLocaleString()} units</div>
            <div>
              Exclusivity:{' '}
              {contract.exclusivity_terms ? (
                <span className="text-amber-600 dark:text-amber-400 font-semibold">
                  {contract.exclusivity_terms}
                </span>
              ) : (
                'None (Open Sourcing)'
              )}
            </div>
            <div>
              Valid Until: {contract.valid_until ? new Date(contract.valid_until).toLocaleDateString() : 'Active'}
            </div>
          </div>
        </div>
      )}

      {/* Catalog Matrix */}
      {products.length > 0 && (
        <div>
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
            Supplier Product Matrix & Baseline Quotes
          </h4>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 dark:bg-slate-800/40 text-slate-500 font-semibold border-y border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-2 px-3">Product ID</th>
                  <th className="py-2 px-3 text-right">Unit Price</th>
                  <th className="py-2 px-3 text-right">Lead Time</th>
                  <th className="py-2 px-3 text-right">Capacity</th>
                  <th className="py-2 px-3 text-right">MOQ</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-mono">
                {products.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30">
                    <td className="py-2 px-3 text-slate-700 dark:text-slate-300">{p.product_id.slice(0, 8)}</td>
                    <td className="py-2 px-3 text-right font-semibold text-slate-900 dark:text-slate-100">${p.price.toFixed(2)}</td>
                    <td className="py-2 px-3 text-right text-slate-700 dark:text-slate-300">{p.lead_time_days} days</td>
                    <td className="py-2 px-3 text-right text-slate-700 dark:text-slate-300">{p.capacity.toLocaleString()}</td>
                    <td className="py-2 px-3 text-right text-slate-700 dark:text-slate-300">{p.min_order_qty.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default SupplierProfile;
