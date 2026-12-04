import { BrowserRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppShell } from "./layouts/AppShell";
import { FoundationDashboard } from "./pages/FoundationDashboard";
import { ModulePlaceholder } from "./pages/ModulePlaceholder";

const queryClient = new QueryClient();

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<FoundationDashboard />} />
            <Route
              path="products"
              element={
                <ModulePlaceholder
                  title="Products"
                  phase="Phase 4"
                  description="Full product catalog CRUD with unique SKU enforcement, barcode, unit of measurement, pricing, reorder levels, and active/inactive toggle."
                />
              }
            />
            <Route
              path="categories"
              element={
                <ModulePlaceholder
                  title="Categories"
                  phase="Phase 4"
                  description="Create, edit, and activate/deactivate product categories."
                />
              }
            />
            <Route
              path="suppliers"
              element={
                <ModulePlaceholder
                  title="Suppliers"
                  phase="Phase 4"
                  description="Manage supplier contacts, optional GSTIN, and linked purchase history."
                />
              }
            />
            <Route
              path="customers"
              element={
                <ModulePlaceholder
                  title="Customers"
                  phase="Phase 4"
                  description="Manage customer billing details, optional GSTIN, and linked sales history."
                />
              }
            />
            <Route
              path="purchases"
              element={
                <ModulePlaceholder
                  title="Purchases"
                  phase="Phase 5"
                  description="Draft and Receive/Post purchase orders with automatic Weighted Average Cost (WAC) updates."
                />
              }
            />
            <Route
              path="sales"
              element={
                <ModulePlaceholder
                  title="Sales"
                  phase="Phase 5"
                  description="Draft and Confirm/Post sales transactions with row-locked non-negative stock validation."
                />
              }
            />
            <Route
              path="stock"
              element={
                <ModulePlaceholder
                  title="Stock & Ledger"
                  phase="Phase 5"
                  description="Current stock overview, immutable stock movement ledger, and manual stock adjustments with mandatory reason."
                />
              }
            />
            <Route
              path="alerts"
              element={
                <ModulePlaceholder
                  title="Low-Stock Alerts"
                  phase="Phase 5"
                  description="Low-stock and out-of-stock monitoring with automated reorder recommendations."
                />
              }
            />
            <Route
              path="reports"
              element={
                <ModulePlaceholder
                  title="Reports & Analytics"
                  phase="Phase 6"
                  description="All 8 business reports with date, product, category, and supplier filters, CSV export, and print layouts."
                />
              }
            />
            <Route
              path="admin/users"
              element={
                <ModulePlaceholder
                  title="Users & Audit Logs"
                  phase="Phase 4 & 6"
                  description="Admin & Staff role management and security audit trail."
                />
              }
            />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
export default App;
