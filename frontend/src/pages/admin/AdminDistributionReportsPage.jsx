import { useCallback, useEffect, useState } from "react";
import { BarChart3, Boxes, ClipboardCheck, Users } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import SimpleBarChart from "../../components/common/SimpleBarChart";
import StatCard from "../../components/common/StatCard";
import {
  getCustomersReport,
  getDistributionsReport,
  listMerchants,
  listShops,
} from "../../services/adminService";
import {
  extractApiError,
  formatCurrency,
  formatDate,
  formatDateTime,
  formatQuantity,
} from "../../utils/formatters";

export default function AdminDistributionReportsPage() {
  const [shops, setShops] = useState([]);
  const [merchants, setMerchants] = useState([]);

  const [shopId, setShopId] = useState("");
  const [merchantId, setMerchantId] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [skip, setSkip] = useState(0);
  const limit = 10;

  const [distReport, setDistReport] = useState(null);
  const [custReport, setCustReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([listShops({ limit: 100 }), listMerchants({ limit: 100 })])
      .then(([sRes, mRes]) => {
        setShops(sRes.items || []);
        setMerchants(mRes.items || []);
      })
      .catch(() => {});
  }, []);

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [dRes, cRes] = await Promise.all([
        getDistributionsReport({
          shop_id: shopId,
          merchant_id: merchantId,
          from_date: fromDate,
          to_date: toDate,
          skip,
          limit,
        }),
        getCustomersReport({ shop_id: shopId }),
      ]);
      setDistReport(dRes);
      setCustReport(cRes);
    } catch (err) {
      setError(extractApiError(err, "Failed to load oversight reports."));
    } finally {
      setLoading(false);
    }
  }, [shopId, merchantId, fromDate, toDate, skip]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const txColumns = [
    {
      key: "distributed_at",
      label: "Date & Time",
      render: (tx) => (
        <span className="whitespace-nowrap text-xs text-slate-600">
          {formatDateTime(tx.distributed_at)}
        </span>
      ),
    },
    {
      key: "customer",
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
    {
      key: "item_name",
      label: "Commodity",
      render: (tx) => (
        <span className="font-medium text-slate-900">
          {tx.item_name} ({tx.unit})
        </span>
      ),
    },
    {
      key: "quantity_distributed",
      label: "Quantity",
      render: (tx) => `${formatQuantity(tx.quantity_distributed)} ${tx.unit}`,
    },
    {
      key: "unit_price",
      label: "Unit Price",
      render: (tx) => formatCurrency(tx.unit_price),
    },
    {
      key: "total_amount",
      label: "Total Amount",
      render: (tx) => (
        <span className="font-semibold text-slate-900">
          {formatCurrency(tx.total_amount)}
        </span>
      ),
    },
    { key: "merchant_name", label: "Merchant" },
  ];

  const customerColumns = [
    {
      key: "shop",
      label: "Ration Shop",
      render: (r) => (
        <div>
          <p className="font-medium text-slate-900">{r.shop_name}</p>
          <p className="font-mono text-xs text-slate-500">{r.shop_code}</p>
        </div>
      ),
    },
    { key: "total_customers", label: "Total Customers" },
    {
      key: "active_customers",
      label: "Active",
      render: (r) => (
        <span className="font-semibold text-emerald-700">
          {r.active_customers}
        </span>
      ),
    },
    {
      key: "inactive_customers",
      label: "Inactive",
      render: (r) => (
        <span className="text-slate-600">{r.inactive_customers}</span>
      ),
    },
  ];

  const shopChartData = (distReport?.shop_wise || []).map((s) => ({
    label: `${s.shop_name} (${s.shop_code})`,
    value: Number(s.total_amount || 0),
    qty: `${formatQuantity(s.total_quantity)} units`,
  }));

  const dateChartData = (distReport?.date_wise || []).map((d) => ({
    label: formatDate(d.distribution_date),
    value: Number(d.total_amount || 0),
    cnt: `${d.transaction_count} txns`,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">
          Distribution &amp; Customer Reports
        </h2>
        <p className="text-sm text-slate-600">
          Read-only distribution history, shop-wise and date-wise totals, and
          aggregated customer counts.
        </p>
      </div>

      <AlertBanner variant="error" message={error} onDismiss={() => setError("")} />

      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-4">
        <select
          value={shopId}
          onChange={(e) => {
            setSkip(0);
            setShopId(e.target.value);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Ration Shops</option>
          {shops.map((s) => (
            <option key={s.id} value={s.id}>
              {s.shop_name} ({s.shop_code})
            </option>
          ))}
        </select>
        <select
          value={merchantId}
          onChange={(e) => {
            setSkip(0);
            setMerchantId(e.target.value);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Merchants</option>
          {merchants.map((m) => (
            <option key={m.id} value={m.id}>
              {m.full_name}
            </option>
          ))}
        </select>
        <input
          type="date"
          value={fromDate}
          onChange={(e) => {
            setSkip(0);
            setFromDate(e.target.value);
          }}
          aria-label="From date"
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          type="date"
          value={toDate}
          onChange={(e) => {
            setSkip(0);
            setToDate(e.target.value);
          }}
          aria-label="To date"
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
      </div>

      {distReport ? (
        <>
          <section className="grid gap-4 sm:grid-cols-4">
            <StatCard
              title="Filtered Transactions"
              value={distReport.totals.total_transactions}
              icon={ClipboardCheck}
              accent="brand"
            />
            <StatCard
              title="Total Quantity"
              value={formatQuantity(distReport.totals.total_quantity)}
              icon={Boxes}
              accent="indigo"
            />
            <StatCard
              title="Total Value"
              value={formatCurrency(distReport.totals.total_amount)}
              icon={BarChart3}
              accent="emerald"
            />
            <StatCard
              title="Registered Beneficiaries"
              value={custReport?.totals?.total ?? 0}
              subtitle={`${custReport?.totals?.active ?? 0} active`}
              icon={Users}
              accent="brand"
            />
          </section>

          <section className="grid gap-6 lg:grid-cols-2">
            <SimpleBarChart
              title="Shop-wise Distribution Totals"
              data={shopChartData}
              secondaryKey="qty"
              formatValue={(v) => formatCurrency(v)}
              barColorClass="bg-brand-600"
            />
            <SimpleBarChart
              title="Date-wise Distribution Totals"
              data={dateChartData}
              secondaryKey="cnt"
              formatValue={(v) => formatCurrency(v)}
              barColorClass="bg-indigo-600"
            />
          </section>
        </>
      ) : null}

      <div className="space-y-3">
        <h3 className="text-base font-semibold text-slate-900">
          Distribution Transaction Log
        </h3>
        <DataTable
          columns={txColumns}
          rows={distReport?.records?.items || []}
          loading={loading}
          emptyTitle="No matching distributions"
          emptyDescription="Adjust date, shop, or merchant filters to view distribution records."
          pagination={{
            skip,
            limit,
            total: distReport?.records?.total || 0,
            onPageChange: setSkip,
          }}
        />
      </div>

      <div className="space-y-3">
        <h3 className="text-base font-semibold text-slate-900">
          Aggregated Shop-wise Customer Statistics (Privacy-Preserving)
        </h3>
        <DataTable
          columns={customerColumns}
          rows={custReport?.by_shop || []}
          rowKey={(r) => r.shop_id}
          loading={loading}
          emptyTitle="No customer statistics yet"
          emptyDescription="Statistics update automatically as shops register beneficiaries."
        />
      </div>
    </div>
  );
}
