import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Calculator, Pencil, Plus, Search } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import EmptyState from "../../components/common/EmptyState";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import Modal from "../../components/common/Modal";
import StatusBadge from "../../components/common/StatusBadge";
import ShopSelectorBar from "../../components/merchant/ShopSelectorBar";
import { useMerchantShops } from "../../hooks/useMerchantShops";
import {
  createInventoryItem,
  getInventoryLedger,
  listInventoryMovements,
  listShopInventory,
  updateInventoryItem,
} from "../../services/merchantService";
import {
  extractApiError,
  formatCurrency,
  formatDateTime,
  formatQuantity,
} from "../../utils/formatters";

const EMPTY_CREATE = {
  item_name: "",
  unit: "KG",
  quantity_available: "0.00",
  price_per_unit: "",
  minimum_threshold: "0.00",
};

export default function MerchantInventoryPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const {
    shops,
    selectedShop,
    selectedShopId,
    setSelectedShopId,
    loading: shopsLoading,
    error: shopsError,
  } = useMerchantShops();

  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 12;

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [lowStockOnly, setLowStockOnly] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  // Create / Edit modal
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(EMPTY_CREATE);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  // Ledger & movements modal
  const [ledgerItem, setLedgerItem] = useState(null);
  const [ledgerSummary, setLedgerSummary] = useState(null);
  const [movements, setMovements] = useState([]);
  const [ledgerLoading, setLedgerLoading] = useState(false);

  const loadInventory = useCallback(async () => {
    if (!selectedShopId) return;
    setLoading(true);
    setError("");
    try {
      const res = await listShopInventory(selectedShopId, {
        search,
        low_stock_only: lowStockOnly ? "true" : undefined,
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load shop inventory."));
    } finally {
      setLoading(false);
    }
  }, [selectedShopId, search, lowStockOnly, skip]);

  useEffect(() => {
    loadInventory();
  }, [loadInventory]);

  useEffect(() => {
    if (searchParams.get("action") === "add" && selectedShopId) {
      setEditing(null);
      setForm(EMPTY_CREATE);
      setFormError("");
      setModalOpen(true);
      searchParams.delete("action");
      setSearchParams(searchParams, { replace: true });
    }
  }, [searchParams, setSearchParams, selectedShopId]);

  const openCreateModal = () => {
    setEditing(null);
    setForm(EMPTY_CREATE);
    setFormError("");
    setModalOpen(true);
  };

  const openEditModal = (item) => {
    setEditing(item);
    setForm({
      item_name: item.item_name || "",
      unit: item.unit || "KG",
      quantity_available: item.quantity_available || "0.00",
      price_per_unit: item.price_per_unit || "",
      minimum_threshold: item.minimum_threshold || "0.00",
    });
    setFormError("");
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!selectedShopId) return;
    setFormError("");
    setSaving(true);
    try {
      if (editing) {
        // Send ONLY metadata; quantity_available is strictly managed by the stock ledger
        await updateInventoryItem(selectedShopId, editing.id, {
          item_name: form.item_name,
          unit: form.unit,
          price_per_unit: form.price_per_unit,
          minimum_threshold: form.minimum_threshold,
        });
        setFeedback(`Updated commodity "${form.item_name}".`);
      } else {
        await createInventoryItem(selectedShopId, {
          item_name: form.item_name,
          unit: form.unit,
          quantity_available: form.quantity_available,
          price_per_unit: form.price_per_unit,
          minimum_threshold: form.minimum_threshold,
        });
        setFeedback(
          `Added "${form.item_name}" with opening stock ${form.quantity_available} ${form.unit}.`
        );
      }
      setModalOpen(false);
      await loadInventory();
    } catch (err) {
      setFormError(extractApiError(err, "Failed to save commodity."));
    } finally {
      setSaving(false);
    }
  };

  const openLedgerModal = async (item) => {
    setLedgerItem(item);
    setLedgerSummary(null);
    setMovements([]);
    setLedgerLoading(true);
    try {
      const [summary, movRes] = await Promise.all([
        getInventoryLedger(selectedShopId, item.id),
        listInventoryMovements(selectedShopId, item.id, { limit: 15 }),
      ]);
      setLedgerSummary(summary);
      setMovements(movRes.items || []);
    } catch (err) {
      setError(extractApiError(err, "Failed to load commodity ledger."));
      setLedgerItem(null);
    } finally {
      setLedgerLoading(false);
    }
  };

  if (shopsLoading) {
    return <LoadingSpinner label="Loading assigned shops..." />;
  }

  const columns = [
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
        <span className="font-bold text-slate-900">
          {formatQuantity(r.quantity_available)} {r.unit}
        </span>
      ),
    },
    {
      key: "price_per_unit",
      label: "Price / Unit",
      render: (r) => formatCurrency(r.price_per_unit),
    },
    {
      key: "minimum_threshold",
      label: "Min Threshold",
      render: (r) => `${formatQuantity(r.minimum_threshold)} ${r.unit}`,
    },
    {
      key: "status",
      label: "Status",
      render: (r) => (
        <StatusBadge
          value={r.is_low_stock ? "LOW_STOCK" : "IN_STOCK"}
          label={r.is_low_stock ? "Low Stock" : "Available"}
        />
      ),
    },
    {
      key: "actions",
      label: "Actions",
      render: (r) => (
        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => openEditModal(r)}
            className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <Pencil className="h-3 w-3" />
            Edit
          </button>
          <button
            type="button"
            onClick={() => openLedgerModal(r)}
            className="inline-flex items-center gap-1 rounded-md border border-brand-200 bg-brand-50 px-2 py-1 text-xs font-medium text-brand-700 hover:bg-brand-100"
          >
            <Calculator className="h-3 w-3" />
            Ledger
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Shop Inventory &amp; Ledger
          </h2>
          <p className="text-sm text-slate-600">
            Available stock updates automatically from receipts, adjustments,
            and distributions.
          </p>
        </div>
        {selectedShop ? (
          <button
            type="button"
            onClick={openCreateModal}
            className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700"
          >
            <Plus className="h-4 w-4" />
            Add Commodity
          </button>
        ) : null}
      </div>

      <AlertBanner
        variant="success"
        message={feedback}
        onDismiss={() => setFeedback("")}
      />
      <AlertBanner
        variant="error"
        message={shopsError || error}
        onDismiss={() => setError("")}
      />

      {shops.length === 0 ? (
        <EmptyState
          title="No actively assigned shops"
          description="Contact an administrator to assign you to a ration shop."
        />
      ) : (
        <>
          <ShopSelectorBar
            shops={shops}
            selectedShop={selectedShop}
            selectedShopId={selectedShopId}
            onSelectShop={(id) => {
              setSkip(0);
              setSelectedShopId(id);
            }}
          />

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
                placeholder="Search commodity name..."
                className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm"
              />
            </div>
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
              Search
            </button>
          </form>

          <DataTable
            columns={columns}
            rows={rows}
            loading={loading}
            emptyTitle="No commodities in this shop"
            emptyDescription="Add commodities (e.g., Rice, Wheat, Sugar) to track stock and record distributions."
            emptyAction={
              <button
                type="button"
                onClick={openCreateModal}
                className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700"
              >
                <Plus className="h-4 w-4" />
                Add First Commodity
              </button>
            }
            pagination={{ skip, limit, total, onPageChange: setSkip }}
          />
        </>
      )}

      {/* Create / Edit Commodity Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? "Update Commodity Metadata" : "Add New Commodity"}
        subtitle={
          editing
            ? "Available stock cannot be overwritten directly; Admin stock receipts & distributions update stock via ledger."
            : "Set initial opening stock balance, unit price, and low-stock alert threshold."
        }
      >
        <AlertBanner variant="error" message={formError} className="mb-4" />
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Commodity Name
              </label>
              <input
                type="text"
                required
                minLength={2}
                value={form.item_name}
                onChange={(e) =>
                  setForm({ ...form, item_name: e.target.value })
                }
                placeholder="e.g., Rice"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Unit
              </label>
              <select
                value={form.unit}
                onChange={(e) => setForm({ ...form, unit: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="KG">Kilograms (KG)</option>
                <option value="LITRE">Litres (LITRE)</option>
                <option value="UNIT">Units / Packets (UNIT)</option>
              </select>
            </div>
          </div>

          {!editing ? (
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Opening Stock Quantity ({form.unit})
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                required
                value={form.quantity_available}
                onChange={(e) =>
                  setForm({ ...form, quantity_available: e.target.value })
                }
                placeholder="0.00"
                className="mt-1 w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900"
              />
              <p className="mt-1 text-xs text-slate-500">
                Set initial opening balance (leave 0.00 if stock will arrive via
                Admin Stock Receipt).
              </p>
            </div>
          ) : (
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600">
              Current Ledger Stock:{" "}
              <strong className="text-slate-900">
                {formatQuantity(editing.quantity_available)} {editing.unit}
              </strong>{" "}
              (Read-only — updated only via receipts, adjustments, and
              distributions)
            </div>
          )}

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Price Per Unit (₹)
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                required
                value={form.price_per_unit}
                onChange={(e) =>
                  setForm({ ...form, price_per_unit: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Minimum Low-Stock Threshold ({form.unit})
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                required
                value={form.minimum_threshold}
                onChange={(e) =>
                  setForm({ ...form, minimum_threshold: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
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
              disabled={saving}
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
            >
              {saving
                ? "Saving..."
                : editing
                ? "Update Commodity"
                : "Add Commodity"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Ledger & Movements Modal */}
      <Modal
        open={Boolean(ledgerItem)}
        onClose={() => setLedgerItem(null)}
        title={
          ledgerItem ? `Stock Ledger — ${ledgerItem.item_name}` : "Stock Ledger"
        }
        maxWidth="max-w-2xl"
      >
        {ledgerLoading ? (
          <LoadingSpinner label="Loading automated ledger..." />
        ) : ledgerSummary ? (
          <div className="space-y-5">
            <div className="grid grid-cols-2 gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs sm:grid-cols-3">
              <div>
                <p className="text-slate-500">Opening Stock</p>
                <p className="mt-0.5 font-semibold text-slate-900">
                  +{formatQuantity(ledgerSummary.opening_stock)}{" "}
                  {ledgerSummary.unit}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Stock Received</p>
                <p className="mt-0.5 font-semibold text-emerald-700">
                  +{formatQuantity(ledgerSummary.stock_received)}{" "}
                  {ledgerSummary.unit}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Positive Adj.</p>
                <p className="mt-0.5 font-semibold text-teal-700">
                  +{formatQuantity(ledgerSummary.positive_adjustments)}{" "}
                  {ledgerSummary.unit}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Distributed</p>
                <p className="mt-0.5 font-semibold text-blue-700">
                  −{formatQuantity(ledgerSummary.distributed_stock)}{" "}
                  {ledgerSummary.unit}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Negative Adj.</p>
                <p className="mt-0.5 font-semibold text-orange-700">
                  −{formatQuantity(ledgerSummary.negative_adjustments)}{" "}
                  {ledgerSummary.unit}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Net Balance</p>
                <p className="mt-0.5 font-bold text-brand-700">
                  {formatQuantity(ledgerSummary.ledger_available_stock)}{" "}
                  {ledgerSummary.unit}
                </p>
              </div>
            </div>

            <div>
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                Recent Stock Movements
              </h4>
              {movements.length === 0 ? (
                <p className="text-xs text-slate-500">No ledger movements.</p>
              ) : (
                <div className="max-h-60 overflow-y-auto rounded-lg border border-slate-200">
                  <table className="min-w-full divide-y divide-slate-200 text-xs">
                    <thead className="bg-slate-50 text-slate-600">
                      <tr>
                        <th className="px-3 py-2 text-left">Type</th>
                        <th className="px-3 py-2 text-left">Qty</th>
                        <th className="px-3 py-2 text-left">Balance</th>
                        <th className="px-3 py-2 text-left">Date</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {movements.map((m) => (
                        <tr key={m.id}>
                          <td className="px-3 py-2">
                            <StatusBadge value={m.movement_type} />
                          </td>
                          <td className="px-3 py-2 font-medium">
                            {formatQuantity(m.quantity)}
                          </td>
                          <td className="px-3 py-2 font-semibold">
                            {formatQuantity(m.balance_after)}
                          </td>
                          <td className="px-3 py-2 text-slate-500">
                            {formatDateTime(m.created_at)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
