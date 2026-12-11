import apiClient from "./apiClient";

export async function loginAdmin(payload) {
  const response = await apiClient.post("/auth/admin/login", payload);
  return response.data;
}

export async function loginMerchant(payload) {
  const response = await apiClient.post("/auth/merchant/login", payload);
  return response.data;
}

export async function registerUser(payload) {
  const response = await apiClient.post("/auth/user/register", payload);
  return response.data;
}

export async function loginUser(payload) {
  const response = await apiClient.post("/auth/user/login", payload);
  return response.data;
}

export async function logoutUser() {
  const response = await apiClient.post("/auth/user/logout");
  return response.data;
}

export async function fetchCurrentUser() {
  const response = await apiClient.get("/auth/me");
  return response.data;
}

export async function changeAdminPassword(payload) {
  const response = await apiClient.post("/auth/admin/change-password", payload);
  return response.data;
}
