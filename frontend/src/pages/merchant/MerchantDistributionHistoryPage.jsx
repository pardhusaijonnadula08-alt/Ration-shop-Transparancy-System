import { useCallback, useEffect, useState } from "react";
import { Receipt } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import EmptyState from "../../components/common/EmptyState";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import Modal from "../../components/common/Modal";
import ShopSelectorBar from "../../components/merchant/ShopSelectorBar";
import { useMerchantShops } from "../../hooks/useMerchantShops";
import {
  listShopCustomers,
  listShopDistributions,
  listShopInventory,
} from "../../services/merchantService";
import {
  extractApiError,
  formatCurrency,
  formatDateTime,
  formatQuantity,
} from "../../utils/formatters";

export default function MerchantDistributionHistoryPage() {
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

  const [customers, setCustomers] = useState([]);
  const [items, setItems] = useState([]);
  const [customerId, setCustomerId] = useState("");
  const [itemId, setItemId] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedTx, setSelectedTx] = useState(null);

  useEffect(() => {
    if (!selectedShopId) return;
    Promise.all([
      listShopCustomers(selectedShopId, { limit: 100 }),
      listShopInventory(selectedShopId, { limit: 100 }),
    ])
      .then(([cRes, iRes]) => {
        setCustomers(cRes.items || []);
        setItems(iRes.items || []);
      })
      .catch(() => {});
  }, [selectedShopId]);

  const loadHistory = useCallback(async () => {
    if (!selectedShopId) return;
    setLoading(true);
    setError("");
    try {
      const res = await listShopDistributions(selectedShopId, {
        customer_id: customerId,
        inventory_item_id: itemId,
        from_date: fromDate,
        to_date: toDate,
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load distribution history."));
    } finally {
      setLoading(false);
    }
  }, [selectedShopId, customerId, itemId, fromDate, toDate, skip]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  if (shopsLoading) {
    return <LoadingSpinner label="Loading assigned shops..." />;
  }

  const columns = [
    {
      key: "id",
      label: "Txn #",
      render: (tx) => (
        <span className="font-mono text-xs font-semibold text-slate-700">
          #{tx.id}
        </span>
      ),
    },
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
      key: "customer_name",
      label: "Beneficiary",
      render: (tx) => (
        <div>
          <p className="font-semibold text-slate-900">{tx.customer_name}</p>
          <p className="font-mono text-xs text-slate-500">
            {tx.ration_card_number}
          </p>
        </div>
      ),
    },
    { key: "item_name", label: "Commodity" },
    {
      key: "quantity_distributed",
      label: "Quantity",
      render: (tx) => `${formatQuantity(tx.quantity_distributed)} ${tx.unit}`,
    },
    {
      key: "total_amount",
      label: "Total",
      render: (tx) => (
        <span className="font-semibold text-slate-900">
          {formatCurrency(tx.total_amount)}
        </span>
      ),
    },
    {
      key: "actions",
      label: "Receipt",
      render: (tx) => (
        <button
          type="button"
          onClick={() => setSelectedTx(tx)}
          className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
        >
          <Receipt className="h-3.5 w-3.5" />
          View
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-slate-900">
          Distribution Transaction History
        </h2>
        <p className="text-sm text-slate-600">
          Audited log of all ration distributions completed at your assigned
          shops.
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
          description="Ask an administrator to assign you to a ration shop."
        />
      ) : (
        <>
          <ShopSelectorBar
            shops={shops}
            selectedShop={selectedShop}
            selectedShopId={selectedShopId}
            onSelectShop={(id) => {
              setSkip(0);
              setCustomerId("");
              setItemId("");
              setSelectedShopId(id);
            }}
          />

          <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-4">
            <select
              value={customerId}
              onChange={(e) => {
                setSkip(0);
                setCustomerId(e.target.value);
              }}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">All Customers</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.ration_card_number} — {c.head_of_family}
                </option>
              ))}
            </select>
            <select
              value={itemId}
              onChange={(e) => {
                setSkip(0);
                setItemId(e.target.value);
              }}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">All Commodities</option>
              {items.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.item_name}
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
            emptyTitle="No distribution records"
            emptyDescription="Completed ration distributions appear here automatically."
            pagination={{ skip, limit, total, onPageChange: setSkip }}
          />
        </>
      )}

      <Modal
        open={Boolean(selectedTx)}
        onClose={() => setSelectedTx(null)}
        title={
          selectedTx
            ? `Distribution Receipt #${selectedTx.id}`
            : "Transaction Receipt"
        }
      >
        {selectedTx ? (
          <dl className="divide-y divide-slate-100 text-sm">
            <div className="flex justify-between py-2">
              <dt className="text-slate-500">Beneficiary</dt>
              <dd className="font-semibold text-slate-900">
                {selectedTx.customer_name}
              </dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-slate-500">Ration Card</dt>
              <dd className="font-mono font-medium text-slate-900">
                {selectedTx.ration_card_number}
              </dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-slate-500">Commodity</dt>
              <dd className="font-medium text-slate-900">
                {selectedTx.item_name}
              </dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-slate-500">Quantity Distributed</dt>
              <dd className="font-medium text-slate-900">
                {formatQuantity(selectedTx.quantity_distributed)}{" "}
                {selectedTx.unit}
              </dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-slate-500">Unit Price Snapshot</dt>
              <dd className="font-medium text-slate-900">
                {formatCurrency(selectedTx.unit_price)}
              </dd>
            </div>
            <div className="flex justify-between py-2 font-bold">
              <dt className="text-slate-900">Total Amount</dt>
              <dd className="text-brand-700">
                {formatCurrency(selectedTx.total_amount)}
              </dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-slate-500">Recorded By</dt>
              <dd className="text-slate-800">{selectedTx.merchant_name}</dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-slate-500">Distributed At</dt>
              <dd className="text-slate-800">
                {formatDateTime(selectedTx.distributed_at)}
              </dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-slate-500">Remarks</dt>
              <dd className="text-slate-700">{selectedTx.remarks || "—"}</dd>
            </div>
          </dl>
        ) : null}
      </Modal>
    </div>
  );
}
