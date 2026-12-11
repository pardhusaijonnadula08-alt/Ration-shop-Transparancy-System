import { Loader2 } from "lucide-react";

export default function LoadingSpinner({ label = "Loading...", className = "" }) {
  return (
    <div
      className={`flex flex-col items-center justify-center gap-2.5 py-10 text-slate-600 ${className}`}
    >
      <Loader2 className="h-6 w-6 animate-spin text-brand-600" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}
