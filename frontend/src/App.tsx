import { BrowserRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "./context/AuthContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AppShell } from "./layouts/AppShell";
import { LoginPage } from "./pages/LoginPage";
import { FoundationDashboard } from "./pages/FoundationDashboard";
import { CategoriesPage } from "./pages/CategoriesPage";
import { ProductsPage } from "./pages/ProductsPage";
import { SuppliersPage } from "./pages/SuppliersPage";
import { CustomersPage } from "./pages/CustomersPage";
import { UsersPage } from "./pages/UsersPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ModulePlaceholder } from "./pages/ModulePlaceholder";

const queryClient = new QueryClient();

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />

            <Route element={<ProtectedRoute />}>
              <Route element={<AppShell />}>
                <Route index element={<FoundationDashboard />} />
                <Route path="products" element={<ProductsPage />} />
                <Route path="categories" element={<CategoriesPage />} />
                <Route path="suppliers" element={<SuppliersPage />} />
                <Route path="customers" element={<CustomersPage />} />
                <Route path="profile" element={<ProfilePage />} />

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

                <Route element={<ProtectedRoute requireAdmin />}>
                  <Route path="admin/users" element={<UsersPage />} />
                </Route>
              </Route>
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
export default App;
