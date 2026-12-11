import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, MapPin, Phone, Search, Store } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import EmptyState from "../../components/common/EmptyState";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import Pagination from "../../components/common/Pagination";
import StatusBadge from "../../components/common/StatusBadge";
import { listPublicShops } from "../../services/userService";
import { extractApiError } from "../../utils/formatters";

export default function UserShopsPage() {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 12;

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [district, setDistrict] = useState("");
  const [activeOnly, setActiveOnly] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadShops = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await listPublicShops({
        search,
        district: district.trim(),
        active_only: activeOnly ? "true" : undefined,
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load ration shops."));
    } finally {
      setLoading(false);
    }
  }, [search, district, activeOnly, skip]);

  useEffect(() => {
    loadShops();
  }, [loadShops]);

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-slate-900">
          Public Ration Shops Directory
        </h2>
        <p className="text-sm text-slate-600">
          Browse registered Fair Price Shops, inspect current commodity stock,
          and review shop distribution activity.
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
            placeholder="Search by shop name, code, address, or district..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm"
          />
        </div>
        <input
          type="text"
          value={district}
          onChange={(e) => {
            setSkip(0);
            setDistrict(e.target.value);
          }}
          placeholder="Filter by district..."
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:w-44"
        />
        <label className="inline-flex cursor-pointer items-center gap-2 text-sm font-medium text-slate-700">
          <input
            type="checkbox"
            checked={activeOnly}
            onChange={(e) => {
              setSkip(0);
              setActiveOnly(e.target.checked);
            }}
            className="h-4 w-4 rounded border-slate-300 text-brand-600"
          />
          Active Shops Only
        </label>
        <button
          type="submit"
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
        >
          Search
        </button>
      </form>

      {loading ? (
        <LoadingSpinner label="Loading ration shops..." />
      ) : rows.length === 0 ? (
        <EmptyState
          title="No ration shops found"
          description="Try clearing search filters or check back after an administrator registers ration shops."
        />
      ) : (
        <>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {rows.map((shop) => (
              <div
                key={shop.id}
                className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      <div className="rounded-lg bg-sky-50 p-2 text-sky-700">
                        <Store className="h-5 w-5" />
                      </div>
                      <div>
                        <h3 className="font-semibold text-slate-900">
                          {shop.shop_name}
                        </h3>
                        <p className="font-mono text-xs text-slate-500">
                          {shop.shop_code}
                        </p>
                      </div>
                    </div>
                    <StatusBadge
                      value={shop.has_active_merchant ? "ACTIVE" : "UNASSIGNED"}
                      label={shop.has_active_merchant ? "Active" : "Unassigned"}
                    />
                  </div>

                  <dl className="mt-4 space-y-2 text-xs text-slate-600">
                    <div className="flex items-start gap-2">
                      <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                      <span>
                        {shop.address}, {shop.district}, {shop.state} —{" "}
                        {shop.pincode}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Phone className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                      <span>{shop.contact_number}</span>
                    </div>
                  </dl>
                </div>

                <div className="mt-5 border-t border-slate-100 pt-3">
                  <Link
                    to={`/user/shops/${shop.id}`}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-700 hover:underline"
                  >
                    View Stock &amp; Shop Details
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>
            ))}
          </div>

          <div className="overflow-hidden rounded-xl border border-slate-200">
            <Pagination
              skip={skip}
              limit={limit}
              total={total}
              onPageChange={setSkip}
            />
          </div>
        </>
      )}
    </div>
  );
}
