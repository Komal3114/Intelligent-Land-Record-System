import { AlertTriangle, CheckCircle2, Clock, ShieldAlert, XCircle } from "lucide-react";

export function ValidationBadge({ status, score }) {
  const map = {
    valid: {
      label: "Valid",
      cls: "bg-emerald-50 text-emerald-700 border-emerald-200",
      dot: "bg-emerald-500",
      Icon: CheckCircle2,
    },
    needs_review: {
      label: "Needs Manual Review",
      cls: "bg-amber-50 text-amber-800 border-amber-200",
      dot: "bg-amber-500",
      Icon: AlertTriangle,
    },
    error: {
      label: "Error Detected",
      cls: "bg-red-50 text-red-700 border-red-200",
      dot: "bg-red-500",
      Icon: ShieldAlert,
    },
  };
  const cfg = map[status] || map.needs_review;
  const Icon = cfg.Icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cfg.cls}`}>
      <Icon className="h-3.5 w-3.5" />
      <span>{cfg.label}</span>
      {typeof score === "number" && <span className="opacity-75">({score}%)</span>}
    </span>
  );
}

export function VerificationBadge({ status }) {
  const map = {
    approved: {
      label: "Approved",
      cls: "bg-emerald-50 text-emerald-700 border-emerald-200",
      Icon: CheckCircle2,
    },
    pending: {
      label: "Pending",
      cls: "bg-amber-50 text-amber-800 border-amber-200",
      Icon: Clock,
    },
    rejected: {
      label: "Rejected",
      cls: "bg-red-50 text-red-700 border-red-200",
      Icon: XCircle,
    },
  };
  const cfg = map[status] || map.pending;
  const Icon = cfg.Icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cfg.cls}`}>
      <Icon className="h-3.5 w-3.5" />
      <span>{cfg.label}</span>
    </span>
  );
}

export function FieldValueDisplay({ value }) {
  if (!value || value === "Not Detected") {
    return (
      <span className="inline-flex items-center rounded bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800">
        Not Detected
      </span>
    );
  }
  return <span className="text-slate-900 font-medium">{value}</span>;
}
