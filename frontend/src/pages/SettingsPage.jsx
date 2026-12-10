import { useEffect, useState } from "react";
import { Save, Settings } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function SettingsPage() {
  const { isAdmin } = useAuth();
  const { showToast } = useToast();

  const [values, setValues] = useState({
    ocr_engine: "auto",
    max_upload_mb: "16",
    auto_validate_on_save: "true",
    min_confidence_threshold: "70",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const res = await apiRequest("/settings");
        const map = {};
        (res.settings || []).forEach((s) => {
          map[s.key] = s.value;
        });
        setValues((prev) => ({ ...prev, ...map }));
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        setLoading(false);
      }
    })();
  }, [showToast]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiRequest("/settings", {
        method: "PUT",
        body: JSON.stringify({ settings: values }),
      });
      showToast("System settings updated.", "success");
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
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="gov-card p-6">
        <div className="flex items-center gap-3 border-b border-slate-100 pb-4">
          <div className="rounded-xl bg-navy-50 p-2.5 text-navy-800">
            <Settings className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-navy-900">System &amp; OCR Engine Settings</h2>
            <p className="text-xs text-slate-500">
              Configure OCR pipeline engine, upload limits, and automated validation thresholds.
            </p>
          </div>
        </div>

        <form onSubmit={handleSave} className="mt-5 space-y-5">
          <div>
            <label className="mb-1.5 block text-sm font-semibold text-slate-800">Default OCR Processing Engine</label>
            <select
              disabled={!isAdmin}
              value={values.ocr_engine}
              onChange={(e) => setValues({ ...values, ocr_engine: e.target.value })}
              className="gov-input"
            >
              <option value="auto">Auto (PyMuPDF Digital Text + EasyOCR &amp; OpenCV Fallback)</option>
              <option value="easyocr">EasyOCR + OpenCV Preprocessing</option>
              <option value="tesseract">Tesseract OCR (Requires System Tesseract Binary)</option>
            </select>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-800">Max Upload Size (MB)</label>
              <input
                type="number"
                min={1}
                max={50}
                disabled={!isAdmin}
                value={values.max_upload_mb}
                onChange={(e) => setValues({ ...values, max_upload_mb: e.target.value })}
                className="gov-input"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-semibold text-slate-800">Min OCR Confidence Threshold (%)</label>
              <input
                type="number"
                min={10}
                max={99}
                disabled={!isAdmin}
                value={values.min_confidence_threshold}
                onChange={(e) => setValues({ ...values, min_confidence_threshold: e.target.value })}
                className="gov-input"
              />
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-semibold text-slate-800">Auto-Run Rule Validation on Save</label>
            <select
              disabled={!isAdmin}
              value={values.auto_validate_on_save}
              onChange={(e) => setValues({ ...values, auto_validate_on_save: e.target.value })}
              className="gov-input"
            >
              <option value="true">Enabled (Recommended)</option>
              <option value="false">Manual Trigger Only</option>
            </select>
          </div>

          {isAdmin ? (
            <div className="flex justify-end border-t border-slate-100 pt-4">
              <button type="submit" disabled={saving} className="gov-btn-primary">
                <Save className="h-4 w-4" />
                <span>{saving ? "Saving..." : "Save Configuration"}</span>
              </button>
            </div>
          ) : (
            <p className="rounded-lg bg-slate-50 px-4 py-2.5 text-xs text-slate-600">
              Only Administrators can modify system-wide OCR and validation settings.
            </p>
          )}
        </form>
      </div>
    </div>
  );
}
