import React, { useState, useEffect } from 'react';
import {
  Building2,
  MapPin,
  Truck,
  Plus,
  Trash2,
  CheckCircle2,
  AlertCircle,
  Clock,
  ShieldCheck,
  RefreshCw,
  Compass,
  Phone,
  User,
  Star,
} from 'lucide-react';
import { api } from '../api/client';
import { InfoTooltip } from '../components/InfoTooltip';
import {
  BuyerProfileResponse,
  BuyerDeliveryDestination,
  IndianState,
} from '../types';

export const BuyerProfileSettingsView: React.FC = () => {
  const [profile, setProfile] = useState<BuyerProfileResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);

  // Cascading states data
  const [states, setStates] = useState<IndianState[]>([]);
  const [cityOptions, setCityOptions] = useState<string[]>([]);

  // Registered Office Form State
  const [legalName, setLegalName] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [regAddressLine1, setRegAddressLine1] = useState('');
  const [regAddressLine2, setRegAddressLine2] = useState('');
  const [regState, setRegState] = useState('');
  const [regCity, setRegCity] = useState('');
  const [regPinCode, setRegPinCode] = useState('');
  const [pinValidationResult, setPinValidationResult] = useState<{
    valid: boolean;
    issues: string[];
    lat?: number;
    lng?: number;
  } | null>(null);

  // Logistics Preferences Form State
  const [defaultFreightMode, setDefaultFreightMode] = useState('road_express');
  const [receivingBufferDays, setReceivingBufferDays] = useState(1);
  const [businessDaysOnly, setBusinessDaysOnly] = useState(true);
  const [transitInsurance, setTransitInsurance] = useState(true);
  const [maxLeadTimeDays, setMaxLeadTimeDays] = useState(21);

  // Modal State for Adding / Editing Destination Hub
  const [showDestModal, setShowDestModal] = useState(false);
  const [editingDestId, setEditingDestId] = useState<string | null>(null);
  const [destName, setDestName] = useState('');
  const [destHubType, setDestHubType] = useState('assembly_plant');
  const [destAddress, setDestAddress] = useState('');
  const [destState, setDestState] = useState('Karnataka');
  const [destCity, setDestCity] = useState('Bengaluru');
  const [destPin, setDestPin] = useState('');
  const [destContactPerson, setDestContactPerson] = useState('');
  const [destContactPhone, setDestContactPhone] = useState('');
  const [destContactEmail, setDestContactEmail] = useState('');
  const [destReceivingHours, setDestReceivingHours] = useState('08:00 - 20:00 IST (Mon-Sat)');
  const [destModalError, setDestModalError] = useState<string | null>(null);

  // Load States list and Profile
  useEffect(() => {
    loadStatesAndProfile();
  }, []);

  const loadStatesAndProfile = async () => {
    setLoading(true);
    setError(null);
    try {
      const [statesData, profileData] = await Promise.all([
        api.getIndiaStates(),
        api.getBuyerProfile(),
      ]);
      setStates(statesData);
      setProfile(profileData);

      // Hydrate forms
      setLegalName(profileData.legal_name || '');
      setDisplayName(profileData.display_name || '');
      setRegAddressLine1(profileData.registered_office?.address_line1 || '');
      setRegAddressLine2(profileData.registered_office?.address_line2 || '');
      setRegState(profileData.registered_office?.state || 'Karnataka');
      setRegCity(profileData.registered_office?.city || 'Bengaluru');
      setRegPinCode(profileData.registered_office?.pin_code || '560100');

      if (profileData.logistics_preferences) {
        setDefaultFreightMode(profileData.logistics_preferences.default_freight_mode || 'road_express');
        setReceivingBufferDays(profileData.logistics_preferences.receiving_buffer_days ?? 1);
        setBusinessDaysOnly(profileData.logistics_preferences.business_days_only ?? true);
        setTransitInsurance(profileData.logistics_preferences.transit_insurance_required ?? true);
        setMaxLeadTimeDays(profileData.logistics_preferences.max_acceptable_lead_time_days ?? 21);
      }

      // Load cities for the initial state
      if (profileData.registered_office?.state) {
        loadCities(profileData.registered_office.state);
      }
    } catch (err: any) {
      setError(`Failed to load buyer organization settings: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const loadCities = async (stateName: string) => {
    try {
      const cities = await api.getIndiaCities(stateName);
      setCityOptions(cities);
    } catch (e) {
      console.warn('Failed to load cities for state', stateName);
    }
  };

  const handleStateChange = (newState: string) => {
    setRegState(newState);
    setHasUnsavedChanges(true);
    loadCities(newState);
    setRegCity('');
    validatePin(regPinCode, newState, '');
  };

  const handlePinChange = (newPin: string) => {
    setRegPinCode(newPin);
    setHasUnsavedChanges(true);
    if (newPin.length === 6) {
      validatePin(newPin, regState, regCity);
    } else {
      setPinValidationResult(null);
    }
  };

  const validatePin = async (pin: string, state: string, city: string) => {
    if (!pin || pin.length !== 6) return;
    try {
      const res = await api.validateIndiaLocation({
        pin_code: pin,
        state: state,
        city: city || 'Unknown',
      });
      setPinValidationResult({
        valid: res.valid,
        issues: res.issues,
        lat: res.coordinates?.lat,
        lng: res.coordinates?.lng,
      });
    } catch (err) {
      setPinValidationResult({
        valid: false,
        issues: ['Unable to validate PIN code against Indian postal directory'],
      });
    }
  };

  const handleSaveProfile = async () => {
    setSaving(true);
    setError(null);
    setSuccessMessage(null);
    try {
      const payload = {
        legal_name: legalName,
        display_name: displayName,
        registered_office: {
          address_line1: regAddressLine1,
          address_line2: regAddressLine2,
          city: regCity,
          state: regState,
          pin_code: regPinCode,
          country: 'India',
        },
        logistics_preferences: {
          default_freight_mode: defaultFreightMode,
          receiving_buffer_days: Number(receivingBufferDays),
          business_days_only: businessDaysOnly,
          transit_insurance_required: transitInsurance,
          max_acceptable_lead_time_days: Number(maxLeadTimeDays),
        },
      };

      const res = await api.updateBuyerProfile(payload);
      setProfile(res.profile);
      setHasUnsavedChanges(false);
      setSuccessMessage('Organization profile and logistics preferences saved to Supabase successfully.');
      setTimeout(() => setSuccessMessage(null), 4000);
    } catch (err: any) {
      setError(`Save error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleSetDefaultDestination = async (destId: string) => {
    try {
      await api.setDefaultDeliveryDestination(destId);
      await loadStatesAndProfile();
      setSuccessMessage('Default delivery destination updated. Subsequent sourcing searches will prioritize this hub.');
      setTimeout(() => setSuccessMessage(null), 4000);
    } catch (err: any) {
      setError(`Failed to set default destination: ${err.message}`);
    }
  };

  const handleDeleteDestination = async (destId: string) => {
    if (!confirm('Are you sure you want to remove this delivery facility from your network?')) return;
    try {
      await api.deleteDeliveryDestination(destId);
      await loadStatesAndProfile();
      setSuccessMessage('Delivery destination removed from enterprise network.');
      setTimeout(() => setSuccessMessage(null), 4000);
    } catch (err: any) {
      setError(`Failed to delete destination: ${err.message}`);
    }
  };

  const openAddModal = () => {
    setEditingDestId(null);
    setDestName('');
    setDestHubType('assembly_plant');
    setDestAddress('');
    setDestState('Karnataka');
    setDestCity('Bengaluru');
    setDestPin('');
    setDestContactPerson('');
    setDestContactPhone('');
    setDestContactEmail('');
    setDestReceivingHours('08:00 - 20:00 IST (Mon-Sat)');
    setDestModalError(null);
    setShowDestModal(true);
  };

  const openEditModal = (dest: BuyerDeliveryDestination) => {
    setEditingDestId(dest.id);
    setDestName(dest.name);
    setDestHubType(dest.hub_type || 'assembly_plant');
    setDestAddress(dest.address_line1);
    setDestState(dest.state);
    setDestCity(dest.city);
    setDestPin(dest.pin_code);
    setDestContactPerson(dest.contact_person || '');
    setDestContactPhone(dest.contact_phone || '');
    setDestContactEmail(dest.contact_email || '');
    setDestReceivingHours(dest.receiving_hours || '08:00 - 20:00 IST (Mon-Sat)');
    setDestModalError(null);
    setShowDestModal(true);
  };

  const handleSaveDestinationModal = async (e: React.FormEvent) => {
    e.preventDefault();
    setDestModalError(null);

    if (!destName.trim()) {
      setDestModalError('Facility name is required');
      return;
    }
    if (!/^[1-9][0-9]{5}$/.test(destPin.trim())) {
      setDestModalError('Please enter a valid 6-digit Indian PIN code (e.g. 560100)');
      return;
    }

    try {
      const payload = {
        name: destName.trim(),
        hub_type: destHubType,
        address_line1: destAddress.trim(),
        city: destCity.trim(),
        state: destState,
        pin_code: destPin.trim(),
        country: 'India',
        contact_person: destContactPerson.trim(),
        contact_phone: destContactPhone.trim(),
        contact_email: destContactEmail.trim(),
        receiving_hours: destReceivingHours.trim(),
        business_days_only: true,
        transit_insurance_required: true,
      };

      if (editingDestId) {
        await api.updateDeliveryDestination(editingDestId, payload);
      } else {
        await api.addDeliveryDestination(payload);
      }

      setShowDestModal(false);
      await loadStatesAndProfile();
      setSuccessMessage(`Delivery facility ${editingDestId ? 'updated' : 'added'} successfully.`);
      setTimeout(() => setSuccessMessage(null), 4000);
    } catch (err: any) {
      setDestModalError(err.message);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-slate-500">
        <RefreshCw className="w-8 h-8 animate-spin text-sky-600 mb-3" />
        <span className="text-sm font-medium">Loading buyer organization and logistics configuration...</span>
      </div>
    );
  }

  return (
    <div className="space-y-8 pb-12 max-w-6xl mx-auto">
      {/* Page Header with Apple-like minimalism */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Buyer Profile & Delivery Hubs
            </h1>
            <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
              <ShieldCheck className="w-3.5 h-3.5" />
              India Tenant
            </span>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Manage your legal entity credentials, registered office, and multi-hub Indian logistics delivery destinations.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {hasUnsavedChanges && (
            <span className="text-xs font-medium text-amber-700 bg-amber-50 px-3 py-1.5 rounded-lg border border-amber-200 animate-pulse">
              Unsaved changes pending
            </span>
          )}
          <button
            onClick={handleSaveProfile}
            disabled={saving || !hasUnsavedChanges}
            className="flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold bg-sky-600 text-white hover:bg-sky-700 active:bg-sky-800 disabled:opacity-40 disabled:cursor-not-allowed transition shadow-sm"
          >
            {saving ? <RefreshCw className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
            <span>Save Profile</span>
          </button>
        </div>
      </div>

      {/* Alerts */}
      {error && (
        <div className="flex items-start gap-3 p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-sm">
          <AlertCircle className="w-5 h-5 shrink-0 text-rose-600 mt-0.5" />
          <div className="flex-1">{error}</div>
        </div>
      )}

      {successMessage && (
        <div className="flex items-start gap-3 p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">
          <CheckCircle2 className="w-5 h-5 shrink-0 text-emerald-600 mt-0.5" />
          <div className="flex-1">{successMessage}</div>
        </div>
      )}

      {/* SECTION 1: Legal Entity & Registered Office */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="p-6 border-b border-slate-100 bg-slate-50/50 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-sky-50 text-sky-600 flex items-center justify-center border border-sky-100">
              <Building2 className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-base font-semibold text-slate-900">Legal Entity & Registered Office</h2>
                <InfoTooltip
                  title="Registered Office"
                  description="Official corporate registration address recorded with the Ministry of Corporate Affairs (MCA) in India."
                  formula="MCA Filing Record • Form INC-22"
                  source="Supabase organizations table (tenant-isolated)"
                  provenance="Authoritative Corporate Record"
                />
              </div>
              <p className="text-xs text-slate-500">Corporate identity and legal correspondence address in India</p>
            </div>
          </div>
          <div className="text-right">
            <span className="text-[11px] font-mono text-slate-400">Country of Incorporation</span>
            <div className="text-xs font-semibold text-slate-800">Republic of India (IN)</div>
          </div>
        </div>

        <div className="p-6 space-y-6">
          {/* Row 1: Legal Name, Display Name, CIN, GSTIN */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Legal Registered Name
              </label>
              <input
                type="text"
                value={legalName}
                onChange={(e) => {
                  setLegalName(e.target.value);
                  setHasUnsavedChanges(true);
                }}
                className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition"
                placeholder="e.g. Apex Mobile Technologies India Pvt. Ltd."
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Display / Brand Name
              </label>
              <input
                type="text"
                value={displayName}
                onChange={(e) => {
                  setDisplayName(e.target.value);
                  setHasUnsavedChanges(true);
                }}
                className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition"
                placeholder="e.g. Apex Mobile India"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Corporate ID (CIN)
              </label>
              <input
                type="text"
                value={profile?.cin || 'U32109KA2021PTC148920'}
                disabled
                className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-slate-50 font-mono text-slate-600 cursor-not-allowed"
                title="CIN is authoritative and assigned by Registrar of Companies (RoC)"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                GSTIN (Tax Identifier)
              </label>
              <input
                type="text"
                value={profile?.gstin || '29AABCA1234F1Z5'}
                disabled
                className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-slate-50 font-mono text-slate-600 cursor-not-allowed"
                title="Primary GSTIN linked to registered office state"
              />
            </div>
          </div>

          {/* Row 2: Registered Address Line 1 & 2 */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Registered Street Address Line 1
              </label>
              <input
                type="text"
                value={regAddressLine1}
                onChange={(e) => {
                  setRegAddressLine1(e.target.value);
                  setHasUnsavedChanges(true);
                }}
                className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition"
                placeholder="e.g. Plot No. 42, Electronic City Phase 1, Hosur Road"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Address Line 2 (Optional)
              </label>
              <input
                type="text"
                value={regAddressLine2}
                onChange={(e) => {
                  setRegAddressLine2(e.target.value);
                  setHasUnsavedChanges(true);
                }}
                className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition"
                placeholder="e.g. Tech Park Tower B, 4th Floor"
              />
            </div>
          </div>

          {/* Row 3: Cascading State -> City -> PIN Code */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                State / Union Territory (28 States + 8 UTs)
              </label>
              <select
                value={regState}
                onChange={(e) => handleStateChange(e.target.value)}
                className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition font-medium"
              >
                {states.map((st) => (
                  <option key={st.code} value={st.name}>
                    {st.name} ({st.type === 'Union Territory' ? 'UT' : 'State'})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                City / Industrial Hub
              </label>
              {cityOptions.length > 0 ? (
                <select
                  value={regCity}
                  onChange={(e) => {
                    setRegCity(e.target.value);
                    setHasUnsavedChanges(true);
                    validatePin(regPinCode, regState, e.target.value);
                  }}
                  className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition"
                >
                  <option value="">Select city...</option>
                  {cityOptions.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              ) : (
                <input
                  type="text"
                  value={regCity}
                  onChange={(e) => {
                    setRegCity(e.target.value);
                    setHasUnsavedChanges(true);
                  }}
                  className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition"
                  placeholder="e.g. Bengaluru"
                />
              )}
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="block text-xs font-semibold text-slate-700">
                  Indian PIN Code (6 Digits)
                </label>
                {pinValidationResult?.valid && (
                  <span className="text-[11px] font-semibold text-emerald-600 flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Valid
                  </span>
                )}
              </div>
              <input
                type="text"
                maxLength={6}
                value={regPinCode}
                onChange={(e) => handlePinChange(e.target.value.replace(/\D/g, ''))}
                className={`w-full px-3.5 py-2 text-sm font-mono rounded-xl border transition ${
                  pinValidationResult && !pinValidationResult.valid
                    ? 'border-rose-400 focus:ring-rose-500/20 focus:border-rose-500'
                    : 'border-slate-200 focus:ring-sky-500/20 focus:border-sky-500'
                }`}
                placeholder="e.g. 560100"
              />
              {pinValidationResult && !pinValidationResult.valid && (
                <div className="text-[11px] text-rose-600 mt-1">
                  {pinValidationResult.issues.join('; ')}
                </div>
              )}
            </div>
          </div>

          {/* Coordinates & Provenance Info Box */}
          <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-600">
            <div className="flex items-center gap-2">
              <Compass className="w-4 h-4 text-slate-400" />
              <span>Resolved Geocoordinates:</span>
              <span className="font-mono font-medium text-slate-800">
                {profile?.registered_office?.latitude?.toFixed(4) || '12.8452'}° N,{' '}
                {profile?.registered_office?.longitude?.toFixed(4) || '77.6602'}° E
              </span>
            </div>
            <div className="flex items-center gap-2 text-slate-500">
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
              <span>Indian Postal Circle Registry & PIN Master</span>
            </div>
          </div>
        </div>
      </div>

      {/* SECTION 2: Multi-Hub Delivery Destinations */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="p-6 border-b border-slate-100 bg-slate-50/50 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center border border-indigo-100">
              <MapPin className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-base font-semibold text-slate-900">Delivery Facilities & Inbound Hubs</h2>
                <InfoTooltip
                  title="Delivery Destinations"
                  description="Physical assembly plants and logistics warehouses where suppliers deliver smartphone BOM consignments. Sourcing engine calculates highway road transit and MCDA rankings based on the active destination."
                  formula="Corridor Distance (km) × 1.28 Winding Factor ÷ 450 km/day"
                  source="Supabase organizations.settings_json.delivery_destinations"
                  provenance="Buyer Configured Network"
                />
              </div>
              <p className="text-xs text-slate-500">
                Active receiving facilities across Indian manufacturing corridors
              </p>
            </div>
          </div>

          <button
            onClick={openAddModal}
            className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-indigo-600 text-white hover:bg-indigo-700 transition shadow-sm self-start sm:self-auto"
          >
            <Plus className="w-4 h-4" />
            <span>Add Delivery Facility</span>
          </button>
        </div>

        {/* Destination Cards / Table */}
        <div className="divide-y divide-slate-100">
          {(profile?.delivery_destinations || []).map((dest) => {
            const isDefault = dest.is_default;
            return (
              <div
                key={dest.id}
                className={`p-6 transition hover:bg-slate-50/70 flex flex-col lg:flex-row lg:items-center justify-between gap-5 ${
                  isDefault ? 'bg-sky-50/30' : ''
                }`}
              >
                <div className="space-y-2 flex-1">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <h3 className="text-sm font-bold text-slate-900">{dest.name}</h3>
                    {isDefault ? (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-sky-100 text-sky-800 border border-sky-300">
                        <Star className="w-3 h-3 fill-sky-600 text-sky-600" />
                        Default Sourcing Hub
                      </span>
                    ) : (
                      <button
                        onClick={() => handleSetDefaultDestination(dest.id)}
                        className="text-[11px] font-semibold text-slate-500 hover:text-sky-600 hover:underline cursor-pointer"
                      >
                        Set as Default
                      </button>
                    )}
                    <span className="px-2 py-0.5 rounded text-[11px] font-mono bg-slate-100 text-slate-600 border border-slate-200">
                      {dest.hub_type || 'Assembly Facility'}
                    </span>
                  </div>

                  <div className="text-xs text-slate-600 flex items-start gap-1.5">
                    <MapPin className="w-3.5 h-3.5 text-slate-400 mt-0.5 shrink-0" />
                    <span>
                      {dest.address_line1}, {dest.city}, {dest.state} — PIN {dest.pin_code}, India
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center gap-4 text-[11px] text-slate-500 pt-1">
                    <span className="flex items-center gap-1">
                      <Compass className="w-3.5 h-3.5 text-slate-400" />
                      GPS: {dest.latitude.toFixed(4)}° N, {dest.longitude.toFixed(4)}° E
                    </span>
                    {dest.contact_person && (
                      <span className="flex items-center gap-1">
                        <User className="w-3.5 h-3.5 text-slate-400" />
                        {dest.contact_person}
                      </span>
                    )}
                    {dest.contact_phone && (
                      <span className="flex items-center gap-1">
                        <Phone className="w-3.5 h-3.5 text-slate-400" />
                        {dest.contact_phone}
                      </span>
                    )}
                    {dest.receiving_hours && (
                      <span className="flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5 text-slate-400" />
                        {dest.receiving_hours}
                      </span>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 self-end lg:self-center">
                  <button
                    onClick={() => openEditModal(dest)}
                    className="px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-700 bg-white border border-slate-200 hover:bg-slate-50 transition shadow-2xs"
                  >
                    Edit
                  </button>
                  {!isDefault && (
                    <button
                      onClick={() => handleDeleteDestination(dest.id)}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition"
                      title="Remove facility"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* SECTION 3: Logistics & Sourcing Policy Preferences */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="p-6 border-b border-slate-100 bg-slate-50/50 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center border border-amber-100">
              <Truck className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-base font-semibold text-slate-900">Inbound Logistics Guardrails</h2>
                <InfoTooltip
                  title="Logistics Preferences"
                  description="Parameters governing lead time calculations, safety buffers, and transit insurance for smartphone hardware sourcing across India."
                  formula="Total Lead Time = Prep Days + Staging Days + Transit Days + Buffer Days"
                  source="Indian Logistics Engine & Carrier Models"
                  provenance="Enterprise Operational Policy"
                />
              </div>
              <p className="text-xs text-slate-500">Configurable constraints for multi-criteria sourcing solver</p>
            </div>
          </div>
        </div>

        <div className="p-6 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Default Domestic Freight Mode
              </label>
              <select
                value={defaultFreightMode}
                onChange={(e) => {
                  setDefaultFreightMode(e.target.value);
                  setHasUnsavedChanges(true);
                }}
                className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition font-medium"
              >
                <option value="road_express">National Highway Express (Dedicated Truckload)</option>
                <option value="air_freight">Domestic Air Cargo (Expedited BOM Parts)</option>
                <option value="rail_container">Dedicated Freight Corridor (Bulk Rail)</option>
              </select>
              <p className="text-[11px] text-slate-500 mt-1">Average velocity: 450 km/day on NH corridors</p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Dock Receiving & GRN Buffer (Days)
              </label>
              <input
                type="number"
                min={0}
                max={5}
                value={receivingBufferDays}
                onChange={(e) => {
                  setReceivingBufferDays(Number(e.target.value));
                  setHasUnsavedChanges(true);
                }}
                className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition"
              />
              <p className="text-[11px] text-slate-500 mt-1">Safety buffer for QA inbound inspection and SAP posting</p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Maximum Acceptable Delivery Lead Time (Days)
              </label>
              <input
                type="number"
                min={1}
                max={60}
                value={maxLeadTimeDays}
                onChange={(e) => {
                  setMaxLeadTimeDays(Number(e.target.value));
                  setHasUnsavedChanges(true);
                }}
                className="w-full px-3.5 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500 transition"
              />
              <p className="text-[11px] text-slate-500 mt-1">Suppliers exceeding this will be disqualified in sourcing</p>
            </div>
          </div>

          <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center gap-6">
            <label className="flex items-center gap-2.5 cursor-pointer text-sm font-medium text-slate-700">
              <input
                type="checkbox"
                checked={businessDaysOnly}
                onChange={(e) => {
                  setBusinessDaysOnly(e.target.checked);
                  setHasUnsavedChanges(true);
                }}
                className="w-4 h-4 rounded text-sky-600 focus:ring-sky-500 border-slate-300"
              />
              <span>Count Business Days Only (Mon–Sat Indian Freight Calendar)</span>
            </label>

            <label className="flex items-center gap-2.5 cursor-pointer text-sm font-medium text-slate-700">
              <input
                type="checkbox"
                checked={transitInsurance}
                onChange={(e) => {
                  setTransitInsurance(e.target.checked);
                  setHasUnsavedChanges(true);
                }}
                className="w-4 h-4 rounded text-sky-600 focus:ring-sky-500 border-slate-300"
              />
              <span>Mandatory Transit Insurance (0.05% of BOM value + 18% GST)</span>
            </label>
          </div>
        </div>
      </div>

      {/* Modal for Adding / Editing Destination Hub */}
      {showDestModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-lg w-full overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="p-5 border-b border-slate-100 flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">
                {editingDestId ? 'Edit Delivery Facility' : 'Add Delivery Facility'}
              </h3>
              <button
                onClick={() => setShowDestModal(false)}
                className="text-slate-400 hover:text-slate-600 text-sm font-medium"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleSaveDestinationModal} className="p-6 space-y-4">
              {destModalError && (
                <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
                  {destModalError}
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Facility Name
                </label>
                <input
                  type="text"
                  required
                  value={destName}
                  onChange={(e) => setDestName(e.target.value)}
                  className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500"
                  placeholder="e.g. Pune Chakan Auto & Hardware Hub"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Facility Type
                  </label>
                  <select
                    value={destHubType}
                    onChange={(e) => setDestHubType(e.target.value)}
                    className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500"
                  >
                    <option value="assembly_plant">Assembly Plant</option>
                    <option value="distribution_center">Distribution Center</option>
                    <option value="central_warehouse">Central Warehouse</option>
                    <option value="testing_facility">Testing Lab</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    State (India)
                  </label>
                  <select
                    value={destState}
                    onChange={(e) => setDestState(e.target.value)}
                    className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500"
                  >
                    {states.map((st) => (
                      <option key={st.code} value={st.name}>{st.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    City / Locality
                  </label>
                  <input
                    type="text"
                    required
                    value={destCity}
                    onChange={(e) => setDestCity(e.target.value)}
                    className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500"
                    placeholder="e.g. Pune"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    PIN Code (6 digits)
                  </label>
                  <input
                    type="text"
                    required
                    maxLength={6}
                    value={destPin}
                    onChange={(e) => setDestPin(e.target.value.replace(/\D/g, ''))}
                    className="w-full px-3 py-2 text-sm font-mono rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500"
                    placeholder="e.g. 410501"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Street Address
                </label>
                <input
                  type="text"
                  required
                  value={destAddress}
                  onChange={(e) => setDestAddress(e.target.value)}
                  className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500"
                  placeholder="e.g. MIDC Phase II, Chakan Industrial Area"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Facility Contact Person
                  </label>
                  <input
                    type="text"
                    value={destContactPerson}
                    onChange={(e) => setDestContactPerson(e.target.value)}
                    className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500"
                    placeholder="e.g. Rajesh Kumar"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Contact Phone
                  </label>
                  <input
                    type="text"
                    value={destContactPhone}
                    onChange={(e) => setDestContactPhone(e.target.value)}
                    className="w-full px-3 py-2 text-sm rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-sky-500/20 focus:border-sky-500"
                    placeholder="e.g. +91 98450 12345"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setShowDestModal(false)}
                  className="px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 rounded-xl transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 text-sm font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-xl transition shadow-sm"
                >
                  {editingDestId ? 'Save Changes' : 'Add Facility'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
