import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Edit2, Eye, Plus, Search, Users } from "lucide-react";
import { ApiError, apiGet, apiPatch, apiPost } from "../api/client";
import { Modal } from "../components/Modal";
import { Pagination } from "../components/Pagination";
import { useAuth } from "../context/AuthContext";
import type { Customer, CustomerDetail, PaginatedResponse } from "../types/api";

interface CustomerForm {
  name: string;
  phone: string;
  email: string;
  billing_address: string;
  gstin: string;
}

const EMPTY_CUSTOMER: CustomerForm = {
  name: "",
  phone: "",
  email: "",
  billing_address: "",
  gstin: "",
};

export function CustomersPage() {
  const { isAdmin } = useAuth();
  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Customer | null>(null);
  const [detailId, setDetailId] = useState<string | null>(null);
  const [form, setForm] = useState<CustomerForm>(EMPTY_CUSTOMER);
  const [formError, setFormError] = useState<string | null>(null);

  const params = new URLSearchParams({ page: String(page), page_size: "50" });
  if (search.trim()) params.set("search", search.trim());

  const { data, isLoading } = useQuery({
    queryKey: ["customers", search, page],
    queryFn: () => apiGet<PaginatedResponse<Customer>>(`/customers?${params.toString()}`),
  });

  const { data: detail } = useQuery({
    queryKey: ["customer-detail", detailId],
    queryFn: () => apiGet<CustomerDetail>(`/customers/${detailId}`),
    enabled: Boolean(detailId),
  });

  const saveMutation = useMutation({
    mutationFn: () => {
      const payload = {
        name: form.name.trim(),
        phone: form.phone.trim() || null,
        email: form.email.trim() || null,
        billing_address: form.billing_address.trim() || null,
        gstin: form.gstin.trim() || null,
      };
      return editing
        ? apiPatch<Customer>(`/customers/${editing.id}`, payload)
        : apiPost<Customer>("/customers", payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["customers"] });
      setModalOpen(false);
    },
    onError: (err) => setFormError(err instanceof ApiError ? err.message : "Failed to save customer"),
  });

  const customers = data?.items ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Customers</h1>
          <p className="mt-1 text-sm text-slate-600">
            Maintain customer billing profiles, optional GSTIN, and sales history.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setEditing(null);
            setForm(EMPTY_CUSTOMER);
            setFormError(null);
            setModalOpen(true);
          }}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" /> Add Customer
        </button>
      </div>

      <div className="relative max-w-sm">
        <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
        <input
          type="text"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
          placeholder="Search customers..."
          className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none"
        />
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-5 py-3">Customer</th>
                <th className="px-5 py-3">Phone / Email</th>
                <th className="px-5 py-3">Billing Address</th>
                <th className="px-5 py-3">GSTIN</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading && (
                <tr>
                  <td colSpan={5} className="px-5 py-8 text-center text-slate-500">
                    Loading customers...
                  </td>
                </tr>
              )}
              {!isLoading && customers.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-5 py-10 text-center text-slate-500">
                    <Users className="mx-auto mb-2 h-8 w-8 text-slate-300" />
                    No customers yet.
                  </td>
                </tr>
              )}
              {customers.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50/80">
                  <td className="px-5 py-3.5 font-medium text-slate-900">{c.name}</td>
                  <td className="px-5 py-3.5 text-slate-600">
                    <div>{c.phone || "—"}</div>
                    {c.email && <div className="text-xs text-slate-500">{c.email}</div>}
                  </td>
                  <td className="px-5 py-3.5 text-slate-600">{c.billing_address || "—"}</td>
                  <td className="px-5 py-3.5 font-mono text-xs text-slate-600">{c.gstin || "—"}</td>
                  <td className="px-5 py-3.5 text-right space-x-1.5 whitespace-nowrap">
                    <button
                      type="button"
                      onClick={() => setDetailId(c.id)}
                      className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                    >
                      <Eye className="h-3 w-3" /> History
                    </button>
                    {isAdmin && (
                      <button
                        type="button"
                        onClick={() => {
                          setEditing(c);
                          setForm({
                            name: c.name,
                            phone: c.phone ?? "",
                            email: c.email ?? "",
                            billing_address: c.billing_address ?? "",
                            gstin: c.gstin ?? "",
                          });
                          setFormError(null);
                          setModalOpen(true);
                        }}
                        className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                      >
                        <Edit2 className="h-3 w-3" /> Edit
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination
          page={page}
          pageSize={data?.page_size ?? 50}
          total={data?.total ?? 0}
          onPageChange={setPage}
        />
      </div>

      <Modal
        open={modalOpen}
        title={editing ? "Edit Customer" : "Add Customer"}
        onClose={() => setModalOpen(false)}
      >
        {formError && (
          <div className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {formError}
          </div>
        )}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            saveMutation.mutate();
          }}
          className="space-y-4"
        >
          <div>
            <label className="block text-xs font-medium text-slate-700">Customer Name *</label>
            <input
              type="text"
              required
              minLength={2}
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-slate-700">Contact Number</label>
              <input
                type="text"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Email</label>
              <input
                type="email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700">GSTIN (Optional)</label>
            <input
              type="text"
              value={form.gstin}
              onChange={(e) => setForm({ ...form, gstin: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-mono uppercase"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700">Billing Address</label>
            <textarea
              rows={2}
              value={form.billing_address}
              onChange={(e) => setForm({ ...form, billing_address: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saveMutation.isPending}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              {saveMutation.isPending ? "Saving..." : "Save Customer"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={Boolean(detailId)}
        title={detail?.name ?? "Customer Details"}
        subtitle="Sales transaction history & revenue summary"
        onClose={() => setDetailId(null)}
        maxWidthClass="max-w-xl"
      >
        {detail ? (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-4 border border-slate-200">
              <div>
                <div className="text-xs text-slate-500">Posted Sales</div>
                <div className="mt-0.5 text-lg font-semibold tabular-nums">
                  {detail.total_sales_count}
                </div>
              </div>
              <div>
                <div className="text-xs text-slate-500">Total Revenue</div>
                <div className="mt-0.5 text-lg font-semibold tabular-nums">
                  ${Number(detail.total_revenue).toFixed(2)}
                </div>
              </div>
            </div>
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Recent Sales
              </h3>
              {detail.recent_sales.length === 0 ? (
                <p className="mt-2 text-xs text-slate-500">
                  No sales transactions recorded for this customer yet.
                </p>
              ) : (
                <ul className="mt-2 divide-y divide-slate-100 border rounded-lg">
                  {detail.recent_sales.map((s) => (
                    <li key={s.id} className="flex items-center justify-between px-3 py-2 text-xs">
                      <span className="font-mono font-medium">{s.reference_no}</span>
                      <span>{s.txn_date}</span>
                      <span className="font-medium tabular-nums">${Number(s.total_amount).toFixed(2)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-500">Loading customer history...</p>
        )}
      </Modal>
    </div>
  );
}
