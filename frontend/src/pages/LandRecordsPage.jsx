import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Download,
  Eye,
  FileSpreadsheet,
  Search,
  Trash2,
} from "lucide-react";
import { apiRequest, downloadAuthenticatedBlob } from "../api/client";
import ConfirmDialog from "../components/ConfirmDialog";
import { ValidationBadge, VerificationBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function LandRecordsPage() {
  const { isAdmin } = useAuth();
  const { showToast } = useToast();

  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [districts, setDistricts] = useState([]);
  const [tehsils, setTehsils] = useState([]);

  const [q, setQ] = useState("");
  const [district, setDistrict] = useState("");
  const [tehsil, setTehsil] = useState("");
  const [verificationStatus, setVerificationStatus] = useState("");
  const [validationStatus, setValidationStatus] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [sortDir, setSortDir] = useState("desc");
  const [loading, setLoading] = useState(true);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const buildQueryString = useCallback(
    (targetPage = page) => {
      const params = new URLSearchParams();
      params.set("page", String(targetPage));
      params.set("per_page", "10");
      params.set("sort_by", sortBy);
      params.set("sort_dir", sortDir);
      if (q.trim()) params.set("q", q.trim());
      if (district) params.set("district", district);
      if (tehsil) params.set("tehsil", tehsil);
      if (verificationStatus) params.set("verification_status", verificationStatus);
      if (validationStatus) params.set("validation_status", validationStatus);
      return params.toString();
    },
    [page, sortBy, sortDir, q, district, tehsil, verificationStatus, validationStatus]
  );

  const fetchRecords = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest(`/records?${buildQueryString(page)}`);
      setRecords(res.records || []);
      setTotal(res.total || 0);
      setPages(Math.max(1, res.pages || 1));
      setDistricts(res.filters?.districts || []);
      setTehsils(res.filters?.tehsils || []);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [buildQueryString, page, showToast]);

  useEffect(() => {
    fetchRecords();
  }, [fetchRecords]);

  const toggleSort = (col) => {
    if (sortBy === col) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(col);
      setSortDir("asc");
    }
    setPage(1);
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await apiRequest(`/records/${deleteTarget.id}`, { method: "DELETE" });
      showToast(`Deleted Land Record #${deleteTarget.id}.`, "success");
      setDeleteTarget(null);
      fetchRecords();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setDeleting(false);
    }
  };

  const handleExport = async (type) => {
    try {
      const qs = buildQueryString(1);
      await downloadAuthenticatedBlob(
        `/records/export/${type}?${qs}`,
        type === "csv" ? "land_records_report.csv" : "land_records_official_report.pdf"
      );
      showToast(`Downloaded ${type.toUpperCase()} report.`, "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      {/* Search & Filters */}
      <div className="gov-card p-5">
        <div className="flex flex-col justify-between gap-4 border-b border-slate-100 pb-4 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-lg font-bold text-navy-900">Digitized Land Records Registry</h2>
            <p className="text-xs text-slate-500">
              Search by owner name, Khasra number, village, or registration number. Total matching records: {total}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button onClick={() => handleExport("csv")} className="gov-btn-secondary">
              <FileSpreadsheet className="h-4 w-4 text-emerald-700" />
              <span>Export CSV</span>
            </button>
            <button onClick={() => handleExport("pdf")} className="gov-btn-primary">
              <Download className="h-4 w-4" />
              <span>Export PDF</span>
            </button>
          </div>
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={q}
              onChange={(e) => {
                setQ(e.target.value);
                setPage(1);
              }}
              className="gov-input pl-9"
              placeholder="Search owner name, Khasra no., village, reg no..."
            />
          </div>

          <select
            value={district}
            onChange={(e) => {
              setDistrict(e.target.value);
              setPage(1);
            }}
            className="gov-input"
          >
            <option value="">All Districts</option>
            {districts.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>

          <select
            value={tehsil}
            onChange={(e) => {
              setTehsil(e.target.value);
              setPage(1);
            }}
            className="gov-input"
          >
            <option value="">All Tehsils</option>
            {tehsils.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>

          <select
            value={verificationStatus}
            onChange={(e) => {
              setVerificationStatus(e.target.value);
              setPage(1);
            }}
            className="gov-input"
          >
            <option value="">All Verification</option>
            <option value="approved">Approved</option>
            <option value="pending">Pending</option>
            <option value="rejected">Rejected</option>
          </select>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-slate-500">Validation Status:</span>
          {[
            { val: "", label: "Any" },
            { val: "valid", label: "Valid" },
            { val: "needs_review", label: "Needs Review" },
            { val: "error", label: "Error Detected" },
          ].map((item) => (
            <button
              key={item.val || "any"}
              onClick={() => {
                setValidationStatus(item.val);
                setPage(1);
              }}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                validationStatus === item.val
                  ? "bg-navy-800 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      <div className="gov-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                {[
                  { key: "id", label: "ID" },
                  { key: "owner_name", label: "Owner Name" },
                  { key: "khasra_number", label: "Khasra No." },
                  { key: "village_name", label: "Village / Tehsil" },
                  { key: "district", label: "District" },
                ].map((col) => (
                  <th key={col.key} className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() => toggleSort(col.key)}
                      className="inline-flex items-center gap-1 hover:text-navy-800"
                    >
                      <span>{col.label}</span>
                      <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </th>
                ))}
                <th className="px-4 py-3">Area</th>
                <th className="px-4 py-3">Validation</th>
                <th className="px-4 py-3">Verification</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={9} className="px-4 py-10 text-center text-slate-500">
                    Loading records...
                  </td>
                </tr>
              ) : records.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-4 py-10 text-center text-slate-500">
                    No land records match your search or filter criteria.
                  </td>
                </tr>
              ) : (
                records.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs text-slate-600">#{r.id}</td>
                    <td className="px-4 py-3">
                      <p className="font-semibold text-slate-900">{r.owner_name}</p>
                      <p className="text-xs text-slate-500">{r.document_registration_number}</p>
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-800">{r.khasra_number}</td>
                    <td className="px-4 py-3 text-slate-700">
                      <p>{r.village_name}</p>
                      <p className="text-xs text-slate-500">{r.tehsil}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{r.district}</td>
                    <td className="px-4 py-3 text-slate-700">{r.land_area}</td>
                    <td className="px-4 py-3">
                      <ValidationBadge status={r.validation_status} />
                    </td>
                    <td className="px-4 py-3">
                      <VerificationBadge status={r.verification_status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <Link
                          to={`/records/${r.id}`}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-navy-800 hover:bg-navy-50"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          <span>Details</span>
                        </Link>
                        {isAdmin && (
                          <button
                            type="button"
                            onClick={() => setDeleteTarget(r)}
                            className="rounded-lg border border-red-200 p-1.5 text-red-600 hover:bg-red-50"
                            title="Delete Record"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex items-center justify-between border-t border-slate-100 px-5 py-3 text-xs text-slate-600">
          <span>
            Page {page} of {pages} ({total} total records)
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="gov-btn-secondary px-2.5 py-1 text-xs"
            >
              <ChevronLeft className="h-4 w-4" />
              Prev
            </button>
            <button
              type="button"
              disabled={page >= pages}
              onClick={() => setPage((p) => p + 1)}
              className="gov-btn-secondary px-2.5 py-1 text-xs"
            >
              Next
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Land Record"
        message={
          deleteTarget
            ? `Are you sure you want to permanently delete Record #${deleteTarget.id} (${deleteTarget.owner_name}, Khasra ${deleteTarget.khasra_number})? This action cannot be undone.`
            : ""
        }
        confirmLabel="Delete Permanently"
        loading={deleting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
      />
    </div>
  );
}
