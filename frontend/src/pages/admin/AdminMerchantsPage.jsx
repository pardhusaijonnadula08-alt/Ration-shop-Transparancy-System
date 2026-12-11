import { useCallback, useEffect, useState } from "react";
import { Pencil, Plus, Search, ShieldAlert, UserCheck, UserX } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import ConfirmDialog from "../../components/common/ConfirmDialog";
import DataTable from "../../components/common/DataTable";
import Modal from "../../components/common/Modal";
import StatusBadge from "../../components/common/StatusBadge";
import {
  activateMerchant,
  createMerchant,
  deactivateMerchant,
  listMerchants,
  suspendMerchant,
  updateMerchant,
} from "../../services/adminService";
import { extractApiError, formatDate } from "../../utils/formatters";

const EMPTY_FORM = {
  full_name: "",
  email: "",
  phone_number: "",
  password: "",
  account_status: "ACTIVE",
};

export default function AdminMerchantsPage() {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 10;

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  const [confirmAction, setConfirmAction] = useState(null);
  const [statusLoading, setStatusLoading] = useState(false);

  const loadMerchants = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await listMerchants({
        search,
        account_status: statusFilter,
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Unable to fetch merchants."));
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, skip]);

  useEffect(() => {
    loadMerchants();
  }, [loadMerchants]);

  const openCreateModal = () => {
    setEditing(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setModalOpen(true);
  };

  const openEditModal = (merchant) => {
    setEditing(merchant);
    setForm({
      full_name: merchant.full_name || "",
      email: merchant.email || "",
      phone_number: merchant.phone_number || "",
      password: "",
      account_status: merchant.account_status || "ACTIVE",
    });
    setFormError("");
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    try {
      if (editing) {
        const payload = {
          full_name: form.full_name,
          email: form.email,
          phone_number: form.phone_number,
        };
        if (form.password.trim()) {
          payload.password = form.password;
        }
        await updateMerchant(editing.id, payload);
        setFeedback(`Updated merchant "${form.full_name}".`);
      } else {
        await createMerchant(form);
        setFeedback(`Created merchant "${form.full_name}".`);
      }
      setModalOpen(false);
      await loadMerchants();
    } catch (err) {
      setFormError(extractApiError(err, "Failed to save merchant."));
    } finally {
      setSaving(false);
    }
  };

  const handleStatusConfirm = async () => {
    if (!confirmAction) return;
    setStatusLoading(true);
    setError("");
    try {
      const { merchant, action } = confirmAction;
      if (action === "ACTIVATE") {
        await activateMerchant(merchant.id);
        setFeedback(`Activated merchant "${merchant.full_name}".`);
      } else if (action === "DEACTIVATE") {
        await deactivateMerchant(merchant.id);
        setFeedback(`Deactivated merchant "${merchant.full_name}".`);
      } else if (action === "SUSPEND") {
        await suspendMerchant(merchant.id);
        setFeedback(`Suspended merchant "${merchant.full_name}".`);
      }
      setConfirmAction(null);
      await loadMerchants();
    } catch (err) {
      setError(extractApiError(err, "Failed to update merchant status."));
      setConfirmAction(null);
    } finally {
      setStatusLoading(false);
    }
  };

  const columns = [
    {
      key: "full_name",
      label: "Merchant",
      render: (m) => (
        <div>
          <p className="font-semibold text-slate-900">{m.full_name}</p>
          <p className="text-xs text-slate-500">{m.email}</p>
        </div>
      ),
    },
    { key: "phone_number", label: "Phone" },
    {
      key: "account_status",
      label: "Status",
      render: (m) => <StatusBadge value={m.account_status} />,
    },
    {
      key: "created_at",
      label: "Created",
      render: (m) => (
        <span className="text-xs text-slate-500">{formatDate(m.created_at)}</span>
      ),
    },
    {
      key: "actions",
      label: "Actions",
      render: (m) => (
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => openEditModal(m)}
            className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <Pencil className="h-3 w-3" />
            Edit
          </button>
          {m.account_status !== "ACTIVE" ? (
            <button
              type="button"
              onClick={() =>
                setConfirmAction({ merchant: m, action: "ACTIVATE" })
              }
              className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2 py-1 text-xs font-medium text-emerald-700 hover:bg-emerald-100"
            >
              <UserCheck className="h-3 w-3" />
              Activate
            </button>
          ) : null}
          {m.account_status !== "INACTIVE" ? (
            <button
              type="button"
              onClick={() =>
                setConfirmAction({ merchant: m, action: "DEACTIVATE" })
              }
              className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <UserX className="h-3 w-3" />
              Deactivate
            </button>
          ) : null}
          {m.account_status !== "SUSPENDED" ? (
            <button
              type="button"
              onClick={() =>
                setConfirmAction({ merchant: m, action: "SUSPEND" })
              }
              className="inline-flex items-center gap-1 rounded-md border border-rose-200 bg-rose-50 px-2 py-1 text-xs font-medium text-rose-700 hover:bg-rose-100"
            >
              <ShieldAlert className="h-3 w-3" />
              Suspend
            </button>
          ) : null}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Merchant Management
          </h2>
          <p className="text-sm text-slate-600">
            Create merchant accounts, manage profile info, and control account
            status.
          </p>
        </div>
        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700"
        >
          <Plus className="h-4 w-4" />
          Add Merchant
        </button>
      </div>

      <AlertBanner
        variant="success"
        message={feedback}
        onDismiss={() => setFeedback("")}
      />
      <AlertBanner variant="error" message={error} onDismiss={() => setError("")} />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          setSkip(0);
          setSearch(searchInput.trim());
        }}
        className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center"
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search by merchant name, email, or phone..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-brand-500 focus:outline-none"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => {
            setSkip(0);
            setStatusFilter(e.target.value);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
        >
          <option value="">All Statuses</option>
          <option value="ACTIVE">Active</option>
          <option value="INACTIVE">Inactive</option>
          <option value="SUSPENDED">Suspended</option>
        </select>
        <button
          type="submit"
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
        >
          Search
        </button>
      </form>

      <DataTable
        columns={columns}
        rows={rows}
        loading={loading}
        emptyTitle="No merchants found"
        emptyDescription="Add a merchant account to begin assigning ration shops."
        pagination={{
          skip,
          limit,
          total,
          onPageChange: setSkip,
        }}
      />

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? "Edit Merchant Account" : "Create Merchant Account"}
        subtitle={
          editing
            ? "Update profile fields or optionally set a new password."
            : "Passwords must be 8+ characters and at most 72 bytes."
        }
      >
        <AlertBanner
          variant="error"
          message={formError}
          className="mb-4"
        />
        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Full Name
            </label>
            <input
              type="text"
              required
              minLength={2}
              maxLength={120}
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Email Address
            </label>
            <input
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Phone Number
            </label>
            <input
              type="text"
              required
              minLength={10}
              maxLength={15}
              value={form.phone_number}
              onChange={(e) =>
                setForm({ ...form, phone_number: e.target.value })
              }
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              {editing ? "Reset Password (Optional)" : "Initial Password"}
            </label>
            <input
              type="password"
              required={!editing}
              minLength={editing ? undefined : 8}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              placeholder={
                editing ? "Leave blank to keep existing password" : "Min 8 chars"
              }
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          {!editing ? (
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Initial Account Status
              </label>
              <select
                value={form.account_status}
                onChange={(e) =>
                  setForm({ ...form, account_status: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="ACTIVE">Active</option>
                <option value="INACTIVE">Inactive</option>
                <option value="SUSPENDED">Suspended</option>
              </select>
            </div>
          ) : null}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
            >
              {saving
                ? "Saving..."
                : editing
                ? "Save Changes"
                : "Create Merchant"}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(confirmAction)}
        onClose={() => setConfirmAction(null)}
        onConfirm={handleStatusConfirm}
        loading={statusLoading}
        variant={
          confirmAction?.action === "ACTIVATE" ? "primary" : "danger"
        }
        title={
          confirmAction
            ? `${confirmAction.action[0] + confirmAction.action.slice(1).toLowerCase()} Merchant Account`
            : "Confirm Action"
        }
        confirmLabel={
          confirmAction
            ? confirmAction.action[0] +
              confirmAction.action.slice(1).toLowerCase()
            : "Confirm"
        }
        message={
          confirmAction
            ? `Are you sure you want to ${confirmAction.action.toLowerCase()} "${confirmAction.merchant.full_name}"? Existing shop assignments remain unchanged and are managed separately.`
            : ""
        }
      />
    </div>
  );
}
