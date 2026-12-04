import { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowLeftRight,
  BarChart3,
  Boxes,
  Building2,
  FolderTree,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  ReceiptText,
  ShieldCheck,
  ShoppingCart,
  UserCircle,
  Users,
  X,
} from "lucide-react";
import { fetchHealth } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  section: string;
  adminOnly?: boolean;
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
  {
    to: "/admin/users",
    label: "Users & Roles",
    icon: ShieldCheck,
    section: "Analytics & Admin",
    adminOnly: true,
  },
];

const SECTIONS = ["Overview", "Catalog & Parties", "Operations", "Analytics & Admin"];

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();

  const { data: health, isError } = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    retry: 1,
  });

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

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
        {SECTIONS.map((section) => {
          const visible = NAV_ITEMS.filter(
            (i) => i.section === section && (!i.adminOnly || isAdmin)
          );
          if (visible.length === 0) return null;
          return (
            <div key={section}>
              <div className="px-2.5 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                {section}
              </div>
              <div className="space-y-0.5">
                {visible.map((item) => {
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
          );
        })}
      </nav>

      <div className="border-t border-slate-800 p-3 space-y-2">
        <Link
          to="/profile"
          onClick={() => setMobileOpen(false)}
          className="flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-xs text-slate-300 hover:bg-slate-800 hover:text-white"
        >
          <UserCircle className="h-4 w-4 shrink-0 text-slate-400" />
          <div className="min-w-0 flex-1">
            <div className="truncate font-medium text-white">{user?.full_name}</div>
            <div className="truncate text-[11px] text-slate-400">{user?.role}</div>
          </div>
        </Link>
        <button
          type="button"
          onClick={handleLogout}
          className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-400 hover:bg-slate-800 hover:text-rose-300"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      <aside className="no-print hidden w-64 shrink-0 lg:block">{navContent}</aside>

      {mobileOpen && (
        <div className="no-print fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/60" onClick={() => setMobileOpen(false)} />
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
              SmartStock Commercial MVP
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
                ? `Connected (${health.currency})`
                : isError
                ? "API Offline"
                : "Connecting..."}
            </span>
            <Link
              to="/profile"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-200"
            >
              <span>{user?.full_name}</span>
              <span className="rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] font-semibold text-indigo-700">
                {user?.role}
              </span>
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
