import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  CheckCircle2,
  CheckSquare,
  ExternalLink,
  History,
  Lock,
  Save,
  XCircle,
} from "lucide-react";
import { apiRequest, getDocumentFileUrl, getDocumentPreviewUrl } from "../api/client";
import { STANDARD_LAND_FIELDS } from "../constants/fields";
import { ValidationBadge, VerificationBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function ManualVerificationPage() {
  const { recordId } = useParams();
  const navigate = useNavigate();
  const { isAdmin } = useAuth();
  const { showToast } = useToast();

  const [records, setRecords] = useState([]);
  const [activeRecord, setActiveRecord] = useState(null);
  const [editValues, setEditValues] = useState({});
  const [remarks, setRemarks] = useState("");
  const [overrideErrors, setOverrideErrors] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const loadQueueAndRecord = async (targetId = recordId) => {
    try {
      const listRes = await apiRequest("/records?per_page=50");
      const list = listRes.records || [];
      setRecords(list);

      const chosenId = targetId || list.find((r) => r.verification_status === "pending")?.id || list[0]?.id;
      if (chosenId) {
        const detail = await apiRequest(`/records/${chosenId}`);
        setActiveRecord(detail.record);
        const initVals = {};
        STANDARD_LAND_FIELDS.forEach((f) => {
          initVals[f.key] = detail.record[f.key] || "Not Detected";
        });
        setEditValues(initVals);
        setRemarks(detail.record.remarks || "");
      } else {
        setActiveRecord(null);
      }
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadQueueAndRecord(recordId);
  }, [recordId]);

  const handleSaveCorrections = async () => {
    if (!activeRecord) return;
    setSaving(true);
    try {
      const res = await apiRequest(`/records/${activeRecord.id}`, {
        method: "PUT",
        body: JSON.stringify({
          ...editValues,
          remarks,
          edit_reason: "Manual verification correction",
        }),
      });
      setActiveRecord(res.record);
      setRecords((prev) => prev.map((r) => (r.id === res.record.id ? res.record : r)));
      showToast("Corrections saved & record re-validated. Original OCR snapshot preserved.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  const handleToggleFieldVerify = async (fieldKey, currentState) => {
    if (!isAdmin || !activeRecord) return;
    try {
      const res = await apiRequest(`/records/${activeRecord.id}/verify-field`, {
        method: "POST",
        body: JSON.stringify({ field: fieldKey, verified: !currentState }),
      });
      setActiveRecord(res.record);
      showToast(`Field '${fieldKey}' marked ${!currentState ? "verified" : "unverified"}.`, "info");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleApprove = async () => {
    if (!activeRecord) return;
    setSaving(true);
    try {
      const res = await apiRequest(`/records/${activeRecord.id}/approve`, {
        method: "POST",
        body: JSON.stringify({ remarks, override_errors: overrideErrors }),
      });
      setActiveRecord(res.record);
      setRecords((prev) => prev.map((r) => (r.id === res.record.id ? res.record : r)));
      showToast(`Record #${activeRecord.id} approved!`, "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  const handleReject = async () => {
    if (!activeRecord) return;
    if (remarks.trim().length < 5) {
      showToast("Please enter rejection remarks (at least 5 characters).", "warning");
      return;
    }
    setSaving(true);
    try {
      const res = await apiRequest(`/records/${activeRecord.id}/reject`, {
        method: "POST",
        body: JSON.stringify({ remarks }),
      });
      setActiveRecord(res.record);
      setRecords((prev) => prev.map((r) => (r.id === res.record.id ? res.record : r)));
      showToast(`Record #${activeRecord.id} rejected.`, "warning");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSaving(false);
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
      <div className="gov-card flex flex-col justify-between gap-4 p-5 lg:flex-row lg:items-center">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-navy-50 p-2.5 text-navy-800">
            <CheckSquare className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-navy-900">Manual Verification &amp; Approval Workbench</h2>
            <p className="text-xs text-slate-500">
              Compare original scanned document against OCR output, verify individual fields, and approve or reject.
            </p>
          </div>
        </div>

        <select
          value={activeRecord?.id || ""}
          onChange={(e) => navigate(`/verification/${e.target.value}`)}
          className="gov-input w-full lg:w-96"
        >
          {records.map((r) => (
            <option key={r.id} value={r.id}>
              #{r.id} — {r.owner_name} (Khasra {r.khasra_number}) [{r.verification_status.toUpperCase()}]
            </option>
          ))}
        </select>
      </div>

      {!isAdmin && (
        <div className="flex items-center gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <Lock className="h-5 w-5 shrink-0 text-amber-700" />
          <span>
            You are signed in as a <strong>Data Entry Operator</strong>. You can edit and save OCR corrections, but only an{" "}
            <strong>Administrator</strong> can verify individual fields or approve/reject land records.
          </span>
        </div>
      )}

      {!activeRecord ? (
        <div className="gov-card p-10 text-center text-sm text-slate-500">No land records available for verification.</div>
      ) : (
        <div className="grid gap-6 xl:grid-cols-12">
          {/* Left: Original Uploaded Document + Raw Text */}
          <div className="space-y-5 xl:col-span-5">
            <div className="gov-card overflow-hidden">
              <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
                <h3 className="text-sm font-semibold text-navy-900">Original Uploaded Document</h3>
                {activeRecord.document && (
                  <a
                    href={getDocumentFileUrl(activeRecord.document.id)}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs font-semibold text-navy-700 hover:underline"
                  >
                    <span>Open Original</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                )}
              </div>
              <div className="bg-slate-100 p-3">
                {activeRecord.document ? (
                  <img
                    src={getDocumentPreviewUrl(activeRecord.document.id)}
                    alt={activeRecord.document.original_filename}
                    className="mx-auto max-h-[450px] rounded border border-slate-200 bg-white object-contain"
                  />
                ) : (
                  <p className="p-8 text-center text-xs text-slate-500">No linked document attached.</p>
                )}
              </div>
            </div>

            <div className="gov-card p-4">
              <h4 className="text-sm font-semibold text-navy-900">Original Document OCR Text</h4>
              <pre className="mt-2 max-h-56 overflow-auto whitespace-pre-wrap rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-xs text-slate-700">
                {activeRecord.document?.raw_ocr_text || "No OCR text stored."}
              </pre>
            </div>
          </div>

          {/* Right: Side-by-Side Comparison, Field Verification, Approve/Reject & History */}
          <div className="space-y-5 xl:col-span-7">
            <div className="gov-card p-6">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
                <div>
                  <h3 className="text-base font-bold text-navy-900">
                    Record #{activeRecord.id} Comparison &amp; Field Verification
                  </h3>
                  <p className="text-xs text-slate-500">
                    Original OCR values are shown beneath edited fields so original ownership records are never silently lost.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <ValidationBadge status={activeRecord.validation_status} score={activeRecord.validation_score} />
                  <VerificationBadge status={activeRecord.verification_status} />
                </div>
              </div>

              <div className="mt-4 space-y-3">
                {STANDARD_LAND_FIELDS.map((field) => {
                  const origVal = activeRecord.original_ocr_snapshot?.[field.key];
                  const isVerified = Boolean(activeRecord.field_verification_status?.[field.key]?.verified);
                  const currentVal = editValues[field.key] ?? "";
                  const modified = origVal && origVal !== currentVal;

                  return (
                    <div
                      key={field.key}
                      className="grid items-center gap-3 rounded-lg border border-slate-200 bg-slate-50/50 p-3 sm:grid-cols-12"
                    >
                      <div className="sm:col-span-4">
                        <p className="text-xs font-semibold text-slate-800">{field.label}</p>
                        {origVal && (
                          <p className={`mt-0.5 text-[11px] ${modified ? "text-amber-700 font-medium" : "text-slate-500"}`}>
                            OCR Snapshot: {origVal}
                          </p>
                        )}
                      </div>
                      <div className="sm:col-span-6">
                        <input
                          type="text"
                          value={currentVal}
                          onChange={(e) => setEditValues((prev) => ({ ...prev, [field.key]: e.target.value }))}
                          className="gov-input"
                        />
                      </div>
                      <div className="flex justify-end sm:col-span-2">
                        <button
                          type="button"
                          disabled={!isAdmin}
                          onClick={() => handleToggleFieldVerify(field.key, isVerified)}
                          className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition ${
                            isVerified
                              ? "border-emerald-300 bg-emerald-50 text-emerald-700"
                              : "border-slate-300 bg-white text-slate-600 hover:bg-slate-50"
                          } disabled:opacity-50`}
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          <span>{isVerified ? "Verified" : "Verify"}</span>
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="mt-5">
                <label className="mb-1.5 block text-xs font-semibold uppercase text-slate-600">
                  Verification Remarks (Required for Rejection / Error Override)
                </label>
                <textarea
                  rows={2}
                  value={remarks}
                  onChange={(e) => setRemarks(e.target.value)}
                  className="gov-input"
                  placeholder="Add verification notes, discrepancies observed, or approval justification..."
                />
              </div>

              {isAdmin && activeRecord.validation_status === "error" && (
                <label className="mt-3 flex items-center gap-2 text-xs text-red-700">
                  <input
                    type="checkbox"
                    checked={overrideErrors}
                    onChange={(e) => setOverrideErrors(e.target.checked)}
                    className="rounded border-red-300"
                  />
                  <span>Administrative override: approve despite active Red validation errors (remarks required)</span>
                </label>
              )}

              <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                <button type="button" onClick={handleSaveCorrections} disabled={saving} className="gov-btn-secondary">
                  <Save className="h-4 w-4" />
                  <span>Save Edits &amp; Re-validate</span>
                </button>

                {isAdmin && (
                  <div className="flex flex-wrap gap-2.5">
                    <button
                      type="button"
                      onClick={handleReject}
                      disabled={saving}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-red-700 disabled:opacity-50"
                    >
                      <XCircle className="h-4 w-4" />
                      <span>Reject Record</span>
                    </button>
                    <button
                      type="button"
                      onClick={handleApprove}
                      disabled={saving}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <CheckCircle2 className="h-4 w-4" />
                      <span>Approve Record</span>
                    </button>
                  </div>
                )}
              </div>
            </div>

            {/* Verification History */}
            <div className="gov-card p-5">
              <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
                <History className="h-4 w-4 text-navy-700" />
                <h4 className="text-sm font-semibold text-navy-900">Verification &amp; Audit History</h4>
              </div>
              <div className="mt-3 space-y-3">
                {(activeRecord.history || []).map((h) => (
                  <div key={h.id} className="rounded-lg border border-slate-100 bg-slate-50 px-3.5 py-2.5 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold uppercase text-navy-800">{h.action.replace("_", " ")}</span>
                      <span className="text-slate-500">{new Date(h.created_at).toLocaleString()}</span>
                    </div>
                    <p className="mt-1 text-slate-700">
                      By <strong>{h.user_name}</strong>: {h.remarks}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
