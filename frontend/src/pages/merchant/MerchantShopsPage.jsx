import { useNavigate } from "react-router-dom";
import { Boxes, MapPin, Phone, Send, Store, Users } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import EmptyState from "../../components/common/EmptyState";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import StatusBadge from "../../components/common/StatusBadge";
import { useMerchantShops } from "../../hooks/useMerchantShops";

export default function MerchantShopsPage() {
  const navigate = useNavigate();
  const { shops, setSelectedShopId, loading, error } = useMerchantShops();

  if (loading) {
    return <LoadingSpinner label="Loading assigned shops..." />;
  }

  const openShopModule = (shopId, path) => {
    setSelectedShopId(shopId);
    navigate(path);
  };

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-slate-900">
          My Assigned Ration Shops
        </h2>
        <p className="text-sm text-slate-600">
          Only ration shops where you currently hold an ACTIVE assignment are
          accessible.
        </p>
      </div>

      <AlertBanner variant="error" message={error} />

      {shops.length === 0 ? (
        <EmptyState
          title="No actively assigned shops"
          description="Ask an administrator to assign you to an active ration shop."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {shops.map((shop) => (
            <div
              key={shop.id}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <div className="rounded-lg bg-brand-50 p-2 text-brand-600">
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
                  <StatusBadge value="ACTIVE" label="Assigned" />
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

              <div className="mt-5 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
                <button
                  type="button"
                  onClick={() => openShopModule(shop.id, "/merchant/inventory")}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Boxes className="h-3.5 w-3.5" />
                  Inventory
                </button>
                <button
                  type="button"
                  onClick={() => openShopModule(shop.id, "/merchant/customers")}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Users className="h-3.5 w-3.5" />
                  Customers
                </button>
                <button
                  type="button"
                  onClick={() =>
                    openShopModule(shop.id, "/merchant/distribute")
                  }
                  className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                >
                  <Send className="h-3.5 w-3.5" />
                  Distribute
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
