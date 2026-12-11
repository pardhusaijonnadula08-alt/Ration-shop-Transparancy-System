import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, PackagePlus } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import Modal from "../../components/common/Modal";
import StatusBadge from "../../components/common/StatusBadge";
import {
  createStockReceipt,
  getLowStockReport,
  listShops,
} from "../../services/adminService";
import {
  extractApiError,
  formatQuantity,
  todayIsoDate,
} from "../../utils/formatters";

export default function AdminLowStockPage() {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 12;

  const [shops, setShops] = useState([]);
  const [shopId, setShopId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  // Quick replenishment receipt modal
  const [targetItem, setTargetItem] = useState(null);
  const [quantityReceived, setQuantityReceived] = useState("");
  const [referenceNumber, setReferenceNumber] = useState("");
  const [receivedDate, setReceivedDate] = useState(todayIsoDate());
  const [remarks, setRemarks] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  useEffect(() => {
    listShops({ limit: 100 })
      .then((res) => setShops(res.items || []))
      .catch(() => {});
  }, []);

  const loadLowStock = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await getLowStockReport({ shop_id: shopId, skip, limit });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load low-stock report."));
    } finally {
      setLoading(false);
    }
  }, [shopId, skip]);

  useEffect(() => {
    loadLowStock();
  }, [loadLowStock]);

  const openReplenishModal = (item) => {
    setTargetItem(item);
    setQuantityReceived("");
    setReferenceNumber("");
    setReceivedDate(todayIsoDate());
    setRemarks("Low-stock replenishment");
    setFormError("");
  };

  const handleReplenish = async (e) => {
    e.preventDefault();
    if (!targetItem) return;
    setFormError("");
    setSaving(true);
    try {
      await createStockReceipt(targetItem.shop_id, targetItem.id, {
        quantity_received: quantityReceived,
        reference_number: referenceNumber,
        received_date: receivedDate,
        remarks: remarks.trim() || null,
      });
      setFeedback(
        `Replenished ${targetItem.item_name} at ${targetItem.shop_code} by +${quantityReceived} ${targetItem.unit}.`
      );
      setTargetItem(null);
      await loadLowStock();
    } catch (err) {
      setFormError(extractApiError(err, "Replenishment receipt failed."));
    } finally {
      setSaving(false);
    }
  };

  const columns = [
    {
      key: "shop",
      label: "Ration Shop",
      render: (r) => (
        <div>
          <p className="font-semibold text-slate-900">{r.shop_name}</p>
          <p className="font-mono text-xs text-slate-500">{r.shop_code}</p>
        </div>
      ),
    },
    { key: "item_name", label: "Commodity" },
    {
      key: "quantity_available",
      label: "Available",
      render: (r) => (
        <span className="font-bold text-rose-700">
          {formatQuantity(r.quantity_available)} {r.unit}
        </span>
      ),
    },
    {
      key: "minimum_threshold",
      label: "Min Threshold",
      render: (r) => (
        <span className="text-slate-700">
          {formatQuantity(r.minimum_threshold)} {r.unit}
        </span>
      ),
    },
    {
      key: "status",
      label: "Alert",
      render: () => <StatusBadge value="LOW_STOCK" label="Replenish Needed" />,
    },
    {
      key: "actions",
      label: "Action",
      render: (r) => (
        <button
          type="button"
          onClick={() => openReplenishModal(r)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
        >
          <PackagePlus className="h-3.5 w-3.5" />
          Record Receipt
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="rounded-lg bg-amber-100 p-2 text-amber-700">
            <AlertTriangle className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-900">
              Low-Stock Monitoring
            </h2>
            <p className="text-sm text-slate-600">
              Commodities whose available quantity has dropped to or below their
              minimum threshold.
            </p>
          </div>
        </div>
        <select
          value={shopId}
          onChange={(e) => {
            setSkip(0);
            setShopId(e.target.value);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Ration Shops</option>
          {shops.map((s) => (
            <option key={s.id} value={s.id}>
              {s.shop_name} ({s.shop_code})
            </option>
          ))}
        </select>
      </div>

      <AlertBanner
        variant="success"
        message={feedback}
        onDismiss={() => setFeedback("")}
      />
      <AlertBanner variant="error" message={error} onDismiss={() => setError("")} />

      <DataTable
        columns={columns}
        rows={rows}
        loading={loading}
        emptyTitle="All commodity stocks are healthy"
        emptyDescription="No commodities are currently below or at their minimum threshold."
        pagination={{ skip, limit, total, onPageChange: setSkip }}
      />

      <Modal
        open={Boolean(targetItem)}
        onClose={() => setTargetItem(null)}
        title={
          targetItem
            ? `Replenish ${targetItem.item_name}`
            : "Record Stock Receipt"
        }
        subtitle={
          targetItem
            ? `${targetItem.shop_name} (${targetItem.shop_code}) • Available: ${formatQuantity(
                targetItem.quantity_available
              )} ${targetItem.unit}`
            : ""
        }
      >
        <AlertBanner variant="error" message={formError} className="mb-4" />
        <form onSubmit={handleReplenish} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Quantity Received ({targetItem?.unit})
              </label>
              <input
                type="number"
                step="0.01"
                min="0.01"
                required
                value={quantityReceived}
                onChange={(e) => setQuantityReceived(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Received Date
              </label>
              <input
                type="date"
                required
                value={receivedDate}
                onChange={(e) => setReceivedDate(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Reference / Challan Number
            </label>
            <input
              type="text"
              required
              minLength={3}
              value={referenceNumber}
              onChange={(e) => setReferenceNumber(e.target.value.toUpperCase())}
              placeholder="e.g., FCI-2026-009"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm uppercase"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Remarks
            </label>
            <input
              type="text"
              maxLength={255}
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setTargetItem(null)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
            >
              {saving ? "Recording..." : "Save Stock Receipt"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
