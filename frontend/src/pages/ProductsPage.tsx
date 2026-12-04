import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Edit2, Package, Plus, Search } from "lucide-react";
import { ApiError, apiGet, apiPatch, apiPost } from "../api/client";
import { Modal } from "../components/Modal";
import { Pagination } from "../components/Pagination";
import { useAuth } from "../context/AuthContext";
import type { Category, PaginatedResponse, Product } from "../types/api";

interface ProductFormState {
  category_id: string;
  name: string;
  sku: string;
  barcode: string;
  unit_of_measure: string;
  purchase_price: string;
  selling_price: string;
  reorder_level: string;
  description: string;
}

const EMPTY_FORM: ProductFormState = {
  category_id: "",
  name: "",
  sku: "",
  barcode: "",
  unit_of_measure: "PCS",
  purchase_price: "0.00",
  selling_price: "0.00",
  reorder_level: "5",
  description: "",
};

export function ProductsPage() {
  const { isAdmin } = useAuth();
  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState<"all" | "active" | "inactive">("all");
  const [page, setPage] = useState(1);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Product | null>(null);
  const [form, setForm] = useState<ProductFormState>(EMPTY_FORM);
  const [formError, setFormError] = useState<string | null>(null);

  const { data: categories = [] } = useQuery({
    queryKey: ["categories", "all-for-select"],
    queryFn: () => apiGet<Category[]>("/categories"),
  });

  const params = new URLSearchParams({ page: String(page), page_size: "50" });
  if (search.trim()) params.set("search", search.trim());
  if (categoryFilter) params.set("category_id", categoryFilter);
  if (statusFilter === "active") params.set("is_active", "true");
  if (statusFilter === "inactive") params.set("is_active", "false");

  const { data, isLoading, isError } = useQuery({
    queryKey: ["products", search, categoryFilter, statusFilter, page],
    queryFn: () => apiGet<PaginatedResponse<Product>>(`/products?${params.toString()}`),
  });

  const saveMutation = useMutation({
    mutationFn: async () => {
      const payload = {
        category_id: form.category_id,
        name: form.name.trim(),
        sku: form.sku.trim(),
        barcode: form.barcode.trim() || null,
        unit_of_measure: form.unit_of_measure.trim() || "PCS",
        purchase_price: form.purchase_price || "0.00",
        selling_price: form.selling_price || "0.00",
        reorder_level: form.reorder_level || "0",
        description: form.description.trim() || null,
      };
      if (editing) {
        return apiPatch<Product>(`/products/${editing.id}`, payload);
      }
      return apiPost<Product>("/products", payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["products"] });
      queryClient.invalidateQueries({ queryKey: ["categories"] });
      setModalOpen(false);
    },
    onError: (err) => {
      setFormError(err instanceof ApiError ? err.message : "Failed to save product");
    },
  });

  const toggleMutation = useMutation({
    mutationFn: (p: Product) =>
      apiPatch<Product>(`/products/${p.id}`, { is_active: !p.is_active }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["products"] }),
  });

  function openCreate() {
    setEditing(null);
    const activeCat = categories.find((c) => c.is_active);
    setForm({ ...EMPTY_FORM, category_id: activeCat?.id ?? "" });
    setFormError(null);
    setModalOpen(true);
  }

  function openEdit(p: Product) {
    setEditing(p);
    setForm({
      category_id: p.category_id,
      name: p.name,
      sku: p.sku,
      barcode: p.barcode ?? "",
      unit_of_measure: p.unit_of_measure,
      purchase_price: p.purchase_price,
      selling_price: p.selling_price,
      reorder_level: p.reorder_level,
      description: p.description ?? "",
    });
    setFormError(null);
    setModalOpen(true);
  }

  const stockBadge = (status: Product["stock_status"]) => {
    if (status === "OUT_OF_STOCK") return "bg-rose-50 text-rose-700 ring-1 ring-rose-200";
    if (status === "LOW_STOCK") return "bg-amber-50 text-amber-700 ring-1 ring-amber-200";
    return "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200";
  };

  const products = data?.items ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Products</h1>
          <p className="mt-1 text-sm text-slate-600">
            Manage SKUs, pricing, reorder levels, and real-time stock status.
          </p>
        </div>
        {isAdmin && (
          <button
            type="button"
            onClick={openCreate}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4" />
            Add Product
          </button>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search by name, SKU, or barcode..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <select
          value={categoryFilter}
          onChange={(e) => {
            setCategoryFilter(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        >
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value as "all" | "active" | "inactive");
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        >
          <option value="all">All statuses</option>
          <option value="active">Active only</option>
          <option value="inactive">Inactive only</option>
        </select>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3">Product / SKU</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3 text-right">Purchase</th>
                <th className="px-4 py-3 text-right">Selling</th>
                <th className="px-4 py-3 text-right">Stock</th>
                <th className="px-4 py-3">Stock Status</th>
                <th className="px-4 py-3">Active</th>
                {isAdmin && <th className="px-4 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading && (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500">
                    Loading products...
                  </td>
                </tr>
              )}
              {isError && (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-rose-600">
                    Failed to load products.
                  </td>
                </tr>
              )}
              {!isLoading && !isError && products.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-500">
                    <Package className="mx-auto mb-2 h-8 w-8 text-slate-300" />
                    No products found. Add a category first, then create your first product.
                  </td>
                </tr>
              )}
              {products.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50/80">
                  <td className="px-4 py-3">
                    <div className="font-medium text-slate-900">{p.name}</div>
                    <div className="text-xs font-mono text-slate-500">
                      {p.sku}
                      {p.barcode ? ` · ${p.barcode}` : ""}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{p.category_name}</td>
                  <td className="px-4 py-3 text-right tabular-nums text-slate-700">
                    ${Number(p.purchase_price).toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums font-medium text-slate-900">
                    ${Number(p.selling_price).toFixed(2)}
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums text-slate-700">
                    {Number(p.quantity_on_hand).toLocaleString()} {p.unit_of_measure}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${stockBadge(
                        p.stock_status
                      )}`}
                    >
                      {p.stock_status.replace(/_/g, " ")}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${
                        p.is_active
                          ? "bg-emerald-50 text-emerald-700"
                          : "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {p.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  {isAdmin && (
                    <td className="px-4 py-3 text-right space-x-1.5 whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => openEdit(p)}
                        className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                      >
                        <Edit2 className="h-3 w-3" /> Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => toggleMutation.mutate(p)}
                        className="rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                      >
                        {p.is_active ? "Deactivate" : "Activate"}
                      </button>
                    </td>
                  )}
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
        title={editing ? `Edit ${editing.name}` : "Add Product"}
        subtitle="SKUs must be unique across your catalog."
        onClose={() => setModalOpen(false)}
        maxWidthClass="max-w-2xl"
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
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-slate-700">Product Name *</label>
              <input
                type="text"
                required
                minLength={2}
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Category *</label>
              <select
                required
                value={form.category_id}
                onChange={(e) => setForm({ ...form, category_id: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              >
                <option value="">Select category...</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">SKU *</label>
              <input
                type="text"
                required
                minLength={2}
                value={form.sku}
                onChange={(e) => setForm({ ...form, sku: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-mono uppercase focus:border-indigo-500 focus:outline-none"
                placeholder="SKU-1001"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Barcode</label>
              <input
                type="text"
                value={form.barcode}
                onChange={(e) => setForm({ ...form, barcode: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-mono focus:border-indigo-500 focus:outline-none"
                placeholder="Optional EAN/UPC"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Unit of Measure *</label>
              <input
                type="text"
                required
                value={form.unit_of_measure}
                onChange={(e) => setForm({ ...form, unit_of_measure: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm uppercase focus:border-indigo-500 focus:outline-none"
                placeholder="PCS, BOX, KG"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Reorder Level *</label>
              <input
                type="number"
                step="0.001"
                min="0"
                required
                value={form.reorder_level}
                onChange={(e) => setForm({ ...form, reorder_level: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Purchase Price *</label>
              <input
                type="number"
                step="0.01"
                min="0"
                required
                value={form.purchase_price}
                onChange={(e) => setForm({ ...form, purchase_price: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Selling Price *</label>
              <input
                type="number"
                step="0.01"
                min="0"
                required
                value={form.selling_price}
                onChange={(e) => setForm({ ...form, selling_price: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700">Description</label>
            <textarea
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saveMutation.isPending}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {saveMutation.isPending ? "Saving..." : "Save Product"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
