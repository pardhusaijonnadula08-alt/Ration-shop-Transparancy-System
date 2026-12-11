const BADGE_CLASSES = {
  ACTIVE: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  INACTIVE: "bg-slate-100 text-slate-700 ring-slate-600/20",
  SUSPENDED: "bg-rose-50 text-rose-700 ring-rose-600/20",
  LOW_STOCK: "bg-amber-50 text-amber-800 ring-amber-600/20",
  IN_STOCK: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  RECONCILED: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  MISMATCH: "bg-rose-50 text-rose-700 ring-rose-600/20",
  OPENING_STOCK: "bg-indigo-50 text-indigo-700 ring-indigo-600/20",
  STOCK_RECEIPT: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  DISTRIBUTION_DEDUCTION: "bg-blue-50 text-blue-700 ring-blue-600/20",
  POSITIVE_ADJUSTMENT: "bg-teal-50 text-teal-700 ring-teal-600/20",
  NEGATIVE_ADJUSTMENT: "bg-orange-50 text-orange-700 ring-orange-600/20",
  AAY: "bg-purple-50 text-purple-700 ring-purple-600/20",
  PHH: "bg-sky-50 text-sky-700 ring-sky-600/20",
  BPL: "bg-amber-50 text-amber-800 ring-amber-600/20",
  APL: "bg-slate-100 text-slate-700 ring-slate-600/20",
  ADMIN: "bg-brand-50 text-brand-700 ring-brand-600/20",
  MERCHANT: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  USER: "bg-sky-50 text-sky-700 ring-sky-600/20",
  UNASSIGNED: "bg-slate-100 text-slate-600 ring-slate-500/20",
};

export default function StatusBadge({ value, label }) {
  const key = String(value || "").toUpperCase();
  const style =
    BADGE_CLASSES[key] || "bg-slate-100 text-slate-700 ring-slate-600/20";
  const display =
    label ||
    key
      .split("_")
      .map((part) => (part ? part[0] + part.slice(1).toLowerCase() : ""))
      .join(" ");

  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${style}`}
    >
      {display}
    </span>
  );
}
