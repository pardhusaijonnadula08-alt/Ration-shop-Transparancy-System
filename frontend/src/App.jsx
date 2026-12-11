import { Navigate, Route, Routes } from "react-router-dom";

import DashboardLayout from "./components/layout/DashboardLayout";
import {
  AuthProvider,
  getDashboardPathForRole,
  useAuth,
} from "./context/AuthContext";
import AdminAssignmentsPage from "./pages/admin/AdminAssignmentsPage";
import AdminDashboardPage from "./pages/admin/AdminDashboardPage";
import AdminDistributionReportsPage from "./pages/admin/AdminDistributionReportsPage";
import AdminInventoryOverviewPage from "./pages/admin/AdminInventoryOverviewPage";
import AdminLowStockPage from "./pages/admin/AdminLowStockPage";
import AdminMerchantsPage from "./pages/admin/AdminMerchantsPage";
import AdminSecurityPage from "./pages/admin/AdminSecurityPage";
import AdminShopsPage from "./pages/admin/AdminShopsPage";
import AdminStockMovementsPage from "./pages/admin/AdminStockMovementsPage";
import AdminStockReceiptsPage from "./pages/admin/AdminStockReceiptsPage";
import LoginPage from "./pages/auth/LoginPage";
import UserLoginPage from "./pages/auth/UserLoginPage";
import UserSignupPage from "./pages/auth/UserSignupPage";
import MerchantCustomersPage from "./pages/merchant/MerchantCustomersPage";
import MerchantDashboardPage from "./pages/merchant/MerchantDashboardPage";
import MerchantDistributePage from "./pages/merchant/MerchantDistributePage";
import MerchantDistributionHistoryPage from "./pages/merchant/MerchantDistributionHistoryPage";
import MerchantInventoryPage from "./pages/merchant/MerchantInventoryPage";
import MerchantProfilePage from "./pages/merchant/MerchantProfilePage";
import MerchantShopsPage from "./pages/merchant/MerchantShopsPage";
import UserCommoditiesPage from "./pages/user/UserCommoditiesPage";
import UserDashboardPage from "./pages/user/UserDashboardPage";
import UserProfilePage from "./pages/user/UserProfilePage";
import UserShopDetailPage from "./pages/user/UserShopDetailPage";
import UserShopsPage from "./pages/user/UserShopsPage";
import ProtectedRoute from "./routes/ProtectedRoute";

function RootRedirect() {
  const { user, initializing, isAuthenticated } = useAuth();
  if (initializing) return null;
  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }
  return <Navigate to={getDashboardPathForRole(user.role)} replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/" element={<RootRedirect />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/user/login" element={<UserLoginPage />} />
        <Route path="/user/register" element={<UserSignupPage />} />

        {/* Admin Portal */}
        <Route element={<ProtectedRoute allowedRoles={["ADMIN"]} />}>
          <Route
            path="/admin"
            element={<DashboardLayout portalTitle="Administrator Portal" />}
          >
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<AdminDashboardPage />} />
            <Route path="merchants" element={<AdminMerchantsPage />} />
            <Route path="shops" element={<AdminShopsPage />} />
            <Route path="assignments" element={<AdminAssignmentsPage />} />
            <Route path="inventory" element={<AdminInventoryOverviewPage />} />
            <Route path="stock-receipts" element={<AdminStockReceiptsPage />} />
            <Route
              path="stock-movements"
              element={<AdminStockMovementsPage />}
            />
            <Route path="low-stock" element={<AdminLowStockPage />} />
            <Route path="reports" element={<AdminDistributionReportsPage />} />
            <Route path="security" element={<AdminSecurityPage />} />
          </Route>
        </Route>

        {/* Merchant Portal */}
        <Route element={<ProtectedRoute allowedRoles={["MERCHANT"]} />}>
          <Route
            path="/merchant"
            element={<DashboardLayout portalTitle="Merchant Portal" />}
          >
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<MerchantDashboardPage />} />
            <Route path="shops" element={<MerchantShopsPage />} />
            <Route path="inventory" element={<MerchantInventoryPage />} />
            <Route path="customers" element={<MerchantCustomersPage />} />
            <Route path="distribute" element={<MerchantDistributePage />} />
            <Route
              path="distributions"
              element={<MerchantDistributionHistoryPage />}
            />
            <Route path="profile" element={<MerchantProfilePage />} />
          </Route>
        </Route>

        {/* Citizen / User Portal */}
        <Route element={<ProtectedRoute allowedRoles={["USER"]} />}>
          <Route
            path="/user"
            element={<DashboardLayout portalTitle="Citizen User Portal" />}
          >
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<UserDashboardPage />} />
            <Route path="shops" element={<UserShopsPage />} />
            <Route path="shops/:shopId" element={<UserShopDetailPage />} />
            <Route path="commodities" element={<UserCommoditiesPage />} />
            <Route path="profile" element={<UserProfilePage />} />
          </Route>
        </Route>

        <Route path="*" element={<RootRedirect />} />
      </Routes>
    </AuthProvider>
  );
}
