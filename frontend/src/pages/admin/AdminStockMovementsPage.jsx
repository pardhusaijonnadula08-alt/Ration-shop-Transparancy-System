import { useCallback, useEffect, useState } from "react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import StatusBadge from "../../components/common/StatusBadge";
import { getStockMovementsReport, listShops } from "../../services/adminService";
import {
  extractApiError,
  formatDateTime,
  formatQuantity,
} from "../../utils/formatters";

export default function AdminStockMovementsPage() {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 15;

  const [shops, setShops] = useState([]);
  const [shopId, setShopId] = useState("");
  const [movementType, setMovementType] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    listShops({ limit: 100 })
      .then((res) => setShops(res.items || []))
      .catch(() => {});
  }, []);

  const loadMovements = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await getStockMovementsReport({
        shop_id: shopId,
        movement_type: movementType,
        from_date: fromDate,
        to_date: toDate,
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load stock movement ledger."));
    } finally {
      setLoading(false);
    }
  }, [shopId, movementType, fromDate, toDate, skip]);

  useEffect(() => {
    loadMovements();
  }, [loadMovements]);

  const isInbound = (type) =>
    ["OPENING_STOCK", "STOCK_RECEIPT", "POSITIVE_ADJUSTMENT"].includes(type);

  const columns = [
    {
      key: "created_at",
      label: "Timestamp",
      render: (m) => (
        <span className="whitespace-nowrap text-xs text-slate-600">
          {formatDateTime(m.created_at)}
        </span>
      ),
    },
    {
      key: "shop",
      label: "Ration Shop",
      render: (m) => (
        <div>
          <p className="font-medium text-slate-900">{m.shop_name}</p>
          <p className="font-mono text-xs text-slate-500">{m.shop_code}</p>
        </div>
      ),
    },
    {
      key: "item_name",
      label: "Commodity",
      render: (m) => <span className="font-semibold text-slate-900">{m.item_name}</span>,
    },
    {
      key: "movement_type",
      label: "Movement Type",
      render: (m) => <StatusBadge value={m.movement_type} />,
    },
    {
      key: "quantity",
      label: "Qty Delta",
      render: (m) => (
        <span
          className={`font-semibold ${
            isInbound(m.movement_type) ? "text-emerald-700" : "text-rose-700"
          }`}
        >
          {isInbound(m.movement_type) ? "+" : "−"} {formatQuantity(m.quantity)}{" "}
          {m.unit}
        </span>
      ),
    },
    {
      key: "balance_after",
      label: "Balance After",
      render: (m) => (
        <span className="font-semibold text-slate-900">
          {formatQuantity(m.balance_after)} {m.unit}
        </span>
      ),
    },
    {
      key: "actor",
      label: "Actor",
      render: (m) => (
        <div className="flex items-center gap-1.5">
          <StatusBadge value={m.recorded_by_role} />
          <span className="text-xs text-slate-500">#{m.recorded_by_id}</span>
        </div>
      ),
    },
    {
      key: "remarks",
      label: "Remarks / Ref",
      render: (m) => (
        <div className="max-w-xs text-xs text-slate-600">
          <p>{m.remarks || "—"}</p>
          {m.stock_receipt_id ? (
            <span className="text-emerald-700">
              Receipt #{m.stock_receipt_id}
            </span>
          ) : null}
          {m.distribution_transaction_id ? (
            <span className="text-blue-700">
              Distribution #{m.distribution_transaction_id}
            </span>
          ) : null}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-slate-900">
          Stock Movement Audit Ledger
        </h2>
        <p className="text-sm text-slate-600">
          Immutable chronological ledger of every opening stock, receipt,
          adjustment, and distribution event.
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
          <option value="">All Shops</option>
          {shops.map((s) => (
            <option key={s.id} value={s.id}>
              {s.shop_name} ({s.shop_code})
            </option>
          ))}
        </select>
        <select
          value={movementType}
          onChange={(e) => {
            setSkip(0);
            setMovementType(e.target.value);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Movement Types</option>
          <option value="OPENING_STOCK">Opening Stock</option>
          <option value="STOCK_RECEIPT">Stock Receipt</option>
          <option value="DISTRIBUTION_DEDUCTION">Distribution Deduction</option>
          <option value="POSITIVE_ADJUSTMENT">Positive Adjustment</option>
          <option value="NEGATIVE_ADJUSTMENT">Negative Adjustment</option>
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

      <DataTable
        columns={columns}
        rows={rows}
        loading={loading}
        emptyTitle="No ledger movements found"
        emptyDescription="Stock movements appear automatically when commodities, receipts, adjustments, or distributions occur."
        pagination={{ skip, limit, total, onPageChange: setSkip }}
      />
    </div>
  );
}
