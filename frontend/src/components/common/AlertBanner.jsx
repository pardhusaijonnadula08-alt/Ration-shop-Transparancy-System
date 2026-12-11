import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";

const STYLES = {
  error: {
    container: "border-rose-200 bg-rose-50 text-rose-800",
    Icon: AlertCircle,
  },
  success: {
    container: "border-emerald-200 bg-emerald-50 text-emerald-800",
    Icon: CheckCircle2,
  },
  warning: {
    container: "border-amber-200 bg-amber-50 text-amber-800",
    Icon: AlertCircle,
  },
  info: {
    container: "border-blue-200 bg-blue-50 text-blue-800",
    Icon: Info,
  },
};

export default function AlertBanner({
  variant = "error",
  message,
  onDismiss,
  className = "",
}) {
  if (!message) return null;
  const config = STYLES[variant] || STYLES.info;
  const Icon = config.Icon;

  return (
    <div
      role="alert"
      className={`flex items-start justify-between gap-3 rounded-lg border px-4 py-3 text-sm ${config.container} ${className}`}
    >
      <div className="flex items-start gap-2.5">
        <Icon className="mt-0.5 h-4 w-4 shrink-0" />
        <p>{message}</p>
      </div>
      {onDismiss ? (
        <button
          type="button"
          onClick={onDismiss}
          className="rounded p-0.5 opacity-70 transition hover:opacity-100"
          aria-label="Dismiss alert"
        >
          <X className="h-4 w-4" />
        </button>
      ) : null}
    </div>
  );
}
