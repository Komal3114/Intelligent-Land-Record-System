import { useEffect, useState } from "react";
import { BarChart3, Download, FileSpreadsheet } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest, downloadAuthenticatedBlob } from "../api/client";
import { useToast } from "../context/ToastContext";

const PIE_COLORS = ["#0F2A4A", "#16A34A", "#F59E0B", "#2563EB", "#DC2626", "#64748B"];

export default function ReportsPage() {
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const res = await apiRequest("/analytics/reports");
        setData(res);
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        setLoading(false);
      }
    })();
  }, [showToast]);

  const handleDownload = async (format) => {
    try {
      await downloadAuthenticatedBlob(
        `/records/export/${format}`,
        format === "csv" ? "land_records_analytics.csv" : "land_records_official_report.pdf"
      );
      showToast(`Generated and downloaded ${format.toUpperCase()} report.`, "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-navy-200 border-t-navy-800" />
      </div>
    );
  }

  const s = data?.summary || {};
  const metrics = [
    { label: "Total Documents Uploaded", value: s.total_documents_uploaded ?? 0 },
    { label: "Total Records Digitized", value: s.total_records_digitized ?? 0 },
    { label: "Successfully Validated", value: s.successfully_validated_records ?? 0 },
    { label: "Requiring Manual Review", value: s.records_requiring_manual_verification ?? 0 },
    { label: "Records With Errors", value: s.records_with_detected_errors ?? 0 },
    { label: "Validation Success %", value: `${s.validation_success_percentage ?? 0}%` },
  ];

  return (
    <div className="space-y-6">
      <div className="gov-card flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-navy-50 p-2.5 text-navy-800">
            <BarChart3 className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-navy-900">Reports &amp; Statistical Analytics</h2>
            <p className="text-xs text-slate-500">
              Average OCR Confidence: <strong>{s.average_ocr_confidence ?? 0}%</strong> &bull; Approved Records:{" "}
              <strong>{s.approved_records ?? 0}</strong> &bull; Rejected: <strong>{s.rejected_records ?? 0}</strong>
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <button onClick={() => handleDownload("csv")} className="gov-btn-secondary">
            <FileSpreadsheet className="h-4 w-4 text-emerald-700" />
            <span>Download CSV Report</span>
          </button>
          <button onClick={() => handleDownload("pdf")} className="gov-btn-primary">
            <Download className="h-4 w-4" />
            <span>Download Official PDF Report</span>
          </button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {metrics.map((m) => (
          <div key={m.label} className="gov-card p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{m.label}</p>
            <p className="mt-2 text-2xl font-bold text-navy-900">{m.value}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="gov-card p-5">
          <h3 className="text-base font-semibold text-navy-900">Monthly Document Processing Statistics</h3>
          <div className="mt-4 h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data?.monthly_statistics || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="documents" name="Documents Uploaded" stroke="#0F2A4A" strokeWidth={2.5} />
                <Line type="monotone" dataKey="records" name="Digitized Records" stroke="#2563EB" strokeWidth={2.5} />
                <Line type="monotone" dataKey="valid" name="Valid Records" stroke="#16A34A" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="gov-card p-5">
          <h3 className="text-base font-semibold text-navy-900">District-Wise Record Distribution</h3>
          <div className="mt-4 h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.district_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="district" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="valid" stackId="a" name="Valid" fill="#16A34A" />
                <Bar dataKey="needs_review" stackId="a" name="Needs Review" fill="#F59E0B" />
                <Bar dataKey="error" stackId="a" name="Error Detected" fill="#DC2626" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="gov-card p-5">
          <h3 className="text-base font-semibold text-navy-900">Land Classification Breakdown</h3>
          <div className="mt-4 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data?.land_type_distribution || []}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="48%"
                  outerRadius={80}
                  label
                >
                  {(data?.land_type_distribution || []).map((_, idx) => (
                    <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="gov-card overflow-hidden">
          <div className="border-b border-slate-100 px-5 py-4">
            <h3 className="text-base font-semibold text-navy-900">Most Frequent Validation Issues</h3>
          </div>
          <div className="divide-y divide-slate-100">
            {(data?.top_validation_issues || []).length === 0 ? (
              <p className="p-8 text-center text-sm text-slate-500">No validation issues recorded.</p>
            ) : (
              data.top_validation_issues.map((item) => (
                <div key={item.issue} className="flex items-center justify-between px-5 py-3 text-sm">
                  <span className="text-slate-700">{item.issue}</span>
                  <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                    {item.count}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
