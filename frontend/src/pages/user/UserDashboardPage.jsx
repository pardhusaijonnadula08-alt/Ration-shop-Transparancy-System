import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Boxes, CheckCircle2, RefreshCw, Store } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import StatCard from "../../components/common/StatCard";
import StatusBadge from "../../components/common/StatusBadge";
import { getUserDashboard } from "../../services/userService";
import {
  extractApiError,
  formatCurrency,
  formatQuantity,
} from "../../utils/formatters";

export default function UserDashboardPage() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await getUserDashboard();
      setData(res);
    } catch (err) {
      setError(extractApiError(err, "Failed to load user dashboard."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  if (loading) {
    return <LoadingSpinner label="Loading ration shops and commodity availability..." />;
  }

  const shopColumns = [
    {
      key: "shop",
      label: "Ration Shop",
      render: (s) => (
        <button
          type="button"
          onClick={() => navigate(`/user/shops/${s.shop_id}`)}
          className="text-left hover:underline"
        >
          <p className="font-semibold text-brand-700">{s.shop_name}</p>
          <p className="font-mono text-xs text-slate-500">{s.shop_code}</p>
        </button>
      ),
    },
    {
      key: "location",
      label: "District / State",
      render: (s) => (
        <span className="text-xs text-slate-700">
          {s.district}, {s.state}
        </span>
      ),
    },
    {
      key: "status",
      label: "Status",
      render: (s) => (
        <StatusBadge
          value={s.has_active_merchant ? "ACTIVE" : "UNASSIGNED"}
          label={s.has_active_merchant ? "Active" : "Unassigned"}
        />
      ),
    },
    { key: "commodity_count", label: "Commodities" },
    {
      key: "total_stock_quantity",
      label: "Available Stock Qty",
      render: (s) => (
        <span className="font-semibold text-slate-900">
          {formatQuantity(s.total_stock_quantity)}
        </span>
      ),
    },
  ];

  const commodityColumns = [
    {
      key: "item_name",
      label: "Commodity",
      render: (c) => (
        <div>
          <p className="font-semibold text-slate-900">{c.item_name}</p>
          <p className="text-xs text-slate-500">Unit: {c.unit}</p>
        </div>
      ),
    },
    {
      key: "shop",
      label: "Ration Shop",
      render: (c) => (
        <button
          type="button"
          onClick={() => navigate(`/user/shops/${c.shop_id}`)}
          className="text-left hover:underline"
        >
          <p className="font-medium text-brand-700">{c.shop_name}</p>
          <p className="font-mono text-xs text-slate-500">{c.shop_code}</p>
        </button>
      ),
    },
    {
      key: "available_stock",
      label: "Available Quantity",
      render: (c) => (
        <span className="font-semibold text-slate-900">
          {formatQuantity(c.available_stock)} {c.unit}
        </span>
      ),
    },
    {
      key: "price_per_unit",
      label: "Price / Unit",
      render: (c) => (
        <span className="font-semibold text-slate-900">
          {formatCurrency(c.price_per_unit)}
        </span>
      ),
    },
    {
      key: "availability",
      label: "Availability",
      render: (c) => (
        <StatusBadge
          value={c.is_available ? "IN_STOCK" : "INACTIVE"}
          label={c.is_available ? "Available" : "Out of Stock"}
        />
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Citizen User Dashboard
          </h2>
          <p className="text-sm text-slate-600">
            Browse registered ration shops, available commodities, current
            quantities, and official prices.
          </p>
        </div>
        <button
          type="button"
          onClick={loadDashboard}
          className="inline-flex items-center gap-1.5 self-start rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      <AlertBanner variant="error" message={error} onDismiss={() => setError("")} />

      {data ? (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              title="Registered Ration Shops"
              value={data.total_shops}
              subtitle="Available to browse"
              icon={Store}
              accent="brand"
              onClick={() => navigate("/user/shops")}
            />
            <StatCard
              title="Active Shops"
              value={data.active_shops}
              subtitle="With active merchant assignment"
              icon={CheckCircle2}
              accent="emerald"
              onClick={() => navigate("/user/shops")}
            />
            <StatCard
              title="Listed Commodities"
              value={data.total_commodities}
              subtitle="Across all ration shops"
              icon={Boxes}
              accent="indigo"
              onClick={() => navigate("/user/commodities")}
            />
            <StatCard
              title="In-Stock Commodities"
              value={data.in_stock_commodities}
              subtitle="Currently available for pickup"
              icon={Boxes}
              accent="emerald"
              onClick={() => navigate("/user/commodities")}
            />
          </section>

          <div className="space-y-3">
            <h3 className="text-base font-semibold text-slate-900">
              Ration Shops Overview
            </h3>
            <DataTable
              columns={shopColumns}
              rows={data.shop_stock_summary || []}
              rowKey={(r) => r.shop_id}
              emptyTitle="No ration shops registered yet"
              emptyDescription="Registered ration shops and their stock availability will appear here."
            />
          </div>

          <div className="space-y-3">
            <h3 className="text-base font-semibold text-slate-900">
              Commodity Availability &amp; Official Prices
            </h3>
            <DataTable
              columns={commodityColumns}
              rows={data.featured_commodities || []}
              emptyTitle="No commodities listed yet"
              emptyDescription="Commodities registered by shop merchants will appear here."
            />
          </div>
        </>
      ) : null}
    </div>
  );
}
