import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Store, User, UserPlus } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import { getDashboardPathForRole, useAuth } from "../../context/AuthContext";
import { extractApiError } from "../../utils/formatters";

export default function UserLoginPage() {
  const { user, isAuthenticated, signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const successNotice = location.state?.registeredMessage || "";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  if (isAuthenticated && user) {
    return <Navigate to={getDashboardPathForRole(user.role)} replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const profile = await signIn("USER", {
        email: email.trim(),
        password,
      });
      navigate(getDashboardPathForRole(profile.role), { replace: true });
    } catch (err) {
      setError(extractApiError(err, "Invalid email or password."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col justify-center bg-slate-100 px-4 py-10 sm:px-6 lg:px-8">
      <div className="mx-auto w-full max-w-md space-y-6">
        <div className="text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-sky-600 text-white shadow-sm">
            <User className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-2xl font-bold tracking-tight text-slate-900">
            Citizen / User Portal Login
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            View ration shop availability, commodity stock, pricing, and public
            distribution reports.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <AlertBanner
            variant="success"
            message={successNotice}
            className="mb-4"
          />
          <AlertBanner variant="error" message={error} className="mb-4" />

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="user-login-email"
                className="block text-xs font-semibold uppercase tracking-wide text-slate-700"
              >
                Email Address
              </label>
              <input
                id="user-login-email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="citizen@example.com"
                className="mt-1.5 block w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              />
            </div>

            <div>
              <label
                htmlFor="user-login-password"
                className="block text-xs font-semibold uppercase tracking-wide text-slate-700"
              >
                Password
              </label>
              <div className="relative mt-1.5">
                <input
                  id="user-login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="block w-full rounded-lg border border-slate-300 px-3.5 py-2.5 pr-10 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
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
              className="w-full rounded-lg bg-sky-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-sky-700 disabled:opacity-60"
            >
              {submitting ? "Signing In..." : "Sign In to User Portal"}
            </button>
          </form>

          <div className="mt-6 flex flex-col gap-2 border-t border-slate-100 pt-5 text-center text-xs">
            <p className="text-slate-600">
              New citizen user?{" "}
              <Link
                to="/user/register"
                className="inline-flex items-center gap-1 font-semibold text-sky-700 hover:underline"
              >
                <UserPlus className="h-3.5 w-3.5" />
                Create an account
              </Link>
            </p>
            <p className="text-slate-500">
              Staff login?{" "}
              <Link
                to="/login"
                className="inline-flex items-center gap-1 font-medium text-brand-600 hover:underline"
              >
                <Store className="h-3.5 w-3.5" />
                Go to Admin / Merchant Portal Login
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
