import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  Boxes,
  ClipboardCheck,
  Plus,
  Send,
  Store,
  Users,
} from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import EmptyState from "../../components/common/EmptyState";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import StatCard from "../../components/common/StatCard";
import ShopSelectorBar from "../../components/merchant/ShopSelectorBar";
import { useMerchantShops } from "../../hooks/useMerchantShops";
import {
  listShopCustomers,
  listShopDistributions,
  listShopInventory,
  listShopLowStock,
} from "../../services/merchantService";
import {
  extractApiError,
  formatCurrency,
  formatDateTime,
  formatQuantity,
} from "../../utils/formatters";

export default function MerchantDashboardPage() {
  const navigate = useNavigate();
  const {
    shops,
    selectedShop,
    selectedShopId,
    setSelectedShopId,
    loading: shopsLoading,
    error: shopsError,
  } = useMerchantShops();

  const [stats, setStats] = useState({
    inventoryCount: 0,
    lowStockCount: 0,
    customerCount: 0,
    distributionCount: 0,
  });
  const [lowStockItems, setLowStockItems] = useState([]);
  const [recentDistributions, setRecentDistributions] = useState([]);
  const [loadingData, setLoadingData] = useState(false);
  const [error, setError] = useState("");

  const loadShopMetrics = useCallback(async () => {
    if (!selectedShopId) return;
    setLoadingData(true);
    setError("");
    try {
      const [invRes, lowRes, custRes, distRes] = await Promise.all([
        listShopInventory(selectedShopId, { limit: 1 }),
        listShopLowStock(selectedShopId, { limit: 5 }),
        listShopCustomers(selectedShopId, { is_active: true, limit: 1 }),
        listShopDistributions(selectedShopId, { limit: 5 }),
      ]);
      setStats({
        inventoryCount: invRes.total || 0,
        lowStockCount: lowRes.total || 0,
        customerCount: custRes.total || 0,
        distributionCount: distRes.total || 0,
      });
      setLowStockItems(lowRes.items || []);
      setRecentDistributions(distRes.items || []);
    } catch (err) {
      setError(extractApiError(err, "Failed to load shop overview."));
    } finally {
      setLoadingData(false);
    }
  }, [selectedShopId]);

  useEffect(() => {
    loadShopMetrics();
  }, [loadShopMetrics]);

  if (shopsLoading) {
    return <LoadingSpinner label="Loading assigned shops..." />;
  }

  const distColumns = [
    {
      key: "distributed_at",
      label: "Date",
      render: (tx) => (
        <span className="text-xs text-slate-500">
          {formatDateTime(tx.distributed_at)}
        </span>
      ),
    },
    {
      key: "customer_name",
      label: "Beneficiary",
      render: (tx) => (
        <div>
          <p className="font-medium text-slate-900">{tx.customer_name}</p>
          <p className="font-mono text-xs text-slate-500">
            {tx.ration_card_number}
          </p>
        </div>
      ),
    },
    { key: "item_name", label: "Commodity" },
    {
      key: "quantity_distributed",
      label: "Qty",
      render: (tx) => `${formatQuantity(tx.quantity_distributed)} ${tx.unit}`,
    },
    {
      key: "total_amount",
      label: "Amount",
      render: (tx) => (
        <span className="font-semibold text-slate-900">
          {formatCurrency(tx.total_amount)}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Merchant Operations Dashboard
          </h2>
          <p className="text-sm text-slate-600">
            Manage commodities, beneficiaries, and transparent ration
            distributions for your assigned shops.
          </p>
        </div>
        {selectedShop ? (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => navigate("/merchant/inventory?action=add")}
              className="inline-flex items-center gap-2 rounded-lg border border-brand-600 bg-white px-4 py-2 text-sm font-semibold text-brand-700 shadow-sm hover:bg-brand-50"
            >
              <Plus className="h-4 w-4" />
              Add Commodity
            </button>
            <button
              type="button"
              onClick={() => navigate("/merchant/distribute")}
              className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700"
            >
              <Send className="h-4 w-4" />
              Distribute Ration
            </button>
          </div>
        ) : null}
      </div>

      <AlertBanner variant="error" message={shopsError || error} />

      {shops.length === 0 ? (
        <EmptyState
          title="No active shop assignments"
          description="You do not currently hold any active ration shop assignment. Contact your administrator to assign a shop."
        />
      ) : (
        <>
          <ShopSelectorBar
            shops={shops}
            selectedShop={selectedShop}
            selectedShopId={selectedShopId}
            onSelectShop={setSelectedShopId}
          />

          {loadingData ? (
            <LoadingSpinner label="Loading shop metrics..." />
          ) : (
            <>
              <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <StatCard
                  title="Assigned Shops"
                  value={shops.length}
                  subtitle="Active shop authorizations"
                  icon={Store}
                  accent="brand"
                  onClick={() => navigate("/merchant/shops")}
                />
                <StatCard
                  title="Commodities"
                  value={stats.inventoryCount}
                  subtitle={`${stats.lowStockCount} low-stock alerts`}
                  icon={stats.lowStockCount > 0 ? AlertTriangle : Boxes}
                  accent={stats.lowStockCount > 0 ? "amber" : "emerald"}
                  onClick={() => navigate("/merchant/inventory")}
                />
                <StatCard
                  title="Active Customers"
                  value={stats.customerCount}
                  subtitle="Registered cardholders in shop"
                  icon={Users}
                  accent="indigo"
                  onClick={() => navigate("/merchant/customers")}
                />
                <StatCard
                  title="Distributions"
                  value={stats.distributionCount}
                  subtitle="Completed transactions in shop"
                  icon={ClipboardCheck}
                  accent="emerald"
                  onClick={() => navigate("/merchant/distributions")}
                />
              </section>

              {lowStockItems.length > 0 ? (
                <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
                  <div className="flex items-center gap-2 text-sm font-semibold text-amber-900">
                    <AlertTriangle className="h-4 w-4 text-amber-700" />
                    Low-Stock Alert for {selectedShop?.shop_name}
                  </div>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {lowStockItems.map((item) => (
                      <span
                        key={item.id}
                        className="rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs font-medium text-amber-900"
                      >
                        {item.item_name}:{" "}
                        <strong>
                          {formatQuantity(item.quantity_available)} {item.unit}
                        </strong>{" "}
                        (Min: {formatQuantity(item.minimum_threshold)})
                      </span>
                    ))}
                  </div>
                </div>
              ) : null}

              <div className="space-y-3">
                <h3 className="text-base font-semibold text-slate-900">
                  Recent Ration Distributions
                </h3>
                <DataTable
                  columns={distColumns}
                  rows={recentDistributions}
                  emptyTitle="No distributions yet"
                  emptyDescription="Record your first ration distribution using the Distribute Ration button."
                />
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
