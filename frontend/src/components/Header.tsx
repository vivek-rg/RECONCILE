import React, { useState, useRef, useEffect } from 'react';
import {
  Search,
  MapPin,
  Bell,
  ChevronDown,
  Check,
  Menu,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../api/client';

interface HeaderProps {
  onRefresh?: () => void;
  isRefreshing?: boolean;
  onOpenMobileMenu?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  onOpenMobileMenu,
}) => {
  const { user, switchAccount } = useAuth();
  const [accountMenuOpen, setAccountMenuOpen] = useState(false);
  const [locationMenuOpen, setLocationMenuOpen] = useState(false);
  const [activeLocation, setActiveLocation] = useState('Bengaluru, Karnataka');
  const [locationsList, setLocationsList] = useState<string[]>([
    'Bengaluru, Karnataka',
    'Chennai, Tamil Nadu',
    'Noida, Uttar Pradesh',
    'Hyderabad, Telangana',
  ]);

  const menuRef = useRef<HTMLDivElement>(null);
  const locRef = useRef<HTMLDivElement>(null);

  const demoAccounts = [
    { email: 'buyer@gmail.com', label: 'Amit Sharma', role: 'Procurement Manager', org: 'Apex Mobile Technologies', type: 'buyer' },
    { email: 'seller1@gmail.com', label: 'Rajesh Nair', role: 'Sales Director', org: 'Micronix Semiconductor', type: 'seller' },
    { email: 'seller2@gmail.com', label: 'Priya Sundaram', role: 'Enterprise Key Accounts', org: 'Lumina Optronics', type: 'seller' },
  ];

  // Load buyer delivery destinations if available
  useEffect(() => {
    api.getBuyerProfile()
      .then((profile) => {
        if (profile?.delivery_destinations?.length > 0) {
          const names = profile.delivery_destinations.map(
            (d: any) => `${d.city || d.name}, ${d.state}`
          );
          setLocationsList(names);
          const def = profile.delivery_destinations.find((d: any) => d.is_default);
          if (def) {
            setActiveLocation(`${def.city || def.name}, ${def.state}`);
          }
        }
      })
      .catch(() => {});
  }, []);

  // Close dropdowns on outside click
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setAccountMenuOpen(false);
      }
      if (locRef.current && !locRef.current.contains(event.target as Node)) {
        setLocationMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <header className="h-16 bg-white border-b border-slate-100 px-8 flex items-center justify-between sticky top-0 z-30 select-none">
      {/* Left: Mobile Toggle & Global Search Bar */}
      <div className="flex items-center gap-4 flex-1 max-w-xl">
        {onOpenMobileMenu && (
          <button
            onClick={onOpenMobileMenu}
            className="md:hidden p-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50 transition"
            aria-label="Open navigation menu"
          >
            <Menu className="w-4 h-4" />
          </button>
        )}

        <div className="relative w-full">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search components, suppliers, PO numbers, reports..."
            className="w-full pl-10 pr-4 py-2 bg-slate-50/70 border border-slate-200/90 rounded-xl text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-blue-500 focus:bg-white transition"
          />
        </div>
      </div>

      {/* Right: Location Selector, Notifications & User Avatar */}
      <div className="flex items-center gap-3">
        {/* Delivery Location Selector Dropdown */}
        <div className="relative" ref={locRef}>
          <button
            onClick={() => setLocationMenuOpen(!locationMenuOpen)}
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700 transition cursor-pointer"
          >
            <MapPin className="w-3.5 h-3.5 text-blue-600" />
            <span className="truncate max-w-[150px]">{activeLocation}</span>
            <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
          </button>

          {locationMenuOpen && (
            <div className="absolute right-0 mt-2 w-56 bg-white border border-slate-200 rounded-xl shadow-lg p-1.5 z-50 text-xs animate-in fade-in zoom-in-95">
              <div className="px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                Delivery Location
              </div>
              {locationsList.map((loc) => (
                <button
                  key={loc}
                  onClick={() => {
                    setActiveLocation(loc);
                    setLocationMenuOpen(false);
                  }}
                  className={`w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg text-left transition ${
                    activeLocation === loc
                      ? 'bg-blue-50 text-blue-700 font-semibold'
                      : 'text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  <span className="truncate">{loc}</span>
                  {activeLocation === loc && <Check className="w-3.5 h-3.5 text-blue-600" />}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Notification Bell Icon */}
        <button
          className="relative p-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 transition cursor-pointer"
          aria-label="Notifications"
        >
          <Bell className="w-4 h-4 text-slate-600" />
          <span className="w-2 h-2 rounded-full bg-rose-500 absolute top-1.5 right-1.5 ring-2 ring-white" />
        </button>

        {/* User Avatar, Name, Role & Account Menu */}
        <div className="relative" ref={menuRef}>
          <button
            onClick={() => setAccountMenuOpen(!accountMenuOpen)}
            className="flex items-center gap-2.5 p-1 rounded-xl hover:bg-slate-50 transition cursor-pointer text-left"
          >
            <div className="w-8 h-8 rounded-full bg-[#14b8a6] text-white font-bold text-xs flex items-center justify-center shrink-0 shadow-xs">
              AS
            </div>
            <div className="hidden sm:block">
              <div className="text-xs font-semibold text-slate-900 leading-tight">
                Amit Sharma
              </div>
              <div className="text-[10.5px] text-slate-500 leading-tight">
                Procurement Manager
              </div>
            </div>
            <ChevronDown className="w-3.5 h-3.5 text-slate-400 ml-0.5" />
          </button>

          {accountMenuOpen && (
            <div className="absolute right-0 mt-2 w-64 bg-white border border-slate-200 rounded-2xl shadow-xl p-2 z-50 animate-in fade-in zoom-in-95">
              <div className="p-2 border-b border-slate-100">
                <div className="font-semibold text-xs text-slate-900">Amit Sharma</div>
                <div className="text-[11px] text-slate-500 font-mono">buyer@gmail.com</div>
                <div className="text-[10px] text-slate-400 mt-0.5">Apex Mobile Technologies (Buyer OEM)</div>
              </div>

              <div className="py-1">
                <div className="px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  Switch Enterprise Persona
                </div>
                {demoAccounts.map((acc) => (
                  <button
                    key={acc.email}
                    onClick={() => {
                      switchAccount(acc.email);
                      setAccountMenuOpen(false);
                    }}
                    className="w-full flex items-center justify-between p-2 rounded-xl text-xs hover:bg-slate-50 transition text-left cursor-pointer"
                  >
                    <div>
                      <div className="font-medium text-slate-800">{acc.label}</div>
                      <div className="text-[10px] text-slate-400">{acc.org}</div>
                    </div>
                    {user?.email === acc.email && <Check className="w-3.5 h-3.5 text-blue-600" />}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

export default Header;
