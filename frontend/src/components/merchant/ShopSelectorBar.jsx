import { Store } from "lucide-react";

export default function ShopSelectorBar({
  shops = [],
  selectedShop,
  selectedShopId,
  onSelectShop,
}) {
  if (!shops || shops.length === 0) return null;

  return (
    <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-center gap-3">
        <div className="rounded-lg bg-emerald-50 p-2 text-emerald-700">
          <Store className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Active Ration Shop
          </p>
          {selectedShop ? (
            <p className="text-sm font-semibold text-slate-900">
              {selectedShop.shop_name}{" "}
              <span className="ml-1 rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs text-slate-700">
                {selectedShop.shop_code}
              </span>
            </p>
          ) : null}
        </div>
      </div>

      <div className="sm:w-72">
        <select
          value={selectedShopId}
          onChange={(e) => onSelectShop(e.target.value)}
          aria-label="Select assigned ration shop"
          className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-800 focus:border-brand-500 focus:outline-none"
        >
          {shops.map((shop) => (
            <option key={shop.id} value={shop.id}>
              {shop.shop_name} ({shop.shop_code})
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
