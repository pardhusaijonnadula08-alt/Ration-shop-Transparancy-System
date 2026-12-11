import { useEffect, useState } from "react";
import { KeyRound, Phone, User } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import StatusBadge from "../../components/common/StatusBadge";
import { changeUserPassword, getUserProfile } from "../../services/userService";
import { extractApiError, formatDate } from "../../utils/formatters";

export default function UserProfilePage() {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [profileError, setProfileError] = useState("");

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [saving, setSaving] = useState(false);
  const [pwError, setPwError] = useState("");
  const [pwSuccess, setPwSuccess] = useState("");

  useEffect(() => {
    getUserProfile()
      .then((res) => setProfile(res))
      .catch((err) =>
        setProfileError(extractApiError(err, "Unable to load user profile."))
      )
      .finally(() => setLoading(false));
  }, []);

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPwError("");
    setPwSuccess("");

    if (newPassword !== confirmPassword) {
      setPwError("New password and confirmation do not match.");
      return;
    }

    setSaving(true);
    try {
      const res = await changeUserPassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setPwSuccess(res.message || "User password updated successfully.");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err) {
      setPwError(extractApiError(err, "Password update failed."));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading user profile..." />;
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">
          My Citizen Account &amp; Security
        </h2>
        <p className="text-sm text-slate-600">
          Inspect your registered profile information and update your login
          password.
        </p>
      </div>

      <AlertBanner variant="error" message={profileError} />

      {profile ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-sky-50 p-3 text-sky-700">
                <User className="h-6 w-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  {profile.full_name}
                </h3>
                <p className="text-sm text-slate-600">{profile.email}</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <StatusBadge value={profile.role} />
              <StatusBadge
                value={profile.is_active ? "ACTIVE" : "INACTIVE"}
                label={profile.is_active ? "Active" : "Inactive"}
              />
            </div>
          </div>

          <dl className="mt-5 grid gap-4 border-t border-slate-100 pt-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-xs font-semibold uppercase text-slate-500">
                Phone Number
              </dt>
              <dd className="mt-1 flex items-center gap-1.5 font-medium text-slate-900">
                <Phone className="h-3.5 w-3.5 text-slate-400" />
                {profile.phone_number}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-semibold uppercase text-slate-500">
                Registered On
              </dt>
              <dd className="mt-1 font-medium text-slate-900">
                {formatDate(profile.created_at)}
              </dd>
            </div>
          </dl>
        </div>
      ) : null}

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <KeyRound className="h-5 w-5 text-brand-600" />
          <h3 className="text-base font-semibold text-slate-900">
            Change Password
          </h3>
        </div>

        <AlertBanner
          variant="success"
          message={pwSuccess}
          className="mb-4"
          onDismiss={() => setPwSuccess("")}
        />
        <AlertBanner
          variant="error"
          message={pwError}
          className="mb-4"
          onDismiss={() => setPwError("")}
        />

        <form onSubmit={handlePasswordChange} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Current Password
            </label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              New Password (min 8 chars, max 72 UTF-8 bytes)
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Confirm New Password
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={saving}
            className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold text-white hover:bg-sky-700 disabled:opacity-60"
          >
            {saving ? "Updating..." : "Change Password"}
          </button>
        </form>
      </div>
    </div>
  );
}
