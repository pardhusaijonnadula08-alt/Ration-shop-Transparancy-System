import apiClient from "./apiClient";

export async function fetchApiHealth() {
  const response = await apiClient.get("/health");
  return response.data;
}

export async function fetchDatabaseHealth() {
  const response = await apiClient.get("/health/db");
  return response.data;
}
