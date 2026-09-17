import React, { useEffect, useState } from 'react';
import { api, Supplier } from '../lib/api';
import { DataProvenanceBadge } from '../components/DataProvenanceBadge';
import { SupplierProfile } from '../components/SupplierProfile';

export const Suppliers: React.FC = () => {
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [filteredSuppliers, setFilteredSuppliers] = useState<Supplier[]>([]);
  const [selectedSupplier, setSelectedSupplier] = useState<Supplier | null>(null);
  const [filterProvenance, setFilterProvenance] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [_loading, setLoading] = useState(true);

  const loadSuppliers = async () => {
    try {
      const data = await api.getSuppliers();
      setSuppliers(data);
      setFilteredSuppliers(data);
    } catch (err) {
      console.error('Failed loading suppliers:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSuppliers();
  }, []);

  useEffect(() => {
    let list = [...suppliers];
    if (filterProvenance !== 'all') {
      list = list.filter((s) => s.data_provenance === filterProvenance);
    }
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      list = list.filter((s) => s.name.toLowerCase().includes(q) || s.location.toLowerCase().includes(q));
    }
    setFilteredSuppliers(list);
  }, [filterProvenance, searchQuery, suppliers]);

  return (
    <div className="space-y-6">
      {/* Header and Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
            Supplier Directory & Catalog Network
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Normalized suppliers with explicit data provenance labels, capacity caps, and contracts
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <input
            type="text"
            placeholder="Search suppliers or location..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="px-3.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />

          <select
            value={filterProvenance}
            onChange={(e) => setFilterProvenance(e.target.value)}
            className="px-3 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono"
          >
            <option value="all">All Provenance ({suppliers.length})</option>
            <option value="real_pilot">REAL_PILOT</option>
            <option value="synthetic">SYNTHETIC</option>
          </select>
        </div>
      </div>

      {/* Main Grid & Detail Split */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className={selectedSupplier ? 'lg:col-span-2' : 'lg:col-span-3'}>
          <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 font-semibold border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Supplier Name</th>
                    <th className="py-3 px-4">Location</th>
                    <th className="py-3 px-4 text-center">Provenance</th>
                    <th className="py-3 px-4 text-right">Reliability</th>
                    <th className="py-3 px-4 text-right">Monthly Capacity</th>
                    <th className="py-3 px-4 text-center">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {filteredSuppliers.map((supp) => (
                    <tr
                      key={supp.id}
                      onClick={() => setSelectedSupplier(supp)}
                      className={`cursor-pointer transition-colors ${
                        selectedSupplier?.id === supp.id
                          ? 'bg-indigo-50/60 dark:bg-indigo-950/40'
                          : 'hover:bg-slate-50/70 dark:hover:bg-slate-800/30'
                      }`}
                    >
                      <td className="py-3 px-4 font-semibold text-slate-900 dark:text-slate-100">
                        {supp.name}
                      </td>
                      <td className="py-3 px-4 text-slate-600 dark:text-slate-400 font-mono text-[11px]">
                        {supp.location}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <DataProvenanceBadge provenance={supp.data_provenance} size="sm" />
                      </td>
                      <td className="py-3 px-4 text-right font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                        {(supp.reliability_score * 100).toFixed(0)}%
                      </td>
                      <td className="py-3 px-4 text-right font-mono text-slate-700 dark:text-slate-300">
                        {supp.capacity.toLocaleString()} units
                      </td>
                      <td className="py-3 px-4 text-center">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setSelectedSupplier(supp);
                          }}
                          className="px-2 py-1 text-[11px] font-semibold text-indigo-600 hover:text-indigo-800 dark:text-indigo-400 dark:hover:text-indigo-300"
                        >
                          Inspect →
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Side Panel: Selected Supplier Profile */}
        {selectedSupplier && (
          <div className="lg:col-span-1">
            <SupplierProfile
              supplier={selectedSupplier}
              onClose={() => setSelectedSupplier(null)}
            />
          </div>
        )}
      </div>
    </div>
  );
};

export default Suppliers;
