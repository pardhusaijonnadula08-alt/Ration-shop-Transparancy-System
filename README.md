# Ration Shop Transparency Management System

A full-stack web application for transparent ration shop administration, merchant operations, automated stock ledger tracking, customer management, and ration distribution oversight.

---

## Implemented Capabilities

### Backend (FastAPI + SQLAlchemy 2.0 + MySQL 8.0 + Alembic)
- **Authentication & RBAC:** Separate Admin (`/api/v1/auth/admin/login`), Merchant (`/api/v1/auth/merchant/login`), and Citizen User (`/api/v1/auth/user/register`, `/api/v1/auth/user/login`, `/api/v1/auth/user/logout`) JWT endpoints, bcrypt password hashing (`pwdlib[bcrypt]`), strict role guards (`get_current_admin`, `get_current_merchant`, `get_current_portal_user`), and self-service password change endpoints (`/auth/admin/change-password`, `/merchant/change-password`, `/user/change-password`).
- **Admin Management APIs:** Full CRUD & ownership-isolated management for Merchants (activate / deactivate / suspend lifecycle without altering assignments), Ration Shops (unique normalized shop codes), and Merchant–Shop Assignments.
- **Merchant Operational APIs:** Profile, active-only assigned shops (`/merchant/shops`), shop-scoped Commodity Inventory (manual daily stock overwrite blocked via `extra="forbid"`), Shop-Scoped Customers (unique ration cards, `AAY`/`PHH`/`NPHH`/`OTHER`, active status), and Atomic Ration Distribution (`SELECT ... FOR UPDATE` row locking, backend `Decimal` pricing snapshot, prevention of negative stock).
- **Automated Stock Management & Ledger:** Physical stock receipts (`/admin/shops/{shop_id}/inventory/{item_id}/receipts`), audited positive/negative adjustments (`/adjustments`), and chronological movement ledger (`inventory_stock_movements`) reconciling:
  `Available Stock = Opening Stock + Stock Received + Positive Adjustments - Distributed Stock - Negative Adjustments`
- **Admin Read-Only Oversight & Reporting:** Aggregated dashboard (`/admin/dashboard`), cross-shop inventory & low-stock monitoring, stock receipts & movement ledger history, shop-wise & date-wise distribution reports, and privacy-preserving customer statistics.
- **Citizen / User Read-Only Transparency APIs (`/api/v1/user/*`):** User profile, password change, transparency dashboard (`/user/dashboard`), active/registered ration shop directory (`/user/shops`, `/user/shops/{shop_id}`), ledger-calculated commodity availability & pricing (`/user/commodities`, `/user/shops/{shop_id}/inventory`), and anonymized public transparency & distribution reports (`/user/reports/transparency`).
- **Database Migrations:** Additive Alembic revisions `0001_create_core_tables`, `0002_merchant_ops_tables`, `0003_stock_ledger_tables`, and `0004_create_users_table`.

### Frontend (React 18 + Vite 5 + Tailwind CSS 3)
- **Unified & Citizen Auth:** Multi-role login (`/login`), dedicated User Login (`/user/login`) and User Sign Up (`/user/register`) with FastAPI & MySQL connectivity check, protected role routes (`ProtectedRoute`), and Axios JWT interceptors (`401` auto sign-out).
- **Administrator Portal (`/admin/*`):** Dashboard KPIs & charts, Merchants, Ration Shops, Assignments, Cross-Shop Inventory Overview (with Ledger Breakdown & Stock Adjustments), Stock Receipts, Stock Ledger History, Low-Stock Alerts (with quick receipt replenishment), Distribution & Customer Reports, and Password Security.
- **Merchant Portal (`/merchant/*`):** Assigned Shop selector & dashboard, Assigned Shops view, Shop Inventory & Ledger inspection (no manual stock overwrite), Customers CRUD, Ration Distribution workflow with live server-verified receipt confirmation, Distribution History, and Profile & Password Security.
- **Citizen / User Portal (`/user/*`):** Citizen Transparency Dashboard, Ration Shops Directory, Shop Details with ledger stock & anonymized distributions, Commodity Availability & Pricing search, Stock Transparency & Distribution Reports, and Profile & Password Security.

---

## Project Structure

```text
Ration Transperancy/
├── backend/
│   ├── alembic/                  # Migrations (0001, 0002, 0003)
│   ├── app/
│   │   ├── api/v1/               # Health, Auth, Admin & Merchant routers
│   │   ├── core/                 # Settings, security (JWT/bcrypt), RBAC dependencies
│   │   ├── db/                   # SQLAlchemy Base & MySQL session
│   │   ├── models/               # Admin, Merchant, RationShop, Assignment, Inventory, Customer, Distribution, StockLedger
│   │   ├── schemas/              # Strict Pydantic validation schemas
│   │   └── services/             # Business logic & transactional row-locking services
│   ├── scripts/                  # Dev admin bootstrap (create_dev_admin.py)
│   ├── tests/                    # Automated unit, MySQL integration & E2E tests
│   ├── .env.example
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/           # Common UI, charts, tables, modals & DashboardLayout
│   │   ├── context/              # AuthContext (JWT session lifecycle)
│   │   ├── hooks/                # useMerchantShops active shop selector
│   │   ├── pages/                # Auth, Admin Portal & Merchant Portal pages
│   │   ├── routes/               # ProtectedRoute role guards
│   │   ├── services/             # apiClient, authService, adminService, merchantService, healthService
│   │   └── utils/                # Formatting & API error parsing helpers
│   ├── .env.example
│   └── package.json
├── database/
│   └── init.sql                  # Creates ration_shop_db (utf8mb4)
└── README.md
```

---

## Setup & Running Instructions

### Prerequisites
1. **Python 3.12+**
2. **MySQL Server 8.0** (running locally on `localhost:3306`)
3. **Node.js LTS (v18/v20/v22)** and `npm` (required to install packages and run/build the React frontend)

### 1. Database Setup (MySQL 8.0)
```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database\init.sql
```

### 2. Backend Setup & Run
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit backend\.env with DB_USER, DB_PASSWORD, and strong JWT_SECRET_KEY
```

Apply migrations and start the backend (use `python -m` on Windows if `.venv\Scripts\*.exe` shims are restricted):
```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.create_dev_admin
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Run the backend automated test suite:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### 3. Frontend Setup & Run
```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

For a production frontend build:
```powershell
npm run build
```

Open `http://localhost:5173` in your browser while the FastAPI backend runs on `http://127.0.0.1:8000`.
