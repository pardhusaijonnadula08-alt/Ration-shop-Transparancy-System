import apiClient from "./apiClient";

function cleanParams(params = {}) {
  const out = {};
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      out[key] = value;
    }
  });
  return out;
}

// Merchants
export async function listMerchants(params) {
  const response = await apiClient.get("/admin/merchants", {
    params: cleanParams(params),
  });
  return response.data;
}

export async function createMerchant(payload) {
  const response = await apiClient.post("/admin/merchants", payload);
  return response.data;
}

export async function updateMerchant(merchantId, payload) {
  const response = await apiClient.patch(`/admin/merchants/${merchantId}`, payload);
  return response.data;
}

export async function activateMerchant(merchantId) {
  const response = await apiClient.patch(`/admin/merchants/${merchantId}/activate`);
  return response.data;
}

export async function deactivateMerchant(merchantId) {
  const response = await apiClient.patch(`/admin/merchants/${merchantId}/deactivate`);
  return response.data;
}

export async function suspendMerchant(merchantId) {
  const response = await apiClient.patch(`/admin/merchants/${merchantId}/suspend`);
  return response.data;
}

// Ration Shops
export async function listShops(params) {
  const response = await apiClient.get("/admin/shops", {
    params: cleanParams(params),
  });
  return response.data;
}

export async function createShop(payload) {
  const response = await apiClient.post("/admin/shops", payload);
  return response.data;
}

export async function updateShop(shopId, payload) {
  const response = await apiClient.patch(`/admin/shops/${shopId}`, payload);
  return response.data;
}

// Assignments
export async function listAssignments(params) {
  const response = await apiClient.get("/admin/assignments", {
    params: cleanParams(params),
  });
  return response.data;
}

export async function createAssignment(payload) {
  const response = await apiClient.post("/admin/assignments", payload);
  return response.data;
}

export async function deactivateAssignment(assignmentId) {
  const response = await apiClient.patch(
    `/admin/assignments/${assignmentId}/deactivate`
  );
  return response.data;
}

// Stock Receipts, Adjustments & Ledger
export async function createStockReceipt(shopId, itemId, payload) {
  const response = await apiClient.post(
    `/admin/shops/${shopId}/inventory/${itemId}/receipts`,
    payload
  );
  return response.data;
}

export async function createStockAdjustment(shopId, itemId, payload) {
  const response = await apiClient.post(
    `/admin/shops/${shopId}/inventory/${itemId}/adjustments`,
    payload
  );
  return response.data;
}

export async function getAdminItemLedger(shopId, itemId) {
  const response = await apiClient.get(
    `/admin/shops/${shopId}/inventory/${itemId}/ledger`
  );
  return response.data;
}

// Dashboard & Reports
export async function getAdminDashboard() {
  const response = await apiClient.get("/admin/dashboard");
  return response.data;
}

export async function getInventoryReport(params) {
  const response = await apiClient.get("/admin/reports/inventory", {
    params: cleanParams(params),
  });
  return response.data;
}

export async function getLowStockReport(params) {
  const response = await apiClient.get("/admin/reports/low-stock", {
    params: cleanParams(params),
  });
  return response.data;
}

export async function getStockReceiptsReport(params) {
  const response = await apiClient.get("/admin/reports/stock-receipts", {
    params: cleanParams(params),
  });
  return response.data;
}

export async function getStockMovementsReport(params) {
  const response = await apiClient.get("/admin/reports/stock-movements", {
    params: cleanParams(params),
  });
  return response.data;
}

export async function getDistributionsReport(params) {
  const response = await apiClient.get("/admin/reports/distributions", {
    params: cleanParams(params),
  });
  return response.data;
}

export async function getCustomersReport(params) {
  const response = await apiClient.get("/admin/reports/customers", {
    params: cleanParams(params),
  });
  return response.data;
}
