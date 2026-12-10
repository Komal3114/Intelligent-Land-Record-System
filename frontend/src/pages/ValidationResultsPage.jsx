import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { AlertCircle, AlertTriangle, CheckCircle2, CheckSquare, RefreshCw, ShieldCheck } from "lucide-react";
import { apiRequest } from "../api/client";
import { ValidationBadge, VerificationBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

export default function ValidationResultsPage() {
  const { recordId } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [records, setRecords] = useState([]);
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [revalidating, setRevalidating] = useState(false);

  const loadList = async (filterVal = statusFilter) => {
    try {
      const q = filterVal ? `?validation_status=${filterVal}&per_page=50` : "?per_page=50";
      const res = await apiRequest(`/records${q}`);
      const list = res.records || [];
      setRecords(list);
      if (recordId) {
        const detail = await apiRequest(`/records/${recordId}`);
        setSelectedRecord(detail.record);
      } else if (list.length > 0 && !selectedRecord) {
        setSelectedRecord(list[0]);
      }
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadList(statusFilter);
  }, [recordId, statusFilter]);

  const handleSelectRecord = async (rec) => {
    setSelectedRecord(rec);
    navigate(`/validation/${rec.id}`);
  };

  const handleRevalidate = async () => {
    if (!selectedRecord) return;
    setRevalidating(true);
    try {
      const res = await apiRequest(`/records/${selectedRecord.id}/validate`, { method: "POST" });
      setSelectedRecord(res.record);
      setRecords((prev) => prev.map((r) => (r.id === res.record.id ? res.record : r)));
      showToast("Rule-based validation re-run complete.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setRevalidating(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-navy-200 border-t-navy-800" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="gov-card flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-navy-50 p-2.5 text-navy-800">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-navy-900">Automated Rule-Based Validation Results</h2>
            <p className="text-xs text-slate-500">
              Checks mandatory fields, duplicate Khasra/Registration numbers, area validity, hierarchy consistency, and OCR drift.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {[
            { value: "", label: "All" },
            { value: "valid", label: "Green: Valid" },
            { value: "needs_review", label: "Orange: Needs Review" },
            { value: "error", label: "Red: Error Detected" },
          ].map((tab) => (
            <button
              key={tab.value || "all"}
              onClick={() => setStatusFilter(tab.value)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                statusFilter === tab.value
                  ? "bg-navy-800 text-white"
                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left List */}
        <div className="gov-card overflow-hidden lg:col-span-5">
          <div className="border-b border-slate-100 px-4 py-3">
            <h3 className="text-sm font-semibold text-navy-900">Validated Records ({records.length})</h3>
          </div>
          <div className="max-h-[620px] divide-y divide-slate-100 overflow-y-auto">
            {records.length === 0 ? (
              <p className="p-8 text-center text-sm text-slate-500">No records match the selected validation filter.</p>
            ) : (
              records.map((rec) => (
                <button
                  key={rec.id}
                  onClick={() => handleSelectRecord(rec)}
                  className={`flex w-full items-start justify-between gap-3 px-4 py-3.5 text-left transition hover:bg-slate-50 ${
                    selectedRecord?.id === rec.id ? "bg-navy-50/70" : ""
                  }`}
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-900">
                      #{rec.id} &bull; {rec.owner_name}
                    </p>
                    <p className="truncate text-xs text-slate-500">
                      Khasra {rec.khasra_number} &bull; {rec.village_name}, {rec.district}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-500">
                      {(rec.validation_issues || []).length} issue(s) detected
                    </p>
                  </div>
                  <div className="shrink-0">
                    <ValidationBadge status={rec.validation_status} score={rec.validation_score} />
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Right Detail */}
        <div className="gov-card p-6 lg:col-span-7">
          {!selectedRecord ? (
            <p className="py-16 text-center text-sm text-slate-500">Select a record on the left to inspect validation rules.</p>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2.5">
                    <h3 className="text-lg font-bold text-navy-900">
                      Record #{selectedRecord.id}: {selectedRecord.owner_name}
                    </h3>
                    <ValidationBadge status={selectedRecord.validation_status} score={selectedRecord.validation_score} />
                    <VerificationBadge status={selectedRecord.verification_status} />
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Khasra: <strong>{selectedRecord.khasra_number}</strong> &bull; Village:{" "}
                    <strong>{selectedRecord.village_name}</strong> &bull; District:{" "}
                    <strong>{selectedRecord.district}</strong> &bull; Reg No:{" "}
                    <strong>{selectedRecord.document_registration_number}</strong>
                  </p>
                </div>

                <div className="flex flex-wrap gap-2">
                  <button onClick={handleRevalidate} disabled={revalidating} className="gov-btn-secondary">
                    <RefreshCw className={`h-4 w-4 ${revalidating ? "animate-spin" : ""}`} />
                    <span>Re-run Rules</span>
                  </button>
                  <Link to={`/verification/${selectedRecord.id}`} className="gov-btn-primary">
                    <CheckSquare className="h-4 w-4" />
                    <span>Open Manual Verification</span>
                  </Link>
                </div>
              </div>

              {(selectedRecord.validation_issues || []).length === 0 ? (
                <div className="flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-5 text-emerald-900">
                  <CheckCircle2 className="mt-0.5 h-5 w-5 text-emerald-600 shrink-0" />
                  <div>
                    <p className="font-semibold">All Automated Validation Checks Passed (100%)</p>
                    <p className="mt-1 text-sm text-emerald-800">
                      All mandatory fields are present, formats are valid, area values are consistent, and no duplicate Khasra or registration conflicts were found.
                    </p>
                  </div>
                </div>
              ) : (
                <div className="space-y-3">
                  <h4 className="text-sm font-semibold text-slate-800">
                    Detailed Validation Findings ({selectedRecord.validation_issues.length})
                  </h4>
                  {selectedRecord.validation_issues.map((issue, i) => {
                    const isErr = issue.severity === "error";
                    return (
                      <div
                        key={`${issue.code}-${i}`}
                        className={`flex items-start gap-3 rounded-xl border p-4 ${
                          isErr ? "border-red-200 bg-red-50/80" : "border-amber-200 bg-amber-50/80"
                        }`}
                      >
                        {isErr ? (
                          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
                        ) : (
                          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
                        )}
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <p className={`text-sm font-semibold ${isErr ? "text-red-900" : "text-amber-900"}`}>
                              {issue.title}
                            </p>
                            <span
                              className={`rounded px-2 py-0.5 font-mono text-[10px] font-semibold uppercase ${
                                isErr ? "bg-red-100 text-red-800" : "bg-amber-100 text-amber-800"
                              }`}
                            >
                              {issue.severity} &bull; {issue.code}
                            </span>
                          </div>
                          <p className={`mt-1 text-sm ${isErr ? "text-red-800" : "text-amber-800"}`}>
                            {issue.explanation}
                          </p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
