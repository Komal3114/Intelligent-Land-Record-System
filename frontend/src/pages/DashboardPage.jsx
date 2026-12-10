import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Clock,
  Database,
  FileCheck2,
  FileText,
  FileUp,
  ShieldAlert,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";
import { ValidationBadge, VerificationBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

export default function DashboardPage() {
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const res = await apiRequest("/analytics/dashboard");
        setData(res);
      } catch (err) {
        showToast(err.message || "Failed to load dashboard metrics.", "error");
      } finally {
        setLoading(false);
      }
    })();
  }, [showToast]);

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-navy-200 border-t-navy-800" />
      </div>
    );
  }

  const kpis = data?.kpis || {};
  const cards = [
    {
      label: "Total Documents Uploaded",
      value: kpis.total_documents_uploaded ?? 0,
      sub: "PDF, JPG, PNG scans stored",
      icon: FileText,
      tone: "bg-navy-50 text-navy-800",
      border: "border-l-navy-800",
    },
    {
      label: "Successfully Digitized Records",
      value: kpis.successfully_digitized ?? 0,
      sub: `${kpis.validation_success_rate ?? 0}% rule-validation pass rate`,
      icon: FileCheck2,
      tone: "bg-emerald-50 text-emerald-700",
      border: "border-l-emerald-600",
    },
    {
      label: "Records Pending Verification",
      value: kpis.pending_verification ?? 0,
      sub: `${kpis.validation_needs_review ?? 0} flagged for manual review`,
      icon: Clock,
      tone: "bg-amber-50 text-amber-700",
      border: "border-l-amber-500",
    },
    {
      label: "Records With Validation Errors",
      value: kpis.validation_errors ?? 0,
      sub: "Critical errors requiring correction",
      icon: ShieldAlert,
      tone: "bg-red-50 text-red-700",
      border: "border-l-red-600",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Quick Action Bar */}
      <div className="gov-card flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-lg font-bold text-navy-900">Revenue Digitization Command Center</h2>
          <p className="text-sm text-slate-600">
            Real-time overview of scanned land records, OCR extraction throughput, rule validation, and verification queue.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link to="/upload" className="gov-btn-primary">
            <FileUp className="h-4 w-4" />
            <span>Upload Land Document</span>
          </Link>
          <Link to="/verification" className="gov-btn-secondary">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <span>Verification Queue</span>
          </Link>
          <Link to="/records" className="gov-btn-secondary">
            <Database className="h-4 w-4 text-navy-700" />
            <span>All Records</span>
          </Link>
          <Link to="/reports" className="gov-btn-secondary">
            <BarChart3 className="h-4 w-4 text-amber-600" />
            <span>Reports</span>
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className={`gov-card border-l-4 p-5 ${c.border}`}>
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{c.label}</p>
                  <p className="mt-2 text-3xl font-bold text-navy-900">{c.value}</p>
                  <p className="mt-1 text-xs text-slate-500">{c.sub}</p>
                </div>
                <div className={`rounded-xl p-2.5 ${c.tone}`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="gov-card p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-base font-semibold text-navy-900">Monthly Document Processing</h3>
              <p className="text-xs text-slate-500">Documents uploaded, digitized records, and detected errors (last 6 months)</p>
            </div>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.monthly_processing || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="month" tick={{ fontSize: 12, fill: "#475569" }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#475569" }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="uploaded" name="Uploaded Docs" fill="#0F2A4A" radius={[4, 4, 0, 0]} />
                <Bar dataKey="digitized" name="Digitized Records" fill="#16A34A" radius={[4, 4, 0, 0]} />
                <Bar dataKey="errors" name="Validation Errors" fill="#F59E0B" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="gov-card p-5">
          <div className="mb-4">
            <h3 className="text-base font-semibold text-navy-900">Verification Status Breakdown</h3>
            <p className="text-xs text-slate-500">Verified, Pending Review, and Rejected records</p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data?.verification_distribution || []}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="45%"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={3}
                >
                  {(data?.verification_distribution || []).map((entry, idx) => (
                    <Cell key={idx} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend verticalAlign="bottom" height={36} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Uploads & Recent Records */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="gov-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <h3 className="text-base font-semibold text-navy-900">Recent Document Uploads</h3>
            <Link to="/upload" className="inline-flex items-center gap-1 text-xs font-semibold text-navy-700 hover:underline">
              <span>Upload New</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="divide-y divide-slate-100">
            {(data?.recent_documents || []).length === 0 ? (
              <p className="p-6 text-center text-sm text-slate-500">No documents uploaded yet.</p>
            ) : (
              data.recent_documents.map((doc) => (
                <div key={doc.id} className="flex items-center justify-between gap-3 px-5 py-3.5 hover:bg-slate-50">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-800">{doc.original_filename}</p>
                    <p className="text-xs text-slate-500">
                      {doc.file_type?.toUpperCase()} &bull; {(doc.file_size / 1024).toFixed(1)} KB &bull;{" "}
                      {doc.ocr_engine_used || "Pending OCR"}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        doc.processing_status === "processed"
                          ? "bg-emerald-50 text-emerald-700"
                          : doc.processing_status === "failed"
                          ? "bg-red-50 text-red-700"
                          : "bg-amber-50 text-amber-800"
                      }`}
                    >
                      {doc.processing_status}
                    </span>
                    <Link
                      to={`/ocr-extraction/${doc.id}`}
                      className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-navy-800 hover:bg-navy-50"
                    >
                      Inspect
                    </Link>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="gov-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <h3 className="text-base font-semibold text-navy-900">Recent Land Records &amp; Alerts</h3>
            <Link to="/validation" className="inline-flex items-center gap-1 text-xs font-semibold text-navy-700 hover:underline">
              <span>Validation Queue</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="divide-y divide-slate-100">
            {(data?.recent_records || []).length === 0 ? (
              <p className="p-6 text-center text-sm text-slate-500">No digitized records yet.</p>
            ) : (
              data.recent_records.map((rec) => (
                <Link
                  key={rec.id}
                  to={`/records/${rec.id}`}
                  className="flex items-center justify-between gap-3 px-5 py-3.5 transition hover:bg-slate-50"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-800">
                      {rec.owner_name} <span className="font-normal text-slate-500">(Khasra {rec.khasra_number})</span>
                    </p>
                    <p className="truncate text-xs text-slate-500">
                      {rec.village_name}, {rec.district} &bull; {rec.land_area}
                    </p>
                  </div>
                  <div className="flex flex-col items-end gap-1 shrink-0">
                    <ValidationBadge status={rec.validation_status} />
                    <VerificationBadge status={rec.verification_status} />
                  </div>
                </Link>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
