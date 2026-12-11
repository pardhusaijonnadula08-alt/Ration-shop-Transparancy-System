import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Send, ShieldCheck } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import EmptyState from "../../components/common/EmptyState";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import ShopSelectorBar from "../../components/merchant/ShopSelectorBar";
import { useMerchantShops } from "../../hooks/useMerchantShops";
import {
  createDistribution,
  listShopCustomers,
  listShopInventory,
} from "../../services/merchantService";
import {
  extractApiError,
  formatCurrency,
  formatDateTime,
  formatQuantity,
} from "../../utils/formatters";

export default function MerchantDistributePage() {
  const {
    shops,
    selectedShop,
    selectedShopId,
    setSelectedShopId,
    loading: shopsLoading,
    error: shopsError,
  } = useMerchantShops();

  const [customers, setCustomers] = useState([]);
  const [items, setItems] = useState([]);
  const [loadingRefs, setLoadingRefs] = useState(false);

  const [customerId, setCustomerId] = useState("");
  const [itemId, setItemId] = useState("");
  const [quantity, setQuantity] = useState("");
  const [remarks, setRemarks] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [receipt, setReceipt] = useState(null);

  const loadShopEntities = useCallback(async () => {
    if (!selectedShopId) return;
    setLoadingRefs(true);
    setError("");
    try {
      const [custRes, invRes] = await Promise.all([
        listShopCustomers(selectedShopId, { is_active: true, limit: 100 }),
        listShopInventory(selectedShopId, { limit: 100 }),
      ]);
      const custList = custRes.items || [];
      const invList = invRes.items || [];
      setCustomers(custList);
      setItems(invList);
      setCustomerId((prev) =>
        custList.some((c) => String(c.id) === prev)
          ? prev
          : custList[0]?.id
          ? String(custList[0].id)
          : ""
      );
      setItemId((prev) =>
        invList.some((i) => String(i.id) === prev)
          ? prev
          : invList[0]?.id
          ? String(invList[0].id)
          : ""
      );
    } catch (err) {
      setError(
        extractApiError(err, "Failed to load shop customers and inventory.")
      );
    } finally {
      setLoadingRefs(false);
    }
  }, [selectedShopId]);

  useEffect(() => {
    loadShopEntities();
  }, [loadShopEntities]);

  const selectedItem = items.find((i) => String(i.id) === itemId) || null;
  const selectedCustomer =
    customers.find((c) => String(c.id) === customerId) || null;

  const numericQty = Number(quantity || 0);
  const availableStock = Number(selectedItem?.quantity_available || 0);
  const estimatedTotal =
    selectedItem && numericQty > 0
      ? numericQty * Number(selectedItem.price_per_unit || 0)
      : 0;
  const exceedsStock = selectedItem && numericQty > availableStock;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedShopId) return;
    setError("");
    setReceipt(null);
    setSubmitting(true);
    try {
      const created = await createDistribution(selectedShopId, {
        customer_id: Number(customerId),
        inventory_item_id: Number(itemId),
        quantity_distributed: quantity,
        remarks: remarks.trim() || null,
      });
      setReceipt(created);
      setQuantity("");
      setRemarks("");
      await loadShopEntities();
    } catch (err) {
      setError(extractApiError(err, "Distribution transaction failed."));
    } finally {
      setSubmitting(false);
    }
  };

  if (shopsLoading) {
    return <LoadingSpinner label="Loading assigned shops..." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Distribute Ration</h2>
        <p className="text-sm text-slate-600">
          Record verified ration deliveries with atomic stock deduction and
          backend-computed pricing.
        </p>
      </div>

      <AlertBanner
        variant="error"
        message={shopsError || error}
        onDismiss={() => setError("")}
      />

      {shops.length === 0 ? (
        <EmptyState
          title="No actively assigned shops"
          description="You must hold an active shop assignment to record distributions."
        />
      ) : (
        <>
          <ShopSelectorBar
            shops={shops}
            selectedShop={selectedShop}
            selectedShopId={selectedShopId}
            onSelectShop={(id) => {
              setReceipt(null);
              setSelectedShopId(id);
            }}
          />

          {loadingRefs ? (
            <LoadingSpinner label="Loading active customers and shop stock..." />
          ) : (
            <div className="grid gap-6 lg:grid-cols-3">
              <form
                onSubmit={handleSubmit}
                className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2"
              >
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
                    Active Customer (Beneficiary)
                  </label>
                  <select
                    required
                    value={customerId}
                    onChange={(e) => setCustomerId(e.target.value)}
                    className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm"
                  >
                    <option value="">
                      {customers.length === 0
                        ? "No active customers registered in this shop"
                        : "Select beneficiary..."}
                    </option>
                    {customers.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.ration_card_number} — {c.head_of_family} (
                        {c.card_type}, {c.family_members_count} members)
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
                    Commodity
                  </label>
                  <select
                    required
                    value={itemId}
                    onChange={(e) => setItemId(e.target.value)}
                    className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm"
                  >
                    <option value="">
                      {items.length === 0
                        ? "No commodities configured in this shop"
                        : "Select commodity..."}
                    </option>
                    {items.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.item_name} — Available:{" "}
                        {formatQuantity(item.quantity_available)} {item.unit} (
                        {formatCurrency(item.price_per_unit)}/{item.unit})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
                      Quantity Distributed ({selectedItem?.unit || "Unit"})
                    </label>
                    <input
                      type="number"
                      step="0.01"
                      min="0.01"
                      required
                      value={quantity}
                      onChange={(e) => setQuantity(e.target.value)}
                      placeholder="0.00"
                      className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm"
                    />
                    {exceedsStock ? (
                      <p className="mt-1 text-xs font-medium text-rose-600">
                        Exceeds available stock ({formatQuantity(availableStock)}{" "}
                        {selectedItem.unit}).
                      </p>
                    ) : null}
                  </div>
                  <div>
                    <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
                      Remarks (Optional)
                    </label>
                    <input
                      type="text"
                      maxLength={255}
                      value={remarks}
                      onChange={(e) => setRemarks(e.target.value)}
                      placeholder="e.g., Monthly quota disbursement"
                      className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm"
                    />
                  </div>
                </div>

                <div className="flex items-start gap-2.5 rounded-lg border border-blue-100 bg-blue-50 px-4 py-3 text-xs text-blue-900">
                  <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-blue-600" />
                  <p>
                    <strong>Server-Verified Pricing &amp; Locking:</strong> Unit
                    price and total amount are computed strictly on the backend
                    inside an atomic row-locked transaction.
                  </p>
                </div>

                <button
                  type="submit"
                  disabled={
                    submitting ||
                    !customerId ||
                    !itemId ||
                    numericQty <= 0 ||
                    exceedsStock
                  }
                  className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-brand-700 disabled:opacity-50"
                >
                  <Send className="h-4 w-4" />
                  {submitting
                    ? "Processing Transaction..."
                    : "Confirm & Record Distribution"}
                </button>
              </form>

              <div className="space-y-4">
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-900">
                    Live Order Preview
                  </h3>
                  <dl className="mt-4 space-y-2.5 text-xs">
                    <div className="flex justify-between">
                      <dt className="text-slate-500">Beneficiary</dt>
                      <dd className="font-medium text-slate-900">
                        {selectedCustomer?.head_of_family || "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-500">Card Number</dt>
                      <dd className="font-mono font-medium text-slate-900">
                        {selectedCustomer?.ration_card_number || "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-500">Available Stock</dt>
                      <dd className="font-semibold text-slate-900">
                        {selectedItem
                          ? `${formatQuantity(
                              selectedItem.quantity_available
                            )} ${selectedItem.unit}`
                          : "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-500">Unit Price</dt>
                      <dd className="font-medium text-slate-900">
                        {selectedItem
                          ? `${formatCurrency(selectedItem.price_per_unit)} / ${
                              selectedItem.unit
                            }`
                          : "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between border-t border-slate-100 pt-2.5 text-sm font-bold">
                      <dt className="text-slate-900">Estimated Total</dt>
                      <dd className="text-brand-700">
                        {formatCurrency(estimatedTotal)}
                      </dd>
                    </div>
                  </dl>
                </div>

                {receipt ? (
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-5 text-xs text-emerald-950 shadow-sm">
                    <div className="flex items-center gap-2 text-sm font-bold text-emerald-800">
                      <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                      Distribution Recorded (#{receipt.id})
                    </div>
                    <dl className="mt-3 space-y-1.5">
                      <div className="flex justify-between">
                        <dt>Card Holder:</dt>
                        <dd className="font-semibold">
                          {receipt.customer_name} ({receipt.ration_card_number})
                        </dd>
                      </div>
                      <div className="flex justify-between">
                        <dt>Commodity:</dt>
                        <dd className="font-semibold">
                          {receipt.item_name} —{" "}
                          {formatQuantity(receipt.quantity_distributed)}{" "}
                          {receipt.unit}
                        </dd>
                      </div>
                      <div className="flex justify-between">
                        <dt>Verified Unit Price:</dt>
                        <dd className="font-semibold">
                          {formatCurrency(receipt.unit_price)}
                        </dd>
                      </div>
                      <div className="flex justify-between font-bold">
                        <dt>Verified Total Amount:</dt>
                        <dd>{formatCurrency(receipt.total_amount)}</dd>
                      </div>
                      <div className="flex justify-between text-emerald-800">
                        <dt>Timestamp:</dt>
                        <dd>{formatDateTime(receipt.distributed_at)}</dd>
                      </div>
                    </dl>
                  </div>
                ) : null}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
