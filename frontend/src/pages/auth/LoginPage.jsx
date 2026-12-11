import { useCallback, useEffect, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import {
  Database,
  Eye,
  EyeOff,
  RefreshCw,
  Server,
  ShieldCheck,
  Store,
  User,
  UserCheck,
  UserPlus,
} from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import { getDashboardPathForRole, useAuth } from "../../context/AuthContext";
import { fetchApiHealth, fetchDatabaseHealth } from "../../services/healthService";
import { extractApiError } from "../../utils/formatters";

export default function LoginPage({ initialRole = "ADMIN" }) {
  const { user, isAuthenticated, signIn } = useAuth();
  const navigate = useNavigate();

  const [role, setRole] = useState(initialRole);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const [health, setHealth] = useState({
    loading: true,
    apiOk: false,
    dbOk: false,
    dbName: "",
  });

  useEffect(() => {
    setRole(initialRole);
  }, [initialRole]);

  const checkHealth = useCallback(async () => {
    setHealth((prev) => ({ ...prev, loading: true }));
    try {
      await fetchApiHealth();
      try {
        const dbData = await fetchDatabaseHealth();
        setHealth({
          loading: false,
          apiOk: true,
          dbOk: true,
          dbName: dbData?.database_name || "MySQL",
        });
      } catch {
        setHealth({ loading: false, apiOk: true, dbOk: false, dbName: "" });
      }
    } catch {
      setHealth({ loading: false, apiOk: false, dbOk: false, dbName: "" });
    }
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  if (isAuthenticated && user) {
    return <Navigate to={getDashboardPathForRole(user.role)} replace />;
  }

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (!email.trim() || !password) {
      setError("Please enter both email and password.");
      return;
    }

    setSubmitting(true);
    try {
      const profile = await signIn(role, {
        email: email.trim(),
        password,
      });
      navigate(getDashboardPathForRole(profile.role), { replace: true });
    } catch (err) {
      setError(extractApiError(err, "Login failed. Please verify your credentials."));
    } finally {
      setSubmitting(false);
    }
  };

  const roleLabel =
    role === "ADMIN"
      ? "Administrator"
      : role === "MERCHANT"
      ? "Merchant"
      : "Citizen / User";

  return (
    <div className="flex min-h-screen flex-col justify-center bg-slate-100 px-4 py-10 sm:px-6 lg:px-8">
      <div className="mx-auto w-full max-w-md space-y-6">
        <div className="text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
            <Store className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-2xl font-bold tracking-tight text-slate-900">
            Ration Shop Transparency System
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Role-based Public Distribution Inventory &amp; Transparency Portal
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <div className="mb-6 grid grid-cols-3 gap-1.5 rounded-xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => {
                setRole("ADMIN");
                setError("");
              }}
              className={`flex items-center justify-center gap-1.5 rounded-lg px-2 py-2 text-xs font-semibold transition ${
                role === "ADMIN"
                  ? "bg-white text-brand-700 shadow-sm"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
              Admin
            </button>
            <button
              type="button"
              onClick={() => {
                setRole("MERCHANT");
                setError("");
              }}
              className={`flex items-center justify-center gap-1.5 rounded-lg px-2 py-2 text-xs font-semibold transition ${
                role === "MERCHANT"
                  ? "bg-white text-emerald-700 shadow-sm"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <UserCheck className="h-3.5 w-3.5 shrink-0" />
              Merchant
            </button>
            <button
              type="button"
              onClick={() => {
                setRole("USER");
                setError("");
              }}
              className={`flex items-center justify-center gap-1.5 rounded-lg px-2 py-2 text-xs font-semibold transition ${
                role === "USER"
                  ? "bg-white text-sky-700 shadow-sm"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <User className="h-3.5 w-3.5 shrink-0" />
              Citizen User
            </button>
          </div>

          <AlertBanner variant="error" message={error} className="mb-4" />

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="login-email"
                className="block text-xs font-semibold uppercase tracking-wide text-slate-700"
              >
                {roleLabel} Email
              </label>
              <input
                id="login-email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder={
                  role === "ADMIN"
                    ? "admin@ration.local"
                    : role === "MERCHANT"
                    ? "merchant@ration.local"
                    : "citizen@example.com"
                }
                className="mt-1.5 block w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              />
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="block text-xs font-semibold uppercase tracking-wide text-slate-700"
              >
                Password
              </label>
              <div className="relative mt-1.5">
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="block w-full rounded-lg border border-slate-300 px-3.5 py-2.5 pr-10 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute inset-y-0 right-0 flex items-center pr-3 text-slate-400 hover:text-slate-600"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-2 disabled:opacity-60"
            >
              {submitting ? "Signing In..." : `Sign In as ${roleLabel}`}
            </button>
          </form>

          <div className="mt-6 border-t border-slate-100 pt-5 text-center">
            <p className="text-xs text-slate-600">
              Public transparency access for ration beneficiaries &amp; citizens
            </p>
            <div className="mt-2.5 flex flex-wrap items-center justify-center gap-2">
              <Link
                to="/user/register"
                className="inline-flex items-center gap-1.5 rounded-lg border border-sky-200 bg-sky-50 px-3 py-1.5 text-xs font-semibold text-sky-800 transition hover:bg-sky-100"
              >
                <UserPlus className="h-3.5 w-3.5" />
                User Sign Up
              </Link>
              <Link
                to="/user/login"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50"
              >
                <User className="h-3.5 w-3.5" />
                Dedicated User Login
              </Link>
            </div>
          </div>
        </div>

        {/* Live System Status Bar */}
        <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-600 shadow-sm">
          <div className="flex flex-wrap items-center gap-3">
            <span className="inline-flex items-center gap-1.5">
              <Server className="h-3.5 w-3.5 text-slate-400" />
              API:{" "}
              <strong
                className={
                  health.apiOk ? "text-emerald-700" : "text-rose-600"
                }
              >
                {health.loading
                  ? "Checking..."
                  : health.apiOk
                  ? "Online"
                  : "Offline"}
              </strong>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Database className="h-3.5 w-3.5 text-slate-400" />
              MySQL:{" "}
              <strong
                className={health.dbOk ? "text-emerald-700" : "text-rose-600"}
              >
                {health.loading
                  ? "Checking..."
                  : health.dbOk
                  ? health.dbName
                  : "Unavailable"}
              </strong>
            </span>
          </div>
          <button
            type="button"
            onClick={checkHealth}
            disabled={health.loading}
            className="inline-flex items-center gap-1 rounded px-2 py-1 font-medium text-brand-600 hover:bg-brand-50 disabled:opacity-50"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${health.loading ? "animate-spin" : ""}`}
            />
            Refresh
          </button>
        </div>
      </div>
    </div>
  );
}
