import axios from "axios";

const api = axios.create({ baseURL: "/api" });

// ── Accounts ──────────────────────────────────────────────────────────────────
export const getAccounts    = ()           => api.get("/accounts/").then(r => r.data);
export const createAccount  = (data)       => api.post("/accounts/", data).then(r => r.data);
export const updateAccount  = (id, data)   => api.put(`/accounts/${id}`, data).then(r => r.data);
export const deleteAccount  = (id)         => api.delete(`/accounts/${id}`);

// ── Categories ────────────────────────────────────────────────────────────────
export const getCategories   = ()          => api.get("/categories/").then(r => r.data);
export const createCategory  = (data)      => api.post("/categories/", data).then(r => r.data);
export const deleteCategory  = (id)        => api.delete(`/categories/${id}`);

// ── Statements ────────────────────────────────────────────────────────────────
export const getStatements   = ()          => api.get("/statements/").then(r => r.data);
export const deleteStatement = (id)        => api.delete(`/statements/${id}`);

export const uploadStatement = (file, accountId) => {
  const fd = new FormData();
  fd.append("file", file);
  fd.append("account_id", accountId);
  return api.post("/statements/upload", fd, {
    headers: { "Content-Type": "multipart/form-data" },
  }).then(r => r.data);
};

// ── Transactions ──────────────────────────────────────────────────────────────
export const getTransactions = (params)     => api.get("/transactions/", { params }).then(r => r.data);
export const updateCategory  = (id, catId)    =>
  api.put(`/transactions/${id}/category`, { category_id: catId }).then(r => r.data);
export const updateMerchant  = (id, merchant) =>
  api.put(`/transactions/${id}/merchant`, { merchant }).then(r => r.data);

// ── Summary ───────────────────────────────────────────────────────────────────
export const getSummary = (params) =>
  api.get("/transactions/summary", { params }).then(r => r.data);

// ── Insights ──────────────────────────────────────────────────────────────────
export const getInsights  = (params) => api.get("/insights/", { params }).then(r => r.data);
export const getNarrative = (params) => api.get("/insights/narrative", { params }).then(r => r.data);
export const getRecurring = (params) => api.get("/insights/recurring", { params }).then(r => r.data);

// ── Chat ───────────────────────────────────────────────────────────────────────
export const sendChat = (payload) => api.post("/chat/", payload).then(r => r.data);

// ── Reports ───────────────────────────────────────────────────────────────────
export const exportReport = (params) => {
  const qs = new URLSearchParams(params).toString();
  window.open(`/api/reports/export?${qs}`, "_blank");
};

// ── Settings ──────────────────────────────────────────────────────────────────
export const getSettings   = ()          => api.get("/settings/").then(r => r.data);
export const updateSetting = (key, val)  =>
  api.put(`/settings/${key}`, { value: String(val) }).then(r => r.data);
