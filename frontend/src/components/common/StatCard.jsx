export default function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = "brand",
  onClick,
}) {
  const accentStyles = {
    brand: "bg-brand-50 text-brand-600",
    emerald: "bg-emerald-50 text-emerald-600",
    amber: "bg-amber-50 text-amber-600",
    rose: "bg-rose-50 text-rose-600",
    indigo: "bg-indigo-50 text-indigo-600",
  };

  const Wrapper = onClick ? "button" : "div";

  return (
    <Wrapper
      type={onClick ? "button" : undefined}
      onClick={onClick}
      className={`flex w-full items-start justify-between rounded-xl border border-slate-200 bg-white p-5 text-left shadow-sm ${
        onClick ? "transition hover:border-brand-300 hover:shadow" : ""
      }`}
    >
      <div className="min-w-0">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          {title}
        </p>
        <p className="mt-2 truncate text-2xl font-bold text-slate-900">
          {value}
        </p>
        {subtitle ? (
          <p className="mt-1 text-xs text-slate-500">{subtitle}</p>
        ) : null}
      </div>
      {Icon ? (
        <div
          className={`rounded-lg p-2.5 ${
            accentStyles[accent] || accentStyles.brand
          }`}
        >
          <Icon className="h-5 w-5" />
        </div>
      ) : null}
    </Wrapper>
  );
}
