import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, MapPin, Phone, Store } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import StatusBadge from "../../components/common/StatusBadge";
import { getPublicShopDetail } from "../../services/userService";
import {
  extractApiError,
  formatCurrency,
  formatQuantity,
} from "../../utils/formatters";

export default function UserShopDetailPage() {
  const { shopId } = useParams();
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadShop = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await getPublicShopDetail(shopId);
      setDetail(res);
    } catch (err) {
      setError(extractApiError(err, "Unable to load ration shop details."));
    } finally {
      setLoading(false);
    }
  }, [shopId]);

  useEffect(() => {
    loadShop();
  }, [loadShop]);

  if (loading) {
    return <LoadingSpinner label="Loading ration shop details..." />;
  }

  const commodityColumns = [
    {
      key: "item_name",
      label: "Commodity",
      render: (c) => (
        <div>
          <p className="font-semibold text-slate-900">{c.item_name}</p>
          <p className="text-xs text-slate-500">Unit: {c.unit}</p>
        </div>
      ),
    },
    {
      key: "available_stock",
      label: "Available Quantity",
      render: (c) => (
        <span className="font-bold text-slate-900">
          {formatQuantity(c.available_stock)} {c.unit}
        </span>
      ),
    },
    {
      key: "price_per_unit",
      label: "Price / Unit",
      render: (c) => (
        <span className="font-semibold text-slate-900">
          {formatCurrency(c.price_per_unit)}
        </span>
      ),
    },
    {
      key: "status",
      label: "Availability",
      render: (c) => (
        <StatusBadge
          value={c.is_available ? "IN_STOCK" : "INACTIVE"}
          label={c.is_available ? "Available" : "Out of Stock"}
        />
      ),
    },
  ];

  const shop = detail?.shop;

  return (
    <div className="space-y-6">
      <Link
        to="/user/shops"
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-700 hover:underline"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to Ration Shops Directory
      </Link>

      <AlertBanner variant="error" message={error} />

      {shop ? (
        <>
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex items-start gap-3">
                <div className="rounded-xl bg-sky-50 p-3 text-sky-700">
                  <Store className="h-6 w-6" />
                </div>
                <div>
                  <h2 className="text-xl font-bold text-slate-900">
                    {shop.shop_name}
                  </h2>
                  <p className="mt-0.5 font-mono text-xs font-semibold text-slate-500">
                    Shop Code: {shop.shop_code}
                  </p>
                </div>
              </div>
              <StatusBadge
                value={shop.has_active_merchant ? "ACTIVE" : "UNASSIGNED"}
                label={
                  shop.has_active_merchant
                    ? "Active Shop"
                    : "No Active Assignment"
                }
              />
            </div>

            <div className="mt-5 grid gap-3 border-t border-slate-100 pt-4 text-xs text-slate-600 sm:grid-cols-2">
              <div className="flex items-start gap-2">
                <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                <span>
                  {shop.address}, {shop.district}, {shop.state} — {shop.pincode}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <Phone className="h-4 w-4 shrink-0 text-slate-400" />
                <span>Shop Contact: {shop.contact_number}</span>
              </div>
            </div>
          </div>

          <div className="space-y-3">
            <h3 className="text-base font-semibold text-slate-900">
              Commodity Availability &amp; Official Prices
            </h3>
            <DataTable
              columns={commodityColumns}
              rows={detail.commodities || []}
              emptyTitle="No commodities listed"
              emptyDescription="This ration shop has not registered commodities yet."
            />
          </div>
        </>
      ) : null}
    </div>
  );
}
