import { useCallback, useEffect, useState } from "react";
import { Pencil, Plus, Search, UserCheck, UserX } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import ConfirmDialog from "../../components/common/ConfirmDialog";
import DataTable from "../../components/common/DataTable";
import EmptyState from "../../components/common/EmptyState";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import Modal from "../../components/common/Modal";
import StatusBadge from "../../components/common/StatusBadge";
import ShopSelectorBar from "../../components/merchant/ShopSelectorBar";
import { useMerchantShops } from "../../hooks/useMerchantShops";
import {
  createCustomer,
  listShopCustomers,
  updateCustomer,
} from "../../services/merchantService";
import { extractApiError } from "../../utils/formatters";

const EMPTY_FORM = {
  ration_card_number: "",
  card_type: "PHH",
  head_of_family: "",
  phone_number: "",
  address: "",
  family_members_count: "1",
};

export default function MerchantCustomersPage() {
  const {
    shops,
    selectedShop,
    selectedShopId,
    setSelectedShopId,
    loading: shopsLoading,
    error: shopsError,
  } = useMerchantShops();

  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 12;

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [cardType, setCardType] = useState("");
  const [activeFilter, setActiveFilter] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  const [confirmToggle, setConfirmToggle] = useState(null);
  const [toggling, setToggling] = useState(false);

  const loadCustomers = useCallback(async () => {
    if (!selectedShopId) return;
    setLoading(true);
    setError("");
    try {
      const res = await listShopCustomers(selectedShopId, {
        search,
        card_type: cardType,
        is_active: activeFilter,
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load shop customers."));
    } finally {
      setLoading(false);
    }
  }, [selectedShopId, search, cardType, activeFilter, skip]);

  useEffect(() => {
    loadCustomers();
  }, [loadCustomers]);

  const openCreateModal = () => {
    setEditing(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setModalOpen(true);
  };

  const openEditModal = (customer) => {
    setEditing(customer);
    setForm({
      ration_card_number: customer.ration_card_number || "",
      card_type: customer.card_type || "PHH",
      head_of_family: customer.head_of_family || "",
      phone_number: customer.phone_number || "",
      address: customer.address || "",
      family_members_count: String(customer.family_members_count || 1),
    });
    setFormError("");
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!selectedShopId) return;
    setFormError("");
    setSaving(true);
    const payload = {
      ration_card_number: form.ration_card_number,
      card_type: form.card_type,
      head_of_family: form.head_of_family,
      phone_number: form.phone_number,
      address: form.address,
      family_members_count: Number(form.family_members_count),
    };
    try {
      if (editing) {
        await updateCustomer(selectedShopId, editing.id, payload);
        setFeedback(`Updated customer "${form.head_of_family}".`);
      } else {
        await createCustomer(selectedShopId, payload);
        setFeedback(`Registered ration card "${form.ration_card_number}".`);
      }
      setModalOpen(false);
      await loadCustomers();
    } catch (err) {
      setFormError(extractApiError(err, "Failed to save customer."));
    } finally {
      setSaving(false);
    }
  };

  const handleToggleConfirm = async () => {
    if (!confirmToggle || !selectedShopId) return;
    setToggling(true);
    try {
      const nextActive = !confirmToggle.is_active;
      await updateCustomer(selectedShopId, confirmToggle.id, {
        is_active: nextActive,
      });
      setFeedback(
        `${nextActive ? "Activated" : "Deactivated"} customer "${confirmToggle.head_of_family}".`
      );
      setConfirmToggle(null);
      await loadCustomers();
    } catch (err) {
      setError(extractApiError(err, "Failed to update customer status."));
      setConfirmToggle(null);
    } finally {
      setToggling(false);
    }
  };

  if (shopsLoading) {
    return <LoadingSpinner label="Loading assigned shops..." />;
  }

  const columns = [
    {
      key: "ration_card_number",
      label: "Ration Card",
      render: (c) => (
        <div className="flex items-center gap-2">
          <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-slate-900">
            {c.ration_card_number}
          </span>
          <StatusBadge value={c.card_type} />
        </div>
      ),
    },
    {
      key: "head_of_family",
      label: "Head of Family",
      render: (c) => (
        <div>
          <p className="font-semibold text-slate-900">{c.head_of_family}</p>
          <p className="text-xs text-slate-500">
            {c.family_members_count} member(s)
          </p>
        </div>
      ),
    },
    { key: "phone_number", label: "Phone" },
    {
      key: "address",
      label: "Address",
      render: (c) => (
        <span className="line-clamp-2 max-w-xs text-xs text-slate-600">
          {c.address}
        </span>
      ),
    },
    {
      key: "is_active",
      label: "Status",
      render: (c) => (
        <StatusBadge
          value={c.is_active ? "ACTIVE" : "INACTIVE"}
          label={c.is_active ? "Active" : "Inactive"}
        />
      ),
    },
    {
      key: "actions",
      label: "Actions",
      render: (c) => (
        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => openEditModal(c)}
            className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <Pencil className="h-3 w-3" />
            Edit
          </button>
          <button
            type="button"
            onClick={() => setConfirmToggle(c)}
            className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-xs font-medium ${
              c.is_active
                ? "border-rose-200 bg-rose-50 text-rose-700 hover:bg-rose-100"
                : "border-emerald-200 bg-emerald-50 text-emerald-700 hover:bg-emerald-100"
            }`}
          >
            {c.is_active ? (
              <>
                <UserX className="h-3 w-3" /> Deactivate
              </>
            ) : (
              <>
                <UserCheck className="h-3 w-3" /> Activate
              </>
            )}
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Shop Customer Management
          </h2>
          <p className="text-sm text-slate-600">
            Register ration card holders and manage beneficiary eligibility
            within your assigned shop.
          </p>
        </div>
        {selectedShop ? (
          <button
            type="button"
            onClick={openCreateModal}
            className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700"
          >
            <Plus className="h-4 w-4" />
            Register Customer
          </button>
        ) : null}
      </div>

      <AlertBanner
        variant="success"
        message={feedback}
        onDismiss={() => setFeedback("")}
      />
      <AlertBanner
        variant="error"
        message={shopsError || error}
        onDismiss={() => setError("")}
      />

      {shops.length === 0 ? (
        <EmptyState
          title="No actively assigned shops"
          description="You need an active shop assignment to manage customers."
        />
      ) : (
        <>
          <ShopSelectorBar
            shops={shops}
            selectedShop={selectedShop}
            selectedShopId={selectedShopId}
            onSelectShop={(id) => {
              setSkip(0);
              setSelectedShopId(id);
            }}
          />

          <form
            onSubmit={(e) => {
              e.preventDefault();
              setSkip(0);
              setSearch(searchInput.trim());
            }}
            className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-4"
          >
            <div className="relative sm:col-span-2">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search ration card number or head of family..."
                className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm"
              />
            </div>
            <select
              value={cardType}
              onChange={(e) => {
                setSkip(0);
                setCardType(e.target.value);
              }}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">All Card Types</option>
              <option value="AAY">AAY</option>
              <option value="PHH">PHH</option>
              <option value="BPL">BPL</option>
              <option value="APL">APL</option>
            </select>
            <div className="flex gap-2">
              <select
                value={activeFilter}
                onChange={(e) => {
                  setSkip(0);
                  setActiveFilter(e.target.value);
                }}
                className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">All</option>
                <option value="true">Active</option>
                <option value="false">Inactive</option>
              </select>
              <button
                type="submit"
                className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
              >
                Go
              </button>
            </div>
          </form>

          <DataTable
            columns={columns}
            rows={rows}
            loading={loading}
            emptyTitle="No customers registered"
            emptyDescription="Register beneficiaries with valid ration card numbers for this shop."
            pagination={{ skip, limit, total, onPageChange: setSkip }}
          />
        </>
      )}

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? "Update Customer Details" : "Register New Customer"}
      >
        <AlertBanner variant="error" message={formError} className="mb-4" />
        <form onSubmit={handleSave} className="space-y-3.5">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Ration Card Number (Unique)
              </label>
              <input
                type="text"
                required
                minLength={4}
                maxLength={50}
                value={form.ration_card_number}
                onChange={(e) =>
                  setForm({
                    ...form,
                    ration_card_number: e.target.value.toUpperCase(),
                  })
                }
                placeholder="e.g., RC_2026_101"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm uppercase"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Card Type
              </label>
              <select
                value={form.card_type}
                onChange={(e) =>
                  setForm({ ...form, card_type: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="AAY">AAY (Antyodaya)</option>
                <option value="PHH">PHH (Priority Household)</option>
                <option value="BPL">BPL (Below Poverty Line)</option>
                <option value="APL">APL (Above Poverty Line)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Head of Family
            </label>
            <input
              type="text"
              required
              minLength={2}
              value={form.head_of_family}
              onChange={(e) =>
                setForm({ ...form, head_of_family: e.target.value })
              }
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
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
                Family Members Count
              </label>
              <input
                type="number"
                min={1}
                max={50}
                required
                value={form.family_members_count}
                onChange={(e) =>
                  setForm({ ...form, family_members_count: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Household Address
            </label>
            <textarea
              rows={2}
              required
              minLength={5}
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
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
                ? "Update Customer"
                : "Register Customer"}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(confirmToggle)}
        onClose={() => setConfirmToggle(null)}
        onConfirm={handleToggleConfirm}
        loading={toggling}
        variant={confirmToggle?.is_active ? "danger" : "primary"}
        title={
          confirmToggle?.is_active
            ? "Deactivate Beneficiary"
            : "Activate Beneficiary"
        }
        confirmLabel={
          confirmToggle?.is_active ? "Deactivate" : "Activate"
        }
        message={
          confirmToggle
            ? `Are you sure you want to ${
                confirmToggle.is_active ? "deactivate" : "activate"
              } "${confirmToggle.head_of_family}" (${confirmToggle.ration_card_number})?`
            : ""
        }
      />
    </div>
  );
}
