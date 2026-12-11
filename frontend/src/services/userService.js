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

export async function getUserProfile() {
  const response = await apiClient.get("/user/profile");
  return response.data;
}

export async function changeUserPassword(payload) {
  const response = await apiClient.post("/user/change-password", payload);
  return response.data;
}

export async function getUserDashboard() {
  const response = await apiClient.get("/user/dashboard");
  return response.data;
}

export async function listPublicShops(params) {
  const response = await apiClient.get("/user/shops", {
    params: cleanParams(params),
  });
  return response.data;
}

export async function getPublicShopDetail(shopId) {
  const response = await apiClient.get(`/user/shops/${shopId}`);
  return response.data;
}

export async function listPublicShopInventory(shopId, params) {
  const response = await apiClient.get(`/user/shops/${shopId}/inventory`, {
    params: cleanParams(params),
  });
  return response.data;
}

export async function listPublicCommodities(params) {
  const response = await apiClient.get("/user/commodities", {
    params: cleanParams(params),
  });
  return response.data;
}
