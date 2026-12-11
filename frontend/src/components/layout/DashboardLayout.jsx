import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeftRight,
  BarChart3,
  Boxes,
  ClipboardCheck,
  KeyRound,
  LayoutDashboard,
  Link2,
  LogOut,
  Menu,
  PackagePlus,
  Send,
  ShieldCheck,
  Store,
  User,
  UserCheck,
  Users,
  X,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";
import StatusBadge from "../common/StatusBadge";

const USER_NAV = [
  { to: "/user/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/user/shops", label: "Ration Shops", icon: Store },
  { to: "/user/commodities", label: "Commodity Availability", icon: Boxes },
  { to: "/user/profile", label: "Profile & Security", icon: User },
];

const ADMIN_NAV = [
  { to: "/admin/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/admin/merchants", label: "Merchants", icon: UserCheck },
  { to: "/admin/shops", label: "Ration Shops", icon: Store },
  { to: "/admin/assignments", label: "Assignments", icon: Link2 },
  { to: "/admin/inventory", label: "Inventory Overview", icon: Boxes },
  { to: "/admin/stock-receipts", label: "Stock Receipts", icon: PackagePlus },
  { to: "/admin/stock-movements", label: "Stock Ledger", icon: ArrowLeftRight },
  { to: "/admin/low-stock", label: "Low-Stock Alerts", icon: AlertTriangle },
  { to: "/admin/reports", label: "Distribution Reports", icon: BarChart3 },
  { to: "/admin/security", label: "Security & Password", icon: KeyRound },
];

const MERCHANT_NAV = [
  { to: "/merchant/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/merchant/shops", label: "Assigned Shops", icon: Store },
  { to: "/merchant/inventory", label: "Shop Inventory", icon: Boxes },
  { to: "/merchant/customers", label: "Customers", icon: Users },
  { to: "/merchant/distribute", label: "Distribute Ration", icon: Send },
  {
    to: "/merchant/distributions",
    label: "Distribution History",
    icon: ClipboardCheck,
  },
  { to: "/merchant/profile", label: "Profile & Security", icon: ShieldCheck },
];

export default function DashboardLayout({ portalTitle = "Portal" }) {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navItems =
    user?.role === "ADMIN"
      ? ADMIN_NAV
      : user?.role === "MERCHANT"
      ? MERCHANT_NAV
      : USER_NAV;

  const handleLogout = async () => {
    await signOut();
    navigate("/login", { replace: true });
  };

  const renderLinks = (onItemClick) => (
    <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
      {navItems.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onItemClick}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? "bg-brand-600 text-white shadow-sm"
                  : "text-slate-300 hover:bg-slate-800 hover:text-white"
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span className="truncate">{item.label}</span>
          </NavLink>
        );
      })}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col bg-slate-900 text-slate-100 lg:flex">
        <div className="flex items-center gap-2.5 border-b border-slate-800 px-5 py-4">
          <div className="rounded-lg bg-brand-600 p-2 text-white">
            <Store className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-white">
              Ration Transparency
            </p>
            <p className="truncate text-xs text-slate-400">{portalTitle}</p>
          </div>
        </div>
        {renderLinks()}
        <div className="border-t border-slate-800 p-4">
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700 bg-slate-800/70 px-3 py-2 text-xs font-medium text-slate-200 transition hover:bg-slate-800 hover:text-white"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/60"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative flex w-64 max-w-full flex-col bg-slate-900 text-slate-100 shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-800 px-4 py-4">
              <div className="flex items-center gap-2">
                <Store className="h-5 w-5 text-brand-500" />
                <span className="text-sm font-bold text-white">
                  Ration Transparency
                </span>
              </div>
              <button
                type="button"
                onClick={() => setSidebarOpen(false)}
                className="rounded p-1 text-slate-400 hover:text-white"
                aria-label="Close navigation menu"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderLinks(() => setSidebarOpen(false))}
            <div className="border-t border-slate-800 p-4">
              <button
                type="button"
                onClick={handleLogout}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-slate-800 px-3 py-2 text-xs font-medium text-white"
              >
                <LogOut className="h-4 w-4" />
                Sign Out
              </button>
            </div>
          </aside>
        </div>
      ) : null}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-slate-200 bg-white px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 lg:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-sm font-semibold text-slate-900 sm:text-base">
                {portalTitle}
              </h1>
              <p className="hidden text-xs text-slate-500 sm:block">
                Public Distribution Accountability &amp; Stock Control
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden text-right sm:block">
              <p className="text-xs font-semibold text-slate-900">
                {user?.full_name}
              </p>
              <p className="text-xs text-slate-500">{user?.email}</p>
            </div>
            <StatusBadge value={user?.role} />
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Logout</span>
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
