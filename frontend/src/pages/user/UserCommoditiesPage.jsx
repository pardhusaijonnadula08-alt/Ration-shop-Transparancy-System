import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Search } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import StatusBadge from "../../components/common/StatusBadge";
import {
  listPublicCommodities,
  listPublicShops,
} from "../../services/userService";
import {
  extractApiError,
  formatCurrency,
  formatDateTime,
  formatQuantity,
} from "../../utils/formatters";

export default function UserCommoditiesPage() {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 15;

  const [shops, setShops] = useState([]);
  const [shopId, setShopId] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [inStockOnly, setInStockOnly] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    listPublicShops({ limit: 100 })
      .then((res) => setShops(res.items || []))
      .catch(() => {});
  }, []);

  const loadCommodities = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await listPublicCommodities({
        shop_id: shopId,
        search,
        in_stock_only: inStockOnly ? "true" : undefined,
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load commodity availability."));
    } finally {
      setLoading(false);
    }
  }, [shopId, search, inStockOnly, skip]);

  useEffect(() => {
    loadCommodities();
  }, [loadCommodities]);

  const columns = [
    {
      key: "shop",
      label: "Ration Shop",
      render: (r) => (
        <Link to={`/user/shops/${r.shop_id}`} className="hover:underline">
          <p className="font-medium text-brand-700">{r.shop_name}</p>
          <p className="font-mono text-xs text-slate-500">{r.shop_code}</p>
        </Link>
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
      key: "available_stock",
      label: "Available Quantity",
      render: (r) => (
        <span className="font-bold text-slate-900">
          {formatQuantity(r.available_stock)} {r.unit}
        </span>
      ),
    },
    {
      key: "price_per_unit",
      label: "Official Price",
      render: (r) => (
        <span className="font-semibold text-slate-900">
          {formatCurrency(r.price_per_unit)} / {r.unit}
        </span>
      ),
    },
    {
      key: "status",
      label: "Availability",
      render: (r) => (
        <StatusBadge
          value={r.is_available ? "IN_STOCK" : "INACTIVE"}
          label={r.is_available ? "Available" : "Out of Stock"}
        />
      ),
    },
    {
      key: "updated_at",
      label: "Last Updated",
      render: (r) => (
        <span className="text-xs text-slate-500">
          {formatDateTime(r.updated_at)}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-slate-900">
          Commodity Availability &amp; Pricing
        </h2>
        <p className="text-sm text-slate-600">
          Search ration commodities across shops to view available quantities
          and official prices.
        </p>
      </div>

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
            placeholder="Search commodity (e.g., Rice, Wheat, Sugar) or shop..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-gray-900"
          />
        </div>
        <select
          value={shopId}
          onChange={(e) => {
            setSkip(0);
            setShopId(e.target.value);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-gray-900"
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
            checked={inStockOnly}
            onChange={(e) => {
              setSkip(0);
              setInStockOnly(e.target.checked);
            }}
            className="h-4 w-4 rounded border-slate-300 text-brand-600"
          />
          In Stock Only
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
        emptyTitle="No commodities found"
        emptyDescription="No matching ration commodities are currently listed."
        pagination={{ skip, limit, total, onPageChange: setSkip }}
      />
    </div>
  );
}
