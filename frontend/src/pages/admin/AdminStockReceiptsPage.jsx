import { useCallback, useEffect, useState } from "react";
import { PackagePlus } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import Modal from "../../components/common/Modal";
import {
  createStockReceipt,
  getInventoryReport,
  getStockReceiptsReport,
  listShops,
} from "../../services/adminService";
import {
  extractApiError,
  formatDate,
  formatDateTime,
  formatQuantity,
  todayIsoDate,
} from "../../utils/formatters";

export default function AdminStockReceiptsPage() {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 12;

  const [shops, setShops] = useState([]);
  const [filterShopId, setFilterShopId] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  // Receipt creation modal
  const [modalOpen, setModalOpen] = useState(false);
  const [receiptShopId, setReceiptShopId] = useState("");
  const [shopItems, setShopItems] = useState([]);
  const [receiptItemId, setReceiptItemId] = useState("");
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

  const loadReceipts = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await getStockReceiptsReport({
        shop_id: filterShopId,
        from_date: fromDate,
        to_date: toDate,
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load stock receipts."));
    } finally {
      setLoading(false);
    }
  }, [filterShopId, fromDate, toDate, skip]);

  useEffect(() => {
    loadReceipts();
  }, [loadReceipts]);

  const loadShopItemsForReceipt = async (targetShopId) => {
    setShopItems([]);
    setReceiptItemId("");
    if (!targetShopId) return;
    try {
      const res = await getInventoryReport({ shop_id: targetShopId, limit: 100 });
      const items = res.items || [];
      setShopItems(items);
      if (items[0]?.id) setReceiptItemId(String(items[0].id));
    } catch {
      setShopItems([]);
    }
  };

  const openModal = () => {
    const initialShopId = filterShopId || (shops[0]?.id ? String(shops[0].id) : "");
    setReceiptShopId(initialShopId);
    setQuantityReceived("");
    setReferenceNumber("");
    setReceivedDate(todayIsoDate());
    setRemarks("");
    setFormError("");
    setModalOpen(true);
    if (initialShopId) {
      loadShopItemsForReceipt(initialShopId);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    try {
      await createStockReceipt(receiptShopId, receiptItemId, {
        quantity_received: quantityReceived,
        reference_number: referenceNumber,
        received_date: receivedDate,
        remarks: remarks.trim() || null,
      });
      setFeedback(
        `Recorded stock receipt "${referenceNumber.toUpperCase()}" (+${quantityReceived}).`
      );
      setModalOpen(false);
      await loadReceipts();
    } catch (err) {
      setFormError(extractApiError(err, "Failed to record stock receipt."));
    } finally {
      setSaving(false);
    }
  };

  const columns = [
    {
      key: "reference_number",
      label: "Reference No.",
      render: (r) => (
        <span className="rounded bg-emerald-50 px-2 py-0.5 font-mono text-xs font-semibold text-emerald-800">
          {r.reference_number}
        </span>
      ),
    },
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
    {
      key: "item_name",
      label: "Commodity",
      render: (r) => <span className="font-semibold text-slate-900">{r.item_name}</span>,
    },
    {
      key: "quantity_received",
      label: "Qty Received",
      render: (r) => (
        <span className="font-semibold text-emerald-700">
          + {formatQuantity(r.quantity_received)} {r.unit}
        </span>
      ),
    },
    {
      key: "received_date",
      label: "Received Date",
      render: (r) => formatDate(r.received_date),
    },
    {
      key: "remarks",
      label: "Remarks",
      render: (r) => (
        <span className="text-xs text-slate-600">{r.remarks || "—"}</span>
      ),
    },
    {
      key: "created_at",
      label: "Logged At",
      render: (r) => (
        <span className="text-xs text-slate-500">
          {formatDateTime(r.created_at)}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Admin Stock Receipts
          </h2>
          <p className="text-sm text-slate-600">
            Record physical supply dispatches arriving from government depots to
            update inventory &amp; ledger atomically.
          </p>
        </div>
        <button
          type="button"
          onClick={openModal}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700"
        >
          <PackagePlus className="h-4 w-4" />
          Record Stock Receipt
        </button>
      </div>

      <AlertBanner
        variant="success"
        message={feedback}
        onDismiss={() => setFeedback("")}
      />
      <AlertBanner variant="error" message={error} onDismiss={() => setError("")} />

      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-3">
        <select
          value={filterShopId}
          onChange={(e) => {
            setSkip(0);
            setFilterShopId(e.target.value);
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
        emptyTitle="No stock receipts recorded"
        emptyDescription="Record a physical supply receipt to replenish a ration shop commodity."
        pagination={{ skip, limit, total, onPageChange: setSkip }}
      />

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Record Physical Stock Receipt"
        subtitle="Unique reference number prevents duplicate depot receipt entries."
      >
        <AlertBanner variant="error" message={formError} className="mb-4" />
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Ration Shop
            </label>
            <select
              required
              value={receiptShopId}
              onChange={(e) => {
                setReceiptShopId(e.target.value);
                loadShopItemsForReceipt(e.target.value);
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Select shop...</option>
              {shops.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.shop_name} ({s.shop_code})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Commodity
            </label>
            <select
              required
              value={receiptItemId}
              onChange={(e) => setReceiptItemId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">
                {shopItems.length === 0
                  ? "No commodities configured in selected shop"
                  : "Select commodity..."}
              </option>
              {shopItems.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.item_name} (Current: {formatQuantity(item.quantity_available)}{" "}
                  {item.unit})
                </option>
              ))}
            </select>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Quantity Received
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
              Depot Reference / Challan Number
            </label>
            <input
              type="text"
              required
              minLength={3}
              maxLength={80}
              value={referenceNumber}
              onChange={(e) => setReferenceNumber(e.target.value.toUpperCase())}
              placeholder="e.g., FCI-2026-001"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm uppercase"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Remarks (Optional)
            </label>
            <input
              type="text"
              maxLength={255}
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              placeholder="e.g., Monthly FCI allotment truck #4"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving || !receiptShopId || !receiptItemId}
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
