import { useCallback, useEffect, useState } from "react";

import { listAssignedShops } from "../services/merchantService";
import { extractApiError } from "../utils/formatters";

const STORAGE_KEY = "ration_merchant_selected_shop_id";

export function useMerchantShops() {
  const [shops, setShops] = useState([]);
  const [selectedShopId, setSelectedShopIdState] = useState(() => {
    return sessionStorage.getItem(STORAGE_KEY) || "";
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const setSelectedShopId = useCallback((shopId) => {
    const strId = shopId ? String(shopId) : "";
    setSelectedShopIdState(strId);
    if (strId) {
      sessionStorage.setItem(STORAGE_KEY, strId);
    } else {
      sessionStorage.removeItem(STORAGE_KEY);
    }
  }, []);

  const refreshShops = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const assigned = await listAssignedShops();
      setShops(assigned || []);

      if (assigned && assigned.length > 0) {
        const stored = sessionStorage.getItem(STORAGE_KEY);
        const match = assigned.find((s) => String(s.id) === stored);
        if (match) {
          setSelectedShopIdState(String(match.id));
        } else {
          const firstId = String(assigned[0].id);
          setSelectedShopIdState(firstId);
          sessionStorage.setItem(STORAGE_KEY, firstId);
        }
      } else {
        setSelectedShopIdState("");
        sessionStorage.removeItem(STORAGE_KEY);
      }
    } catch (err) {
      setError(extractApiError(err, "Failed to load assigned ration shops."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshShops();
  }, [refreshShops]);

  const selectedShop =
    shops.find((s) => String(s.id) === String(selectedShopId)) || null;

  return {
    shops,
    selectedShop,
    selectedShopId,
    setSelectedShopId,
    loading,
    error,
    refreshShops,
  };
}
