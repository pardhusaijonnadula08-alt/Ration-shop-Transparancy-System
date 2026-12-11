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

// Profile & Security
export async function getMerchantProfile() {
  const response = await apiClient.get("/merchant/profile");
  return response.data;
}

export async function changeMerchantPassword(payload) {
  const response = await apiClient.post("/merchant/change-password", payload);
  return response.data;
}

// Assigned Shops
export async function listAssignedShops() {
  const response = await apiClient.get("/merchant/shops");
  return response.data;
}

export async function getAssignedShop(shopId) {
  const response = await apiClient.get(`/merchant/shops/${shopId}`);
  return response.data;
}

// Inventory
export async function listShopInventory(shopId, params) {
  const response = await apiClient.get(`/merchant/shops/${shopId}/inventory`, {
    params: cleanParams(params),
  });
  return response.data;
}

export async function listShopLowStock(shopId, params) {
  const response = await apiClient.get(
    `/merchant/shops/${shopId}/inventory/low-stock`,
    { params: cleanParams(params) }
  );
  return response.data;
}

export async function createInventoryItem(shopId, payload) {
  const response = await apiClient.post(
    `/merchant/shops/${shopId}/inventory`,
    payload
  );
  return response.data;
}

export async function updateInventoryItem(shopId, itemId, payload) {
  const response = await apiClient.patch(
    `/merchant/shops/${shopId}/inventory/${itemId}`,
    payload
  );
  return response.data;
}

export async function getInventoryLedger(shopId, itemId) {
  const response = await apiClient.get(
    `/merchant/shops/${shopId}/inventory/${itemId}/ledger`
  );
  return response.data;
}

export async function listInventoryMovements(shopId, itemId, params) {
  const response = await apiClient.get(
    `/merchant/shops/${shopId}/inventory/${itemId}/movements`,
    { params: cleanParams(params) }
  );
  return response.data;
}

// Customers
export async function listShopCustomers(shopId, params) {
  const response = await apiClient.get(`/merchant/shops/${shopId}/customers`, {
    params: cleanParams(params),
  });
  return response.data;
}

export async function createCustomer(shopId, payload) {
  const response = await apiClient.post(
    `/merchant/shops/${shopId}/customers`,
    payload
  );
  return response.data;
}

export async function updateCustomer(shopId, customerId, payload) {
  const response = await apiClient.patch(
    `/merchant/shops/${shopId}/customers/${customerId}`,
    payload
  );
  return response.data;
}

// Distributions
export async function listShopDistributions(shopId, params) {
  const response = await apiClient.get(
    `/merchant/shops/${shopId}/distributions`,
    { params: cleanParams(params) }
  );
  return response.data;
}

export async function createDistribution(shopId, payload) {
  const response = await apiClient.post(
    `/merchant/shops/${shopId}/distributions`,
    payload
  );
  return response.data;
}

export async function getDistributionDetail(shopId, transactionId) {
  const response = await apiClient.get(
    `/merchant/shops/${shopId}/distributions/${transactionId}`
  );
  return response.data;
}
