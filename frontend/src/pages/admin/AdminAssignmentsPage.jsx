import { useCallback, useEffect, useState } from "react";
import { Link2, Plus, Unlink } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import ConfirmDialog from "../../components/common/ConfirmDialog";
import DataTable from "../../components/common/DataTable";
import Modal from "../../components/common/Modal";
import StatusBadge from "../../components/common/StatusBadge";
import {
  createAssignment,
  deactivateAssignment,
  listAssignments,
  listMerchants,
  listShops,
} from "../../services/adminService";
import { extractApiError, formatDateTime } from "../../utils/formatters";

export default function AdminAssignmentsPage() {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 10;

  const [merchants, setMerchants] = useState([]);
  const [shops, setShops] = useState([]);

  const [filterMerchant, setFilterMerchant] = useState("");
  const [filterShop, setFilterShop] = useState("");
  const [filterStatus, setFilterStatus] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [merchantId, setMerchantId] = useState("");
  const [shopId, setShopId] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  const [confirmDeactivate, setConfirmDeactivate] = useState(null);
  const [deactivating, setDeactivating] = useState(false);

  const loadReferenceLists = useCallback(async () => {
    try {
      const [mRes, sRes] = await Promise.all([
        listMerchants({ limit: 100 }),
        listShops({ limit: 100 }),
      ]);
      setMerchants(mRes.items || []);
      setShops(sRes.items || []);
    } catch {
      // Handled gracefully when main table loads
    }
  }, []);

  const loadAssignments = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await listAssignments({
        merchant_id: filterMerchant,
        shop_id: filterShop,
        assignment_status: filterStatus,
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load merchant-shop assignments."));
    } finally {
      setLoading(false);
    }
  }, [filterMerchant, filterShop, filterStatus, skip]);

  useEffect(() => {
    loadReferenceLists();
  }, [loadReferenceLists]);

  useEffect(() => {
    loadAssignments();
  }, [loadAssignments]);

  const activeMerchants = merchants.filter(
    (m) => m.account_status === "ACTIVE"
  );

  const openModal = () => {
    setFormError("");
    setMerchantId(activeMerchants[0]?.id ? String(activeMerchants[0].id) : "");
    setShopId(shops[0]?.id ? String(shops[0].id) : "");
    setModalOpen(true);
  };

  const handleAssign = async (e) => {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    try {
      await createAssignment({
        merchant_id: Number(merchantId),
        shop_id: Number(shopId),
      });
      setFeedback("Active merchant-to-shop assignment created.");
      setModalOpen(false);
      await loadAssignments();
    } catch (err) {
      setFormError(extractApiError(err, "Could not create assignment."));
    } finally {
      setSaving(false);
    }
  };

  const handleConfirmDeactivate = async () => {
    if (!confirmDeactivate) return;
    setDeactivating(true);
    setError("");
    try {
      await deactivateAssignment(confirmDeactivate.id);
      setFeedback(
        `Deactivated assignment for ${confirmDeactivate.merchant_name} at ${confirmDeactivate.shop_name}.`
      );
      setConfirmDeactivate(null);
      await loadAssignments();
    } catch (err) {
      setError(extractApiError(err, "Failed to deactivate assignment."));
      setConfirmDeactivate(null);
    } finally {
      setDeactivating(false);
    }
  };

  const columns = [
    {
      key: "merchant",
      label: "Merchant",
      render: (a) => (
        <div>
          <p className="font-semibold text-slate-900">{a.merchant_name}</p>
          <p className="text-xs text-slate-500">{a.merchant_email}</p>
        </div>
      ),
    },
    {
      key: "merchant_status",
      label: "Merchant Status",
      render: (a) => <StatusBadge value={a.merchant_status} />,
    },
    {
      key: "shop",
      label: "Ration Shop",
      render: (a) => (
        <div>
          <p className="font-medium text-slate-900">{a.shop_name}</p>
          <p className="font-mono text-xs text-slate-500">{a.shop_code}</p>
        </div>
      ),
    },
    {
      key: "assignment_status",
      label: "Assignment",
      render: (a) => <StatusBadge value={a.assignment_status} />,
    },
    {
      key: "assigned_at",
      label: "Assigned At",
      render: (a) => (
        <span className="text-xs text-slate-500">
          {formatDateTime(a.assigned_at)}
        </span>
      ),
    },
    {
      key: "actions",
      label: "Actions",
      render: (a) =>
        a.assignment_status === "ACTIVE" ? (
          <button
            type="button"
            onClick={() => setConfirmDeactivate(a)}
            className="inline-flex items-center gap-1 rounded-md border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-100"
          >
            <Unlink className="h-3 w-3" />
            Deactivate
          </button>
        ) : (
          <span className="text-xs text-slate-400">Inactive</span>
        ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Merchant–Shop Assignments
          </h2>
          <p className="text-sm text-slate-600">
            Authorize active merchants to operate specific ration shops.
          </p>
        </div>
        <button
          type="button"
          onClick={openModal}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700"
        >
          <Plus className="h-4 w-4" />
          Assign Merchant
        </button>
      </div>

      <AlertBanner
        variant="success"
        message={feedback}
        onDismiss={() => setFeedback("")}
      />
      <AlertBanner variant="error" message={error} onDismiss={() => setError("")} />

      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-3">
        <select
          value={filterMerchant}
          onChange={(e) => {
            setSkip(0);
            setFilterMerchant(e.target.value);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Merchants</option>
          {merchants.map((m) => (
            <option key={m.id} value={m.id}>
              {m.full_name} ({m.account_status})
            </option>
          ))}
        </select>
        <select
          value={filterShop}
          onChange={(e) => {
            setSkip(0);
            setFilterShop(e.target.value);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Ration Shops</option>
          {shops.map((s) => (
            <option key={s.id} value={s.id}>
              {s.shop_name} ({s.shop_code})
            </option>
          ))}
        </select>
        <select
          value={filterStatus}
          onChange={(e) => {
            setSkip(0);
            setFilterStatus(e.target.value);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Assignment Statuses</option>
          <option value="ACTIVE">Active</option>
          <option value="INACTIVE">Inactive</option>
        </select>
      </div>

      <DataTable
        columns={columns}
        rows={rows}
        loading={loading}
        emptyTitle="No assignments found"
        emptyDescription="Assign an active merchant to a registered ration shop."
        pagination={{ skip, limit, total, onPageChange: setSkip }}
      />

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Assign Merchant to Ration Shop"
        subtitle="Only ACTIVE merchants can receive new shop assignments."
      >
        <AlertBanner variant="error" message={formError} className="mb-4" />
        <form onSubmit={handleAssign} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Active Merchant
            </label>
            <select
              required
              value={merchantId}
              onChange={(e) => setMerchantId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Select active merchant...</option>
              {activeMerchants.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.full_name} — {m.email}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Ration Shop
            </label>
            <select
              required
              value={shopId}
              onChange={(e) => setShopId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Select ration shop...</option>
              {shops.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.shop_name} ({s.shop_code})
                </option>
              ))}
            </select>
          </div>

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
              disabled={saving || !merchantId || !shopId}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
            >
              <Link2 className="h-4 w-4" />
              {saving ? "Assigning..." : "Create Assignment"}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(confirmDeactivate)}
        onClose={() => setConfirmDeactivate(null)}
        onConfirm={handleConfirmDeactivate}
        loading={deactivating}
        title="Deactivate Shop Assignment"
        confirmLabel="Deactivate Assignment"
        message={
          confirmDeactivate
            ? `Deactivate "${confirmDeactivate.merchant_name}" from "${confirmDeactivate.shop_name}"? The merchant will immediately lose operational access to this shop.`
            : ""
        }
      />
    </div>
  );
}
