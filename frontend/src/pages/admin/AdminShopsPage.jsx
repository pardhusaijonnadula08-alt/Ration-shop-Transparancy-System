import { useCallback, useEffect, useState } from "react";
import { Pencil, Plus, Search } from "lucide-react";

import AlertBanner from "../../components/common/AlertBanner";
import DataTable from "../../components/common/DataTable";
import Modal from "../../components/common/Modal";
import { createShop, listShops, updateShop } from "../../services/adminService";
import { extractApiError } from "../../utils/formatters";

const EMPTY_FORM = {
  shop_name: "",
  shop_code: "",
  address: "",
  district: "",
  state: "",
  pincode: "",
  contact_number: "",
};

export default function AdminShopsPage() {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const limit = 10;

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [districtFilter, setDistrictFilter] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  const loadShops = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await listShops({
        search,
        district: districtFilter.trim(),
        skip,
        limit,
      });
      setRows(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(extractApiError(err, "Failed to load ration shops."));
    } finally {
      setLoading(false);
    }
  }, [search, districtFilter, skip]);

  useEffect(() => {
    loadShops();
  }, [loadShops]);

  const openCreateModal = () => {
    setEditing(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setModalOpen(true);
  };

  const openEditModal = (shop) => {
    setEditing(shop);
    setForm({
      shop_name: shop.shop_name || "",
      shop_code: shop.shop_code || "",
      address: shop.address || "",
      district: shop.district || "",
      state: shop.state || "",
      pincode: shop.pincode || "",
      contact_number: shop.contact_number || "",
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
        await updateShop(editing.id, form);
        setFeedback(`Updated ration shop "${form.shop_name}".`);
      } else {
        await createShop(form);
        setFeedback(`Registered ration shop "${form.shop_name}".`);
      }
      setModalOpen(false);
      await loadShops();
    } catch (err) {
      setFormError(extractApiError(err, "Failed to save ration shop."));
    } finally {
      setSaving(false);
    }
  };

  const columns = [
    {
      key: "shop_code",
      label: "Code",
      render: (s) => (
        <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-slate-800">
          {s.shop_code}
        </span>
      ),
    },
    {
      key: "shop_name",
      label: "Shop Name & Address",
      render: (s) => (
        <div>
          <p className="font-semibold text-slate-900">{s.shop_name}</p>
          <p className="text-xs text-slate-500">{s.address}</p>
        </div>
      ),
    },
    {
      key: "region",
      label: "District / State",
      render: (s) => (
        <div className="text-xs">
          <p className="font-medium text-slate-800">{s.district}</p>
          <p className="text-slate-500">
            {s.state} — {s.pincode}
          </p>
        </div>
      ),
    },
    { key: "contact_number", label: "Contact" },
    {
      key: "actions",
      label: "Actions",
      render: (s) => (
        <button
          type="button"
          onClick={() => openEditModal(s)}
          className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
        >
          <Pencil className="h-3 w-3" />
          Edit
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Ration Shop Management
          </h2>
          <p className="text-sm text-slate-600">
            Register Fair Price Shops with unique shop codes and regional
            details.
          </p>
        </div>
        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700"
        >
          <Plus className="h-4 w-4" />
          Register Ration Shop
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
            placeholder="Search by shop name, code, address, or district..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-brand-500 focus:outline-none"
          />
        </div>
        <input
          type="text"
          value={districtFilter}
          onChange={(e) => {
            setSkip(0);
            setDistrictFilter(e.target.value);
          }}
          placeholder="Filter by district..."
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none sm:w-44"
        />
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
        emptyTitle="No ration shops registered"
        emptyDescription="Register your first ration shop to assign merchants and track stock."
        pagination={{ skip, limit, total, onPageChange: setSkip }}
      />

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? "Edit Ration Shop" : "Register New Ration Shop"}
      >
        <AlertBanner variant="error" message={formError} className="mb-4" />
        <form onSubmit={handleSave} className="space-y-3.5">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Shop Name
              </label>
              <input
                type="text"
                required
                minLength={2}
                value={form.shop_name}
                onChange={(e) =>
                  setForm({ ...form, shop_name: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Shop Code (Unique)
              </label>
              <input
                type="text"
                required
                minLength={3}
                maxLength={50}
                value={form.shop_code}
                onChange={(e) =>
                  setForm({ ...form, shop_code: e.target.value.toUpperCase() })
                }
                placeholder="e.g., FPS_HYD_001"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm uppercase"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Street Address
            </label>
            <input
              type="text"
              required
              minLength={5}
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                District
              </label>
              <input
                type="text"
                required
                minLength={2}
                value={form.district}
                onChange={(e) => setForm({ ...form, district: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                State
              </label>
              <input
                type="text"
                required
                minLength={2}
                value={form.state}
                onChange={(e) => setForm({ ...form, state: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                PIN Code
              </label>
              <input
                type="text"
                required
                minLength={6}
                maxLength={10}
                value={form.pincode}
                onChange={(e) => setForm({ ...form, pincode: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Contact Number
            </label>
            <input
              type="text"
              required
              minLength={10}
              maxLength={15}
              value={form.contact_number}
              onChange={(e) =>
                setForm({ ...form, contact_number: e.target.value })
              }
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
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
              disabled={saving}
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
            >
              {saving ? "Saving..." : editing ? "Save Shop" : "Register Shop"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
