import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  FileSearch,
  Loader2,
  RefreshCw,
  Save,
  ShieldCheck,
} from "lucide-react";
import { apiRequest, getDocumentPreviewUrl } from "../api/client";
import { STANDARD_LAND_FIELDS } from "../constants/fields";
import { ValidationBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

const EMPTY_FIELDS = STANDARD_LAND_FIELDS.reduce((acc, f) => ({ ...acc, [f.key]: "Not Detected" }), {});

export default function OcrExtractionPage() {
  const { documentId } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [documents, setDocuments] = useState([]);
  const [selectedDocId, setSelectedDocId] = useState(documentId || "");
  const [doc, setDoc] = useState(null);
  const [fields, setFields] = useState(EMPTY_FIELDS);
  const [previewValidation, setPreviewValidation] = useState(null);
  const [engineChoice, setEngineChoice] = useState("auto");
  const [loading, setLoading] = useState(true);
  const [extracting, setExtracting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [remarks, setRemarks] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const res = await apiRequest("/documents?per_page=30");
        const list = res.documents || [];
        setDocuments(list);
        if (documentId) {
          setSelectedDocId(String(documentId));
        } else if (list.length > 0) {
          setSelectedDocId(String(list[0].id));
        }
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        setLoading(false);
      }
    })();
  }, [documentId, showToast]);

  useEffect(() => {
    if (!selectedDocId) return;
    let active = true;
    (async () => {
      try {
        const res = await apiRequest(`/documents/${selectedDocId}`);
        if (!active) return;
        const d = res.document;
        setDoc(d);
        if (d.extracted_fields) {
          setFields({ ...EMPTY_FIELDS, ...d.extracted_fields });
        } else {
          setFields(EMPTY_FIELDS);
        }
        setPreviewValidation(null);
      } catch (err) {
        if (active) showToast(err.message, "error");
      }
    })();
    return () => {
      active = false;
    };
  }, [selectedDocId, showToast]);

  const handleRunOcr = async () => {
    if (!selectedDocId) return;
    setExtracting(true);
    try {
      const res = await apiRequest(`/documents/${selectedDocId}/process-ocr?engine=${engineChoice}`, {
        method: "POST",
      });
      setDoc(res.document);
      setFields({ ...EMPTY_FIELDS, ...(res.document.extracted_fields || {}) });
      setPreviewValidation(res.preview_validation);
      showToast(`OCR extracted using ${res.document.ocr_engine_used}`, "success");
    } catch (err) {
      showToast(err.message || "OCR processing failed.", "error");
    } finally {
      setExtracting(false);
    }
  };

  const handleSaveRecord = async (e) => {
    e.preventDefault();
    if (!doc) return;
    setSaving(true);
    try {
      let savedRecord;
      if (doc.land_record_id) {
        const res = await apiRequest(`/records/${doc.land_record_id}`, {
          method: "PUT",
          body: JSON.stringify({ ...fields, remarks }),
        });
        savedRecord = res.record;
        showToast("Updated digitized land record and re-ran validation.", "success");
      } else {
        const res = await apiRequest("/records", {
          method: "POST",
          body: JSON.stringify({ document_id: doc.id, ...fields, remarks }),
        });
        savedRecord = res.record;
        showToast("Land record saved and validated!", "success");
      }
      navigate(`/validation/${savedRecord.id}`);
    } catch (err) {
      showToast(err.message || "Failed to save land record.", "error");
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
      {/* Document Selector & OCR Controls */}
      <div className="gov-card flex flex-col justify-between gap-4 p-5 lg:flex-row lg:items-center">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-navy-50 p-2.5 text-navy-800">
            <FileSearch className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-navy-900">OCR Data Extraction &amp; Field Mapping</h2>
            <p className="text-xs text-slate-500">
              Unidentified fields remain marked as &ldquo;Not Detected&rdquo; — verify or edit before saving to the registry.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={selectedDocId}
            onChange={(e) => {
              setSelectedDocId(e.target.value);
              navigate(`/ocr-extraction/${e.target.value}`);
            }}
            className="gov-input w-64"
          >
            <option value="" disabled>
              Select an uploaded document
            </option>
            {documents.map((d) => (
              <option key={d.id} value={d.id}>
                #{d.id} — {d.original_filename}
              </option>
            ))}
          </select>

          <select value={engineChoice} onChange={(e) => setEngineChoice(e.target.value)} className="gov-input w-40">
            <option value="auto">Engine: Auto</option>
            <option value="easyocr">EasyOCR</option>
            <option value="tesseract">Tesseract OCR</option>
          </select>

          <button type="button" onClick={handleRunOcr} disabled={extracting || !doc} className="gov-btn-secondary">
            {extracting ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            <span>{extracting ? "Processing OCR..." : "Run / Re-run OCR"}</span>
          </button>
        </div>
      </div>

      {!doc ? (
        <div className="gov-card p-10 text-center">
          <p className="text-sm text-slate-600">No uploaded documents found.</p>
          <Link to="/upload" className="gov-btn-primary mt-4">
            Upload a Land Document
          </Link>
        </div>
      ) : (
        <div className="grid gap-6 xl:grid-cols-12">
          {/* Left: Document Preview & Raw OCR Text */}
          <div className="space-y-5 xl:col-span-5">
            <div className="gov-card overflow-hidden">
              <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
                <h3 className="text-sm font-semibold text-navy-900">Document Preview</h3>
                <span className="text-xs text-slate-500">
                  {doc.ocr_engine_used || "Not processed"}{" "}
                  {doc.ocr_confidence != null ? `• ${doc.ocr_confidence}% conf.` : ""}
                </span>
              </div>
              <div className="bg-slate-100 p-3">
                {doc.has_preview || doc.file_type !== "pdf" ? (
                  <img
                    src={getDocumentPreviewUrl(doc.id)}
                    alt={doc.original_filename}
                    className="mx-auto max-h-[440px] rounded border border-slate-200 bg-white object-contain"
                  />
                ) : (
                  <div className="p-8 text-center text-xs text-slate-500">
                    Click &ldquo;Run / Re-run OCR&rdquo; to generate page preview and extract text.
                  </div>
                )}
              </div>
            </div>

            {doc.error_message && (
              <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                <p className="font-semibold">OCR Extraction Error</p>
                <p className="mt-1 text-xs">{doc.error_message}</p>
              </div>
            )}

            <div className="gov-card p-4">
              <h3 className="text-sm font-semibold text-navy-900">Raw OCR Extracted Text</h3>
              <pre className="mt-2 max-h-60 overflow-auto whitespace-pre-wrap rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-xs text-slate-700">
                {doc.raw_ocr_text || "No OCR text extracted yet. Click 'Run / Re-run OCR' above."}
              </pre>
            </div>
          </div>

          {/* Right: Editable 13-Field Structured Form */}
          <form onSubmit={handleSaveRecord} className="gov-card p-6 xl:col-span-7">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
              <div>
                <h3 className="text-base font-bold text-navy-900">Extracted Land Record Attributes (13 Standard Fields)</h3>
                <p className="text-xs text-slate-500">
                  Original OCR extraction is preserved automatically for audit comparison.
                </p>
              </div>
              {previewValidation && (
                <ValidationBadge status={previewValidation.validation_status} score={previewValidation.validation_score} />
              )}
            </div>

            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              {STANDARD_LAND_FIELDS.map((field) => {
                const val = fields[field.key] ?? "Not Detected";
                const isUndetected = val === "Not Detected" || !val.trim();
                return (
                  <div key={field.key} className={field.key === "document_registration_number" ? "sm:col-span-2" : ""}>
                    <div className="mb-1 flex items-center justify-between">
                      <label className="text-xs font-semibold text-slate-700">
                        {field.label} {field.required && <span className="text-red-500">*</span>}
                      </label>
                      {isUndetected ? (
                        <span className="inline-flex items-center gap-1 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                          <AlertTriangle className="h-3 w-3" />
                          Not Detected
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-emerald-700">
                          <CheckCircle2 className="h-3 w-3" />
                          Extracted
                        </span>
                      )}
                    </div>
                    <input
                      type="text"
                      value={val}
                      onChange={(e) => setFields((prev) => ({ ...prev, [field.key]: e.target.value }))}
                      placeholder={field.placeholder}
                      className={`gov-input ${isUndetected ? "border-amber-300 bg-amber-50/40" : ""}`}
                    />
                  </div>
                );
              })}

              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-semibold text-slate-700">Operator Notes / Remarks</label>
                <textarea
                  rows={2}
                  value={remarks}
                  onChange={(e) => setRemarks(e.target.value)}
                  className="gov-input"
                  placeholder="Optional notes about scan legibility or corrections made..."
                />
              </div>
            </div>

            <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
              {doc.land_record_id ? (
                <Link to={`/validation/${doc.land_record_id}`} className="gov-btn-secondary">
                  <ShieldCheck className="h-4 w-4 text-navy-700" />
                  <span>View Existing Record #{doc.land_record_id}</span>
                </Link>
              ) : (
                <span className="text-xs text-slate-500">Saving will execute automatic rule-based validation.</span>
              )}

              <button type="submit" disabled={saving} className="gov-btn-primary">
                {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                <span>{doc.land_record_id ? "Update & Re-Validate Record" : "Save & Validate Land Record"}</span>
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
