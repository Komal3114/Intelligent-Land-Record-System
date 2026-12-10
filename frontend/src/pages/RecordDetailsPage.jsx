import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  CheckSquare,
  Edit3,
  ExternalLink,
  History,
  Save,
  Trash2,
  X,
} from "lucide-react";
import { apiRequest, getDocumentFileUrl, getDocumentPreviewUrl } from "../api/client";
import ConfirmDialog from "../components/ConfirmDialog";
import { FieldValueDisplay, ValidationBadge, VerificationBadge } from "../components/StatusBadge";
import { STANDARD_LAND_FIELDS } from "../constants/fields";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function RecordDetailsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { isAdmin } = useAuth();
  const { showToast } = useToast();

  const [record, setRecord] = useState(null);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [formValues, setFormValues] = useState({});
  const [editReason, setEditReason] = useState("");
  const [saving, setSaving] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const loadRecord = async () => {
    setLoading(true);
    try {
      const res = await apiRequest(`/records/${id}`);
      setRecord(res.record);
      const init = {};
      STANDARD_LAND_FIELDS.forEach((f) => {
        init[f.key] = res.record[f.key] || "Not Detected";
      });
      setFormValues(init);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRecord();
  }, [id]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await apiRequest(`/records/${id}`, {
        method: "PUT",
        body: JSON.stringify({
          ...formValues,
          edit_reason: editReason.trim() || "Updated via Record Details page",
        }),
      });
      setRecord(res.record);
      setEditing(false);
      setEditReason("");
      showToast("Record updated with audit trail and re-validated.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    setSaving(true);
    try {
      await apiRequest(`/records/${id}`, { method: "DELETE" });
      showToast(`Record #${id} deleted.`, "success");
      navigate("/records");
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

  if (!record) {
    return (
      <div className="gov-card p-10 text-center">
        <p className="text-sm text-slate-600">Land record not found.</p>
        <Link to="/records" className="gov-btn-primary mt-4">
          Back to Land Records
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="gov-card flex flex-wrap items-center justify-between gap-4 p-5">
        <div className="flex items-center gap-3">
          <Link to="/records" className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100">
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h2 className="text-lg font-bold text-navy-900">
                Land Record #{record.id} &mdash; {record.owner_name}
              </h2>
              <ValidationBadge status={record.validation_status} score={record.validation_score} />
              <VerificationBadge status={record.verification_status} />
            </div>
            <p className="mt-0.5 text-xs text-slate-500">
              Khasra {record.khasra_number} &bull; {record.village_name}, {record.district} &bull; Created{" "}
              {new Date(record.created_at).toLocaleString()}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link to={`/verification/${record.id}`} className="gov-btn-secondary">
            <CheckSquare className="h-4 w-4 text-emerald-700" />
            <span>Manual Verification</span>
          </Link>
          <button type="button" onClick={() => setEditing((v) => !v)} className="gov-btn-primary">
            {editing ? <X className="h-4 w-4" /> : <Edit3 className="h-4 w-4" />}
            <span>{editing ? "Cancel Edit" : "Edit Record"}</span>
          </button>
          {isAdmin && (
            <button
              type="button"
              onClick={() => setConfirmDelete(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-sm font-medium text-red-700 hover:bg-red-100"
            >
              <Trash2 className="h-4 w-4" />
              <span>Delete</span>
            </button>
          )}
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-12">
        <div className="space-y-6 xl:col-span-7">
          {editing ? (
            <form onSubmit={handleSave} className="gov-card p-6">
              <h3 className="border-b border-slate-100 pb-3 text-base font-bold text-navy-900">
                Edit Land Record (Audit Trail Enabled)
              </h3>
              <div className="mt-4 grid gap-4 sm:grid-cols-2">
                {STANDARD_LAND_FIELDS.map((f) => (
                  <div key={f.key} className={f.key === "document_registration_number" ? "sm:col-span-2" : ""}>
                    <label className="mb-1 block text-xs font-semibold text-slate-700">{f.label}</label>
                    <input
                      type="text"
                      value={formValues[f.key] || ""}
                      onChange={(e) => setFormValues((prev) => ({ ...prev, [f.key]: e.target.value }))}
                      className="gov-input"
                    />
                  </div>
                ))}
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Reason for Edit (Audit Log)</label>
                  <input
                    type="text"
                    value={editReason}
                    onChange={(e) => setEditReason(e.target.value)}
                    className="gov-input"
                    placeholder="e.g., Corrected spelling of village name per scanned document"
                  />
                </div>
              </div>
              <div className="mt-5 flex justify-end gap-3">
                <button type="button" onClick={() => setEditing(false)} className="gov-btn-secondary">
                  Cancel
                </button>
                <button type="submit" disabled={saving} className="gov-btn-primary">
                  <Save className="h-4 w-4" />
                  <span>{saving ? "Saving..." : "Save Changes & Re-validate"}</span>
                </button>
              </div>
            </form>
          ) : (
            <div className="gov-card overflow-hidden">
              <div className="border-b border-slate-100 px-6 py-4">
                <h3 className="text-base font-bold text-navy-900">Structured Land Ownership &amp; Parcel Details</h3>
              </div>
              <dl className="divide-y divide-slate-100">
                {STANDARD_LAND_FIELDS.map((f) => {
                  const verifiedInfo = record.field_verification_status?.[f.key];
                  return (
                    <div key={f.key} className="grid grid-cols-1 gap-1 px-6 py-3 sm:grid-cols-3 sm:gap-4">
                      <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">{f.label}</dt>
                      <dd className="flex items-center justify-between gap-2 text-sm sm:col-span-2">
                        <FieldValueDisplay value={record[f.key]} />
                        {verifiedInfo?.verified && (
                          <span className="inline-flex items-center gap-1 rounded bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
                            <CheckCircle2 className="h-3 w-3" />
                            Verified
                          </span>
                        )}
                      </dd>
                    </div>
                  );
                })}
                <div className="grid grid-cols-1 gap-1 px-6 py-3 sm:grid-cols-3 sm:gap-4">
                  <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">Remarks</dt>
                  <dd className="text-sm text-slate-700 sm:col-span-2">{record.remarks || "—"}</dd>
                </div>
              </dl>
            </div>
          )}

          {/* Validation Findings */}
          <div className="gov-card p-5">
            <h3 className="text-base font-bold text-navy-900">
              Validation Diagnostics ({(record.validation_issues || []).length})
            </h3>
            {(record.validation_issues || []).length === 0 ? (
              <p className="mt-2 text-sm text-emerald-700">No validation errors or warnings detected.</p>
            ) : (
              <div className="mt-3 space-y-2.5">
                {record.validation_issues.map((iss, idx) => (
                  <div
                    key={idx}
                    className={`rounded-lg border p-3 text-xs ${
                      iss.severity === "error"
                        ? "border-red-200 bg-red-50 text-red-900"
                        : "border-amber-200 bg-amber-50 text-amber-900"
                    }`}
                  >
                    <p className="font-semibold">{iss.title}</p>
                    <p className="mt-0.5">{iss.explanation}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right: Linked Document + Audit History */}
        <div className="space-y-6 xl:col-span-5">
          <div className="gov-card overflow-hidden">
            <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
              <h3 className="text-sm font-semibold text-navy-900">Source Document</h3>
              {record.document && (
                <a
                  href={getDocumentFileUrl(record.document.id)}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-navy-700 hover:underline"
                >
                  <span>Download / Open</span>
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              )}
            </div>
            <div className="bg-slate-100 p-3">
              {record.document ? (
                <img
                  src={getDocumentPreviewUrl(record.document.id)}
                  alt={record.document.original_filename}
                  className="mx-auto max-h-96 rounded border border-slate-200 bg-white object-contain"
                />
              ) : (
                <p className="p-8 text-center text-xs text-slate-500">Manual entry (no attached scan).</p>
              )}
            </div>
          </div>

          <div className="gov-card p-5">
            <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
              <History className="h-4 w-4 text-navy-700" />
              <h3 className="text-sm font-semibold text-navy-900">Audit &amp; Verification Trail</h3>
            </div>
            <div className="mt-3 max-h-80 space-y-3 overflow-y-auto">
              {(record.history || []).map((h) => (
                <div key={h.id} className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold uppercase text-navy-800">{h.action.replace("_", " ")}</span>
                    <span className="text-slate-500">{new Date(h.created_at).toLocaleString()}</span>
                  </div>
                  <p className="mt-1 text-slate-700">
                    <strong>{h.user_name}</strong>: {h.remarks}
                  </p>
                  {h.new_values && h.previous_values && (
                    <div className="mt-1.5 rounded bg-white p-2 font-mono text-[11px] text-slate-600">
                      {Object.keys(h.new_values).map((k) => (
                        <div key={k}>
                          {k}: &ldquo;{h.previous_values[k]}&rdquo; &rarr; &ldquo;{h.new_values[k]}&rdquo;
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <ConfirmDialog
        open={confirmDelete}
        title="Confirm Record Deletion"
        message={`Delete Land Record #${record.id} (${record.owner_name}) permanently?`}
        confirmLabel="Delete Record"
        loading={saving}
        onCancel={() => setConfirmDelete(false)}
        onConfirm={handleDelete}
      />
    </div>
  );
}
