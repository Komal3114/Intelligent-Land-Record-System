import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  CheckCircle2,
  FileImage,
  FileText,
  FileUp,
  Loader2,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { apiRequest, uploadDocumentWithProgress } from "../api/client";
import { useToast } from "../context/ToastContext";

const ALLOWED_TYPES = ["application/pdf", "image/jpeg", "image/png"];
const ALLOWED_EXTS = [".pdf", ".jpg", ".jpeg", ".png"];
const MAX_MB = 16;

export default function UploadDocumentPage() {
  const { showToast } = useToast();
  const navigate = useNavigate();
  const fileInputRef = useRef(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const [validationError, setValidationError] = useState("");
  const [uploadProgress, setUploadProgress] = useState(0);
  const [stage, setStage] = useState("idle"); // idle | uploading | processing_ocr | done | error
  const [statusMessage, setStatusMessage] = useState("");
  const [recentDocs, setRecentDocs] = useState([]);

  const loadRecentDocs = async () => {
    try {
      const res = await apiRequest("/documents?per_page=8");
      setRecentDocs(res.documents || []);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadRecentDocs();
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, []);

  const validateAndSelectFile = (file) => {
    setValidationError("");
    setStage("idle");
    setUploadProgress(0);
    if (!file) return;

    const nameLower = file.name.toLowerCase();
    const validExt = ALLOWED_EXTS.some((ext) => nameLower.endsWith(ext));
    const validMime = !file.type || ALLOWED_TYPES.includes(file.type);
    if (!validExt || !validMime) {
      setValidationError("Unsupported file format. Please upload PDF, JPG, JPEG, or PNG files only.");
      setSelectedFile(null);
      return;
    }
    if (file.size === 0) {
      setValidationError("Selected file is empty (0 bytes).");
      setSelectedFile(null);
      return;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      setValidationError(`File exceeds ${MAX_MB} MB limit (${(file.size / (1024 * 1024)).toFixed(2)} MB).`);
      setSelectedFile(null);
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    if (file.type.startsWith("image/")) {
      setPreviewUrl(URL.createObjectURL(file));
    } else {
      setPreviewUrl("");
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSelectFile(e.dataTransfer.files[0]);
    }
  };

  const handleUploadAndExtract = async () => {
    if (!selectedFile) return;
    setValidationError("");
    setStage("uploading");
    setUploadProgress(0);
    setStatusMessage("Encrypting and uploading document to secure repository...");

    let uploadedDoc = null;
    try {
      const upRes = await uploadDocumentWithProgress(selectedFile, (pct) => setUploadProgress(pct));
      uploadedDoc = upRes.document;
      setUploadProgress(100);
      showToast("Document uploaded. Running OpenCV & OCR extraction...", "info");

      setStage("processing_ocr");
      setStatusMessage("Running OpenCV image preprocessing and OCR text extraction...");
      await apiRequest(`/documents/${uploadedDoc.id}/process-ocr`, { method: "POST" });

      setStage("done");
      setStatusMessage("OCR extraction complete! Redirecting to structured form...");
      showToast("OCR extraction completed successfully!", "success");
      loadRecentDocs();
      setTimeout(() => {
        navigate(`/ocr-extraction/${uploadedDoc.id}`);
      }, 400);
    } catch (err) {
      setStage("error");
      setValidationError(err.message || "Document processing failed.");
      showToast(err.message || "Processing failed.", "error");
      loadRecentDocs();
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="gov-card p-6">
        <div className="border-b border-slate-100 pb-4">
          <h2 className="text-lg font-bold text-navy-900">Upload Land Record Document</h2>
          <p className="mt-1 text-sm text-slate-600">
            Upload scanned Khatauni, Jamabandi, Sale Deeds, or Patta extracts (PDF, JPG, JPEG, PNG up to {MAX_MB} MB).
          </p>
        </div>

        {/* Drag & Drop Zone */}
        <div
          onDragEnter={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`mt-5 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-10 text-center transition ${
            dragActive
              ? "border-navy-700 bg-navy-50"
              : "border-slate-300 bg-slate-50/70 hover:border-navy-600 hover:bg-slate-50"
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.jpg,.jpeg,.png"
            className="hidden"
            onChange={(e) => validateAndSelectFile(e.target.files?.[0])}
          />
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-navy-100 text-navy-800">
            <UploadCloud className="h-7 w-7" />
          </div>
          <p className="mt-3 text-sm font-semibold text-slate-800">
            Drag and drop your land document here, or <span className="text-navy-700 underline">browse files</span>
          </p>
          <p className="mt-1 text-xs text-slate-500">Supported formats: PDF, JPG, JPEG, PNG &bull; Max size: {MAX_MB} MB</p>
        </div>

        {validationError && (
          <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-red-200 bg-red-50 p-3.5 text-sm text-red-700">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{validationError}</span>
          </div>
        )}

        {/* File Preview & Progress */}
        {selectedFile && (
          <div className="mt-5 rounded-xl border border-slate-200 bg-white p-4">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-center gap-4 min-w-0">
                {previewUrl ? (
                  <img
                    src={previewUrl}
                    alt="Document preview"
                    className="h-20 w-20 rounded-lg border border-slate-200 object-cover shrink-0"
                  />
                ) : (
                  <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-lg border border-slate-200 bg-navy-50 text-navy-800">
                    {selectedFile.name.toLowerCase().endsWith(".pdf") ? (
                      <FileText className="h-9 w-9" />
                    ) : (
                      <FileImage className="h-9 w-9" />
                    )}
                  </div>
                )}
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-slate-900">{selectedFile.name}</p>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Size: {(selectedFile.size / 1024).toFixed(1)} KB &bull; Type:{" "}
                    {selectedFile.type || selectedFile.name.split(".").pop().toUpperCase()}
                  </p>
                  {stage !== "idle" && (
                    <p className="mt-1.5 flex items-center gap-1.5 text-xs font-medium text-navy-700">
                      {stage === "done" ? (
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                      ) : stage === "error" ? (
                        <AlertCircle className="h-3.5 w-3.5 text-red-600" />
                      ) : (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      )}
                      <span>{statusMessage}</span>
                    </p>
                  )}
                </div>
              </div>

              <button
                type="button"
                onClick={handleUploadAndExtract}
                disabled={stage === "uploading" || stage === "processing_ocr"}
                className="gov-btn-primary shrink-0"
              >
                {stage === "uploading" || stage === "processing_ocr" ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>{stage === "uploading" ? `Uploading ${uploadProgress}%` : "Extracting OCR..."}</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    <span>Upload &amp; Run OCR Extraction</span>
                  </>
                )}
              </button>
            </div>

            {(stage === "uploading" || stage === "processing_ocr" || stage === "done") && (
              <div className="mt-4">
                <div className="flex justify-between text-xs font-medium text-slate-600">
                  <span>Upload Progress</span>
                  <span>{uploadProgress}%</span>
                </div>
                <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    className={`h-full transition-all duration-300 ${
                      stage === "done" ? "bg-emerald-600" : "bg-navy-800"
                    }`}
                    style={{ width: `${stage === "processing_ocr" || stage === "done" ? 100 : uploadProgress}%` }}
                  />
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Recent Uploaded Documents Table */}
      <div className="gov-card overflow-hidden">
        <div className="border-b border-slate-100 px-6 py-4">
          <h3 className="text-base font-semibold text-navy-900">Uploaded Documents History</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-5 py-3">Document</th>
                <th className="px-5 py-3">Format &amp; Size</th>
                <th className="px-5 py-3">OCR Engine</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {recentDocs.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-5 py-8 text-center text-slate-500">
                    No documents uploaded yet.
                  </td>
                </tr>
              ) : (
                recentDocs.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-50">
                    <td className="px-5 py-3 font-medium text-slate-900">{doc.original_filename}</td>
                    <td className="px-5 py-3 text-xs text-slate-600">
                      {doc.file_type.toUpperCase()} &bull; {(doc.file_size / 1024).toFixed(1)} KB
                    </td>
                    <td className="px-5 py-3 text-xs text-slate-600">
                      {doc.ocr_engine_used || "—"}
                      {doc.ocr_confidence ? ` (${doc.ocr_confidence}%)` : ""}
                    </td>
                    <td className="px-5 py-3">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          doc.processing_status === "processed"
                            ? "bg-emerald-50 text-emerald-700"
                            : doc.processing_status === "failed"
                            ? "bg-red-50 text-red-700"
                            : "bg-amber-50 text-amber-800"
                        }`}
                      >
                        {doc.processing_status}
                      </span>
                    </td>
                    <td className="px-5 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => navigate(`/ocr-extraction/${doc.id}`)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1 text-xs font-medium text-navy-800 hover:bg-navy-50"
                      >
                        <FileUp className="h-3.5 w-3.5" />
                        <span>{doc.land_record_id ? "View Extraction" : "Extract / Review"}</span>
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
