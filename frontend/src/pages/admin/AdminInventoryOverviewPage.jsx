import { useCallback, useEffect, useState } from "react";
import { Calculator, Scale, Search } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import Modal from "../../components/common/Modal";
import StatusBadge from "../../components/common/StatusBadge";
import {
  createStockAdjustment,
  getAdminItemLedger,
  getInventoryReport,
  listShops,
} from "../../services/adminService";
import {
  extractApiError,
  formatCurrency,
  formatDateTime,
  formatQuantity,
} from "../../utils/formatters";

export default function AdminInventoryOverviewPage() {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 12;

  const [shops, setShops] = useState([]);
  const [shopId, setShopId] = useState("");
  const [lowStockOnly, setLowStockOnly] = useState(false);
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  // Ledger summary modal
  const [ledgerItem, setLedgerItem] = useState(null);
  const [ledgerData, setLedgerData] = useState(null);
  const [ledgerLoading, setLedgerLoading] = useState(false);

  // Stock adjustment modal
  const [adjustItem, setAdjustItem] = useState(null);
  const [adjType, setAdjType] = useState("POSITIVE_ADJUSTMENT");
  const [adjQuantity, setAdjQuantity] = useState("");
  const [adjRemarks, setAdjRemarks] = useState("");
  const [adjSaving, setAdjSaving] = useState(false);
  const [adjError, setAdjError] = useState("");

  useEffect(() => {
    listShops({ limit: 100 })
      .then((res) => setShops(res.items || []))
      .catch(() => {});
  }, []);

  const loadInventory = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await getInventoryReport({
        shop_id: shopId,
        low_stock_only: lowStockOnly ? "true" : undefined,
        search,
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load inventory overview."));
    } finally {
      setLoading(false);
    }
  }, [shopId, lowStockOnly, search, skip]);

  useEffect(() => {
    loadInventory();
  }, [loadInventory]);

  const openLedgerModal = async (row) => {
    setLedgerItem(row);
    setLedgerData(null);
    setLedgerLoading(true);
    try {
      const summary = await getAdminItemLedger(row.shop_id, row.id);
      setLedgerData(summary);
    } catch (err) {
      setError(extractApiError(err, "Failed to load ledger summary."));
      setLedgerItem(null);
    } finally {
      setLedgerLoading(false);
    }
  };

  const openAdjustModal = (row) => {
    setAdjustItem(row);
    setAdjType("POSITIVE_ADJUSTMENT");
    setAdjQuantity("");
    setAdjRemarks("");
    setAdjError("");
  };

  const handleAdjustSubmit = async (e) => {
    e.preventDefault();
    if (!adjustItem) return;
    setAdjError("");
    setAdjSaving(true);
    try {
      await createStockAdjustment(adjustItem.shop_id, adjustItem.id, {
        adjustment_type: adjType,
        quantity: adjQuantity,
        remarks: adjRemarks,
      });
      setFeedback(
        `Recorded ${adjType === "POSITIVE_ADJUSTMENT" ? "+" : "-"}${adjQuantity} ${adjustItem.unit} adjustment for ${adjustItem.item_name} (${adjustItem.shop_code}).`
      );
      setAdjustItem(null);
      await loadInventory();
    } catch (err) {
      setAdjError(extractApiError(err, "Stock adjustment failed."));
    } finally {
      setAdjSaving(false);
    }
  };

  const columns = [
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
      render: (r) => (
        <div>
          <p className="font-semibold text-slate-900">{r.item_name}</p>
          <p className="text-xs text-slate-500">Unit: {r.unit}</p>
        </div>
      ),
    },
    {
      key: "quantity_available",
      label: "Available Stock",
      render: (r) => (
        <span className="font-semibold text-slate-900">
          {formatQuantity(r.quantity_available)} {r.unit}
        </span>
      ),
    },
    {
      key: "minimum_threshold",
      label: "Min Threshold",
      render: (r) => (
        <span className="text-slate-600">
          {formatQuantity(r.minimum_threshold)} {r.unit}
        </span>
      ),
    },
    {
      key: "price_per_unit",
      label: "Unit Price",
      render: (r) => formatCurrency(r.price_per_unit),
    },
    {
      key: "status",
      label: "Stock Status",
      render: (r) => (
        <StatusBadge
          value={r.is_low_stock ? "LOW_STOCK" : "IN_STOCK"}
          label={r.is_low_stock ? "Low Stock" : "Healthy"}
        />
      ),
    },
    {
      key: "updated_at",
      label: "Updated",
      render: (r) => (
        <span className="text-xs text-slate-500">
          {formatDateTime(r.updated_at)}
        </span>
      ),
    },
    {
      key: "actions",
      label: "Ledger & Controls",
      render: (r) => (
        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => openLedgerModal(r)}
            className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <Calculator className="h-3 w-3" />
            Ledger
          </button>
          <button
            type="button"
            onClick={() => openAdjustModal(r)}
            className="inline-flex items-center gap-1 rounded-md border border-brand-200 bg-brand-50 px-2 py-1 text-xs font-medium text-brand-700 hover:bg-brand-100"
          >
            <Scale className="h-3 w-3" />
            Adjust
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-slate-900">
          Cross-Shop Inventory Overview
        </h2>
        <p className="text-sm text-slate-600">
          Read-only commodity balances calculated from the stock ledger, plus
          audited adjustment controls.
        </p>
      </div>

      <AlertBanner
        variant="success"
        message={feedback}
        onDismiss={() => setFeedback("")}
      />
      <AlertBanner variant="error" message={error} onDismiss={() => setError("")} />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          setSkip(0);
          setSearch(searchInput.trim());
        }}
        className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center"
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search commodity (e.g., Rice, Wheat)..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm"
          />
        </div>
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
        <label className="inline-flex cursor-pointer items-center gap-2 text-sm font-medium text-slate-700">
          <input
            type="checkbox"
            checked={lowStockOnly}
            onChange={(e) => {
              setSkip(0);
              setLowStockOnly(e.target.checked);
            }}
            className="h-4 w-4 rounded border-slate-300 text-brand-600"
          />
          Low Stock Only
        </label>
        <button
          type="submit"
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
        >
          Filter
        </button>
      </form>

      <DataTable
        columns={columns}
        rows={rows}
        loading={loading}
        emptyTitle="No inventory commodities found"
        emptyDescription="Merchants register commodities under their assigned shops, then administrators record stock receipts."
        pagination={{ skip, limit, total, onPageChange: setSkip }}
      />

      {/* Ledger Breakdown Modal */}
      <Modal
        open={Boolean(ledgerItem)}
        onClose={() => setLedgerItem(null)}
        title={
          ledgerItem
            ? `Stock Ledger Breakdown — ${ledgerItem.item_name}`
            : "Stock Ledger"
        }
        subtitle={
          ledgerItem
            ? `${ledgerItem.shop_name} (${ledgerItem.shop_code})`
            : ""
        }
      >
        {ledgerLoading ? (
          <LoadingSpinner label="Computing ledger totals..." />
        ) : ledgerData ? (
          <div className="space-y-4">
            <div className="flex items-center justify-between rounded-lg bg-slate-50 px-4 py-3 text-sm">
              <span className="font-medium text-slate-700">
                Ledger Reconciliation Status
              </span>
              <StatusBadge
                value={ledgerData.is_reconciled ? "RECONCILED" : "MISMATCH"}
                label={ledgerData.is_reconciled ? "Reconciled" : "Mismatch"}
              />
            </div>
            <dl className="divide-y divide-slate-100 text-sm">
              <div className="flex justify-between py-2">
                <dt className="text-slate-600">Opening Stock</dt>
                <dd className="font-semibold text-slate-900">
                  + {formatQuantity(ledgerData.opening_stock)} {ledgerData.unit}
                </dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-slate-600">Admin Stock Receipts</dt>
                <dd className="font-semibold text-emerald-700">
                  + {formatQuantity(ledgerData.stock_received)} {ledgerData.unit}
                </dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-slate-600">Positive Adjustments</dt>
                <dd className="font-semibold text-teal-700">
                  + {formatQuantity(ledgerData.positive_adjustments)}{" "}
                  {ledgerData.unit}
                </dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-slate-600">Distributed Stock</dt>
                <dd className="font-semibold text-blue-700">
                  − {formatQuantity(ledgerData.distributed_stock)}{" "}
                  {ledgerData.unit}
                </dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-slate-600">Negative Adjustments</dt>
                <dd className="font-semibold text-orange-700">
                  − {formatQuantity(ledgerData.negative_adjustments)}{" "}
                  {ledgerData.unit}
                </dd>
              </div>
              <div className="flex justify-between py-3 text-base font-bold">
                <dt className="text-slate-900">Calculated Available Stock</dt>
                <dd className="text-brand-700">
                  {formatQuantity(ledgerData.ledger_available_stock)}{" "}
                  {ledgerData.unit}
                </dd>
              </div>
            </dl>
          </div>
        ) : null}
      </Modal>

      {/* Stock Adjustment Modal */}
      <Modal
        open={Boolean(adjustItem)}
        onClose={() => setAdjustItem(null)}
        title={
          adjustItem
            ? `Audited Stock Adjustment — ${adjustItem.item_name}`
            : "Stock Adjustment"
        }
        subtitle={
          adjustItem
            ? `${adjustItem.shop_name} • Current balance: ${formatQuantity(
                adjustItem.quantity_available
              )} ${adjustItem.unit}`
            : ""
        }
      >
        <AlertBanner variant="error" message={adjError} className="mb-4" />
        <form onSubmit={handleAdjustSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Adjustment Direction
            </label>
            <select
              value={adjType}
              onChange={(e) => setAdjType(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="POSITIVE_ADJUSTMENT">
                Positive Adjustment (Add Surplus)
              </option>
              <option value="NEGATIVE_ADJUSTMENT">
                Negative Adjustment (Write-off / Damage / Spoilage)
              </option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Quantity ({adjustItem?.unit})
            </label>
            <input
              type="number"
              step="0.01"
              min="0.01"
              required
              value={adjQuantity}
              onChange={(e) => setAdjQuantity(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Mandatory Audit Remarks
            </label>
            <textarea
              rows={3}
              required
              minLength={3}
              maxLength={255}
              value={adjRemarks}
              onChange={(e) => setAdjRemarks(e.target.value)}
              placeholder="Explain why stock is being adjusted (e.g., Weighbridge audit surplus or moisture damage)..."
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setAdjustItem(null)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={adjSaving}
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
            >
              {adjSaving ? "Recording..." : "Record Adjustment"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
