import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Database, Layers, Shield } from "lucide-react";
import { fetchHealth } from "../api/client";

const FOUNDATION_CARDS = [
  {
    title: "PostgreSQL 16 Schema",
    value: "14 Tables",
    note: "Alembic-migrated with FKs, unique SKU index & non-negative stock checks",
    icon: Database,
  },
  {
    title: "FastAPI REST Backend",
    value: "/api/v1",
    note: "SQLAlchemy 2.0, Pydantic v2, Argon2id + JWT security core",
    icon: Layers,
  },
  {
    title: "Role-Based Security",
    value: "Admin & Staff",
    note: "Bootstrap roles & admin account seeded idempotently",
    icon: Shield,
  },
  {
    title: "Current Milestone",
    value: "Phase 3 Ready",
    note: "Next up: Phase 4 (Auth, Products, Categories, Suppliers, Customers)",
    icon: CheckCircle2,
  },
];

export function FoundationDashboard() {
  const { data: health, isLoading, isError } = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    retry: 1,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
          Executive Dashboard
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Phase 3 project foundation is active. Live KPI aggregations and sales/purchase charts will populate as Modules A–K are activated in Phases 4–6.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {FOUNDATION_CARDS.map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.title}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                  {card.title}
                </span>
                <Icon className="h-4 w-4 text-indigo-600" />
              </div>
              <div className="mt-2 text-2xl font-semibold tabular-nums text-slate-900">
                {card.value}
              </div>
              <p className="mt-1 text-xs text-slate-500">{card.note}</p>
            </div>
          );
        })}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-sm font-semibold text-slate-900">Live Backend Connectivity</h2>
        <div className="mt-3 text-sm text-slate-600">
          {isLoading && "Checking FastAPI & PostgreSQL health..."}
          {isError && (
            <span className="text-rose-600">
              Unable to reach FastAPI at /api/v1/health. Ensure the backend server is running on port 8000.
            </span>
          )}
          {health && (
            <dl className="grid gap-4 sm:grid-cols-4">
              <div>
                <dt className="text-xs text-slate-500">API Status</dt>
                <dd className="mt-0.5 font-medium text-emerald-700">{health.status}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">PostgreSQL</dt>
                <dd className="mt-0.5 font-medium text-emerald-700">{health.database}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Environment</dt>
                <dd className="mt-0.5 font-medium text-slate-900">{health.environment}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Default Currency</dt>
                <dd className="mt-0.5 font-medium text-slate-900">{health.currency}</dd>
              </div>
            </dl>
          )}
        </div>
      </div>
    </div>
  );
}
