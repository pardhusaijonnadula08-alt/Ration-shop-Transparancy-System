import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  Boxes,
  ClipboardList,
  Link2,
  PackagePlus,
  RefreshCw,
  Store,
  UserCheck,
  Users,
} from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import SimpleBarChart from "../../components/common/SimpleBarChart";
import StatCard from "../../components/common/StatCard";
import { getAdminDashboard } from "../../services/adminService";
import {
  extractApiError,
  formatCurrency,
  formatDate,
  formatQuantity,
} from "../../utils/formatters";

export default function AdminDashboardPage() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await getAdminDashboard();
      setData(res);
    } catch (err) {
      setError(extractApiError(err, "Failed to load administrator dashboard."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  if (loading) {
    return <LoadingSpinner label="Loading oversight dashboard metrics..." />;
  }

  const shopChartData = (data?.shop_wise_distributions || []).map((row) => ({
    label: `${row.shop_name} (${row.shop_code})`,
    value: Number(row.total_amount || 0),
    qty: `${formatQuantity(row.total_quantity)} units`,
  }));

  const dateChartData = (data?.recent_date_distributions || []).map((row) => ({
    label: formatDate(row.distribution_date),
    value: Number(row.total_amount || 0),
    count: `${row.transaction_count} txns`,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Administrator Oversight Dashboard
          </h2>
          <p className="text-sm text-slate-600">
            Real-time operational metrics across all shops, merchants, stock, and
            distributions.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => navigate("/admin/stock-receipts")}
            className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-brand-700"
          >
            <PackagePlus className="h-4 w-4" />
            Record Stock Receipt
          </button>
          <button
            type="button"
            onClick={loadDashboard}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      </div>

      <AlertBanner variant="error" message={error} onDismiss={() => setError("")} />

      {data ? (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <StatCard
              title="Merchants"
              value={data.merchants.total}
              subtitle={`${data.merchants.active} active • ${data.merchants.inactive} inactive • ${data.merchants.suspended} suspended`}
              icon={UserCheck}
              accent="brand"
              onClick={() => navigate("/admin/merchants")}
            />
            <StatCard
              title="Ration Shops"
              value={data.total_ration_shops}
              subtitle={`${data.active_assignments} active shop assignments`}
              icon={Store}
              accent="indigo"
              onClick={() => navigate("/admin/shops")}
            />
            <StatCard
              title="Inventory & Alerts"
              value={`${data.total_inventory_items} Items`}
              subtitle={`${data.low_stock_items} low-stock alerts`}
              icon={
                data.low_stock_items > 0 ? AlertTriangle : Boxes
              }
              accent={data.low_stock_items > 0 ? "amber" : "emerald"}
              onClick={() =>
                navigate(
                  data.low_stock_items > 0
                    ? "/admin/low-stock"
                    : "/admin/inventory"
                )
              }
            />
            <StatCard
              title="Registered Users"
              value={data.users?.total ?? 0}
              subtitle={`${data.users?.active ?? 0} active • ${data.users?.inactive ?? 0} inactive portal accounts`}
              icon={Users}
              accent="brand"
            />
            <StatCard
              title="Ration Card Customers"
              value={data.customers.total}
              subtitle={`${data.customers.active} active • ${data.customers.inactive} inactive beneficiaries`}
              icon={Users}
              accent="emerald"
              onClick={() => navigate("/admin/reports")}
            />
          </section>

          <section className="grid gap-4 sm:grid-cols-3">
            <StatCard
              title="Distribution Transactions"
              value={data.distributions.total_transactions}
              subtitle="Verified backend sales & quotas"
              icon={ClipboardList}
              accent="brand"
              onClick={() => navigate("/admin/reports")}
            />
            <StatCard
              title="Total Quantity Distributed"
              value={formatQuantity(data.distributions.total_quantity)}
              subtitle="Combined KG / Litre / Unit volume"
              icon={Boxes}
              accent="indigo"
            />
            <StatCard
              title="Total Distribution Value"
              value={formatCurrency(data.distributions.total_amount)}
              subtitle="Calculated from server price snapshots"
              icon={Link2}
              accent="emerald"
            />
          </section>

          <section className="grid gap-6 lg:grid-cols-2">
            <SimpleBarChart
              title="Shop-wise Distribution Value"
              subtitle="Aggregated total distributed amount per ration shop"
              data={shopChartData}
              secondaryKey="qty"
              formatValue={(val) => formatCurrency(val)}
              barColorClass="bg-brand-600"
              emptyText="No shop distributions recorded yet."
            />
            <SimpleBarChart
              title="Recent Daily Distribution Trend"
              subtitle="Daily ration distribution totals"
              data={dateChartData}
              secondaryKey="count"
              formatValue={(val) => formatCurrency(val)}
              barColorClass="bg-emerald-600"
              emptyText="No recent daily distribution activity."
            />
          </section>
        </>
      ) : null}
    </div>
  );
}
