export default function SimpleBarChart({
  title,
  subtitle,
  data = [],
  valueKey = "value",
  labelKey = "label",
  secondaryKey,
  formatValue = (v) => String(v),
  formatSecondary = (v) => String(v),
  barColorClass = "bg-brand-600",
  emptyText = "No chart data available yet.",
}) {
  const maxValue = data.reduce(
    (max, item) => Math.max(max, Number(item?.[valueKey] || 0)),
    0
  );

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
        {subtitle ? (
          <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>
        ) : null}
      </div>

      {data.length === 0 ? (
        <div className="flex h-44 items-center justify-center rounded-lg border border-dashed border-slate-200 bg-slate-50 text-xs text-slate-500">
          {emptyText}
        </div>
      ) : (
        <div className="space-y-3">
          {data.map((item, idx) => {
            const numericVal = Number(item?.[valueKey] || 0);
            const pct = maxValue > 0 ? Math.max(4, (numericVal / maxValue) * 100) : 0;
            return (
              <div key={`${item?.[labelKey]}-${idx}`} className="space-y-1">
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="truncate font-medium text-slate-700">
                    {item?.[labelKey]}
                  </span>
                  <span className="shrink-0 font-semibold text-slate-900">
                    {formatValue(numericVal)}
                    {secondaryKey && item?.[secondaryKey] !== undefined ? (
                      <span className="ml-1.5 font-normal text-slate-500">
                        ({formatSecondary(item[secondaryKey])})
                      </span>
                    ) : null}
                  </span>
                </div>
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    className={`h-full rounded-full transition-all duration-300 ${barColorClass}`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
