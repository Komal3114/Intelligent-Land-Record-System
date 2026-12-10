import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  BarChart3,
  CheckSquare,
  Database,
  FileSearch,
  FileUp,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export function GovLogo({ compact = false }) {
  return (
    <div className="flex items-center gap-3">
      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/10 ring-1 ring-white/20">
        <svg viewBox="0 0 36 36" className="h-7 w-7 text-amber-400" fill="none" stroke="currentColor" strokeWidth="1.8">
          <path d="M18 3L5 8.5v9.2c0 8.1 5.5 14.3 13 16.3 7.5-2 13-8.2 13-16.3V8.5L18 3z" fill="rgba(251,191,36,0.12)" />
          <path d="M12 18.5l4 4 8-8.5" stroke="#34D399" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
      {!compact && (
        <div className="min-w-0">
          <p className="truncate text-xs font-semibold uppercase tracking-wider text-amber-300">Digital Land Portal</p>
          <p className="truncate text-sm font-bold leading-tight text-white">ILRDVS Registry</p>
        </div>
      )}
    </div>
  );
}

export default function Layout() {
  const { user, isAdmin, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navItems = [
    { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/upload", label: "Upload Document", icon: FileUp },
    { to: "/ocr-extraction", label: "OCR Data Extraction", icon: FileSearch },
    { to: "/validation", label: "Validation Results", icon: ShieldCheck },
    { to: "/verification", label: "Manual Verification", icon: CheckSquare },
    { to: "/records", label: "Land Records", icon: Database },
    { to: "/reports", label: "Reports & Analytics", icon: BarChart3 },
    ...(isAdmin ? [{ to: "/users", label: "User Management", icon: Users }] : []),
    { to: "/settings", label: "Settings", icon: Settings },
  ];

  const handleLogout = async () => {
    await logout();
    showToast("Signed out of Digital Land Record Portal.", "info");
    navigate("/login");
  };

  const sidebarContent = (
    <div className="flex h-full flex-col bg-navy-900 text-slate-100">
      <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
        <GovLogo />
        <button
          onClick={() => setSidebarOpen(false)}
          className="rounded-lg p-1 text-slate-300 hover:bg-white/10 lg:hidden"
          aria-label="Close sidebar"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="px-4 pt-4 pb-2">
        <div className="rounded-lg bg-white/5 px-3 py-2.5 ring-1 ring-white/10">
          <p className="truncate text-xs font-medium text-slate-400">Logged in as</p>
          <p className="truncate text-sm font-semibold text-white">{user?.full_name}</p>
          <div className="mt-1 flex items-center gap-2">
            <span
              className={`inline-flex items-center rounded px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${
                isAdmin ? "bg-emerald-500/20 text-emerald-300" : "bg-amber-500/20 text-amber-300"
              }`}
            >
              {isAdmin ? "Administrator" : "Data Entry Operator"}
            </span>
          </div>
        </div>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-3">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? "bg-navy-600 text-white shadow-sm ring-1 ring-white/15"
                    : "text-slate-300 hover:bg-white/5 hover:text-white"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-white/10 p-3">
        <button
          onClick={handleLogout}
          className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-red-300 transition hover:bg-red-500/10 hover:text-red-200"
        >
          <LogOut className="h-4 w-4" />
          <span>Sign Out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/60" onClick={() => setSidebarOpen(false)} />
          <aside className="relative z-50 w-64">{sidebarContent}</aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 shadow-xs sm:px-6">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-base font-bold text-navy-900 sm:text-lg">
                Intelligent Land Record Digitalization and Validation System
              </h1>
              <p className="hidden text-xs text-slate-500 sm:block">
                Department of Revenue &amp; Digital Land Records &bull; AI-Assisted OCR &amp; Rule Validation Portal
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden text-right md:block">
              <p className="text-xs font-semibold text-slate-800">{user?.full_name}</p>
              <p className="text-[11px] text-slate-500">{user?.department}</p>
            </div>
            <span className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-navy-800 text-xs font-bold text-white">
              {(user?.full_name || "U")
                .split(" ")
                .map((s) => s[0])
                .slice(0, 2)
                .join("")
                .toUpperCase()}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
