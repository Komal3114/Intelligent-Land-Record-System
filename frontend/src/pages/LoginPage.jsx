import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Lock, LogIn, Shield, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { GovLogo } from "../components/Layout";

export default function LoginPage() {
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!identifier.trim() || !password) {
      setError("Please enter your username/email and password.");
      return;
    }
    setSubmitting(true);
    try {
      const user = await login(identifier.trim(), password);
      showToast(`Welcome back, ${user.full_name}.`, "success");
      navigate("/dashboard");
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (u, p) => {
    setIdentifier(u);
    setPassword(p);
    setError("");
  };

  return (
    <div className="flex min-h-screen flex-col justify-center bg-gradient-to-br from-navy-900 via-navy-800 to-slate-900 px-4 py-10">
      <div className="mx-auto w-full max-w-md">
        <div className="mb-6 flex flex-col items-center text-center">
          <GovLogo compact />
          <h1 className="mt-4 text-xl font-bold text-white sm:text-2xl">
            Intelligent Land Record Digitalization &amp; Validation System
          </h1>
          <p className="mt-1 text-sm text-slate-300">Official Government Digital Land Registry Portal</p>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white p-7 shadow-2xl">
          <div className="mb-5 flex items-center gap-2 border-b border-slate-100 pb-4">
            <Shield className="h-5 w-5 text-navy-800" />
            <h2 className="text-lg font-semibold text-navy-900">Authorized Portal Sign In</h2>
          </div>

          {error && (
            <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                Username or Email
              </label>
              <div className="relative">
                <User className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  className="gov-input pl-9"
                  placeholder="Enter username or official email"
                  autoComplete="username"
                />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                Password
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="gov-input pl-9"
                  placeholder="Enter password"
                  autoComplete="current-password"
                />
              </div>
            </div>

            <button type="submit" disabled={submitting} className="gov-btn-primary w-full py-2.5">
              <LogIn className="h-4 w-4" />
              <span>{submitting ? "Authenticating..." : "Sign In to Portal"}</span>
            </button>
          </form>

          <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-3.5">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Demo Role Accounts</p>
            <div className="mt-2 grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => fillDemo("admin", "Admin@123")}
                className="rounded-lg border border-navy-200 bg-white px-2.5 py-1.5 text-left text-xs transition hover:border-navy-600 hover:bg-navy-50"
              >
                <span className="block font-semibold text-navy-900">Administrator</span>
                <span className="text-[11px] text-slate-500">admin / Admin@123</span>
              </button>
              <button
                type="button"
                onClick={() => fillDemo("operator", "Operator@123")}
                className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-left text-xs transition hover:border-navy-600 hover:bg-navy-50"
              >
                <span className="block font-semibold text-navy-900">Data Operator</span>
                <span className="text-[11px] text-slate-500">operator / Operator@123</span>
              </button>
            </div>
          </div>

          <p className="mt-5 text-center text-sm text-slate-600">
            New Data Entry Operator?{" "}
            <Link to="/register" className="font-semibold text-navy-800 hover:underline">
              Create an Account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
