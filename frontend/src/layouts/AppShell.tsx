import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowLeftRight,
  BarChart3,
  Boxes,
  Building2,
  FolderTree,
  LayoutDashboard,
  Menu,
  Package,
  ReceiptText,
  ShieldCheck,
  ShoppingCart,
  Users,
  X,
} from "lucide-react";
import { fetchHealth } from "../api/client";

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  section: string;
}

const NAV_ITEMS: NavItem[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, section: "Overview" },
  { to: "/products", label: "Products", icon: Package, section: "Catalog & Parties" },
  { to: "/categories", label: "Categories", icon: FolderTree, section: "Catalog & Parties" },
  { to: "/suppliers", label: "Suppliers", icon: Building2, section: "Catalog & Parties" },
  { to: "/customers", label: "Customers", icon: Users, section: "Catalog & Parties" },
  { to: "/purchases", label: "Purchases", icon: ShoppingCart, section: "Operations" },
  { to: "/sales", label: "Sales", icon: ReceiptText, section: "Operations" },
  { to: "/stock", label: "Stock & Ledger", icon: ArrowLeftRight, section: "Operations" },
  { to: "/alerts", label: "Low-Stock Alerts", icon: AlertTriangle, section: "Operations" },
  { to: "/reports", label: "Reports", icon: BarChart3, section: "Analytics & Admin" },
  { to: "/admin/users", label: "Users & Audit", icon: ShieldCheck, section: "Analytics & Admin" },
];

const SECTIONS = ["Overview", "Catalog & Parties", "Operations", "Analytics & Admin"];

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { data: health, isError } = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    retry: 1,
  });

  const navContent = (
    <div className="flex h-full flex-col bg-slate-900 text-slate-200">
      <div className="flex h-16 items-center gap-2.5 border-b border-slate-800 px-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500 text-white">
          <Boxes className="h-5 w-5" />
        </div>
        <div className="leading-tight">
          <div className="text-sm font-semibold text-white">SmartStock</div>
          <div className="text-[11px] text-slate-400">Inventory Platform</div>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        {SECTIONS.map((section) => (
          <div key={section}>
            <div className="px-2.5 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              {section}
            </div>
            <div className="space-y-0.5">
              {NAV_ITEMS.filter((i) => i.section === section).map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === "/"}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
                        isActive
                          ? "bg-indigo-600 text-white"
                          : "text-slate-300 hover:bg-slate-800 hover:text-white"
                      }`
                    }
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      <div className="border-t border-slate-800 p-4 text-xs text-slate-400">
        Phase 3 Foundation v0.1.0
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop sidebar */}
      <aside className="no-print hidden w-64 shrink-0 lg:block">{navContent}</aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="no-print fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/60"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative z-10 flex w-64 flex-col">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-md p-1 text-slate-400 hover:text-white"
              aria-label="Close navigation"
            >
              <X className="h-5 w-5" />
            </button>
            {navContent}
          </div>
        </div>
      )}

      <div className="flex flex-1 flex-col min-w-0">
        <header className="no-print flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-md p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-sm font-medium text-slate-500">
              Single-Warehouse Commercial MVP
            </span>
          </div>

          <div className="flex items-center gap-3">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${
                health?.status === "ok"
                  ? "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200"
                  : isError
                  ? "bg-rose-50 text-rose-700 ring-1 ring-rose-200"
                  : "bg-slate-100 text-slate-600"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  health?.status === "ok"
                    ? "bg-emerald-500"
                    : isError
                    ? "bg-rose-500"
                    : "bg-slate-400"
                }`}
              />
              {health?.status === "ok"
                ? `API & PostgreSQL Connected (${health.currency})`
                : isError
                ? "API Offline"
                : "Checking API..."}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
