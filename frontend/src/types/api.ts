export interface HealthResponse {
  status: string;
  database: string;
  environment: string;
  currency: string;
}

export interface User {
  id: string;
  full_name: string;
  email: string;
  role: "ADMIN" | "STAFF";
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface Category {
  id: string;
  name: string;
  description: string | null;
  is_active: boolean;
  product_count: number;
  created_at: string;
  updated_at: string;
}

export interface Product {
  id: string;
  category_id: string;
  category_name: string;
  name: string;
  sku: string;
  barcode: string | null;
  unit_of_measure: string;
  purchase_price: string;
  selling_price: string;
  reorder_level: string;
  description: string | null;
  is_active: boolean;
  quantity_on_hand: string;
  weighted_avg_cost: string;
  inventory_value: string;
  stock_status: "IN_STOCK" | "LOW_STOCK" | "OUT_OF_STOCK";
  created_at: string;
  updated_at: string;
}

export interface PartyTransactionSummary {
  id: string;
  reference_no: string;
  txn_date: string;
  status: string;
  total_amount: string;
}

export interface Supplier {
  id: string;
  name: string;
  contact_person: string | null;
  phone: string | null;
  email: string | null;
  address: string | null;
  gstin: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface SupplierDetail extends Supplier {
  total_purchases_count: number;
  total_spend: string;
  recent_purchases: PartyTransactionSummary[];
}

export interface Customer {
  id: string;
  name: string;
  phone: string | null;
  email: string | null;
  billing_address: string | null;
  gstin: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CustomerDetail extends Customer {
  total_sales_count: number;
  total_revenue: string;
  recent_sales: PartyTransactionSummary[];
}
