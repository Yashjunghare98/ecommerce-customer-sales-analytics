# ShopInsight — E-Commerce Customer & Sales Analytics Platform

**ShopInsight** is an end-to-end full-stack Business Intelligence and Data Analytics web application built on the **Brazilian E-Commerce Public Dataset by Olist** (~100,000 real commercial orders across 9 relational tables). It combines a Python ETL & data-quality pipeline, indexed PostgreSQL warehouse queries, a FastAPI analytics REST API with TTL caching, and an interactive React + Tailwind BI dashboard.

---

## Live Deployment & Demo Access

- **Live Web App (Vercel):** [https://ecommerce-customer-sales-analytics-wheat.vercel.app](https://ecommerce-customer-sales-analytics-wheat.vercel.app)
- **Backend REST API & Swagger Docs (Render):** [https://ecommerce-customer-sales-analytics.onrender.com/docs](https://ecommerce-customer-sales-analytics.onrender.com/docs)
- **Database Health Check:** [https://ecommerce-customer-sales-analytics.onrender.com/health](https://ecommerce-customer-sales-analytics.onrender.com/health)

> **Cold-Start Note:** The FastAPI backend and PostgreSQL database run on Render's free tier and spin down after 15 minutes of inactivity. If the app has been idle, the first login or data request may take ~45–50 seconds while the server wakes up.

### Demo Access
- **Standard User Role (`user`):** Click **Register** on the `/login` page to create an account in seconds—new registrations default to the `user` role with full access to all analytics views, filters, and CSV/Excel report exports.

---

---

## Key Verified Metrics & Business Findings

All numbers below are reconciled directly against PostgreSQL (`sql/analysis_queries.sql`) and verified via automated API assertions (`backend/verify_api.py`):

| Metric | Verified Value | Analytical Definition / Note |
| :--- | :--- | :--- |
| **Total Orders in Warehouse** | **99,441** | Complete Olist dataset (`Sep 2016 – Oct 2018`) |
| **Valid Revenue-Generating Orders** | **98,199** | Excludes `canceled` and `unavailable` statuses |
| **Total Gross Item Revenue** | **R$ 13,494,400.74** | `SUM(order_items.price)` on valid orders (freight excluded) |
| **Average Order Value (AOV)** | **R$ 137.42** | Across valid paid orders |
| **Returning Customer Rate** | **3.04%** | Deduplicated via `customer_unique_id` (96.96% single-purchase) |
| **Top Product Category** | **health_beauty** | **R$ 1,255,695.13** in valid item revenue |
| **Top Revenue State** | **São Paulo (SP)** | **R$ 5,163,867.22** (**~38.27%** of national revenue) |
| **Geolocation Coverage Caveat** | **278 missing records** | 278 customer order records (269 unique customers) lack zip coordinates |

### Actionable Data Insights
* **Retention Opportunity:** Because **96.96%** of buyers purchase only once, traditional RFM quintiles collapse; ShopInsight uses business-rule segmentation (`R$ 300` spend and `180-day` recency thresholds) to separate *High-Value At-Risk* buyers from *Loyal (3+ orders)* advocates.
* **Regional Concentration:** **São Paulo (SP)** drives ~38.27% of revenue with shorter delivery transit times than northern/northeastern states, highlighting logistics optimization opportunities outside the Southeast corridor.
* **Seasonality & Trend Integrity:** Months prior to `Jan 2017` and after `Aug 2018` are sparse/partial in the source dataset; trend charts and growth comparisons default to the **20 full usable months (`Jan 2017 – Aug 2018`)** and guard against misleading low-baseline percentage spikes.

---

---

## Screenshots

### Executive Dashboard
![Executive Dashboard](screenshots/01-executive-dashboard.png)

### Sales Analytics
![Sales Analytics](screenshots/02-sales-analytics.png)

### Customer Segmentation & Cohort Retention
![Customer Analytics](screenshots/03-customer-cohorts.png)

### Orders Explorer & Detail Drawer
![Orders Explorer](screenshots/04-orders-explorer.png)

### Admin Panel & Data Quality Diagnostics
![Admin Panel](screenshots/05-admin-panel.png)

## System Architecture

```text
+-----------------------+       +-------------------------+       +------------------------+
|   Olist Raw CSVs      | ----> |   Python ETL Pipeline   | ----> |   PostgreSQL 16+ DB    |
|  (9 Source Datasets)  |       |  (etl/run_etl.py + DQ)  |       | (9 Tables + Users +    |
+-----------------------+       +-------------------------+       |  Performance Indexes)  |
                                                                  +-----------+------------+
                                                                              |
                                                                      SQLAlchemy / SQL
                                                                              v
+-----------------------+       +-------------------------+       +------------------------+
|  React + Vite + TWv4  | <---> |   FastAPI REST API      | <---> |  In-Memory TTL Cache   |
|  Recharts BI Frontend |  JWT  |  (27 Verified Routes)   |       |  (< 15ms Warm Latency) |
+-----------------------+       +-------------------------+       +------------------------+
```

---

## Tech Stack

* **Data & Warehouse:** PostgreSQL, SQL (CTEs, window functions, `EXPLAIN ANALYZE` query tuning, targeted B-tree indexes), Python (`pandas`, `SQLAlchemy`, `psycopg2`).
* **Backend API:** FastAPI, Uvicorn, Pydantic, JWT Authentication (`python-jose`, `passlib`/`bcrypt`), `openpyxl` (`.xlsx` report generation).
* **Frontend BI Dashboard:** React, Vite, Tailwind CSS v4, Recharts, React Router, Axios, Lucide Icons.

---

## Features & Modules

1. **Executive Dashboard (`/`)** — Headline KPIs, full-month revenue trend (`Jan 2017 – Aug 2018`), top 10 categories, order status breakdown, and recent orders feed.
2. **Sales Analytics (`/sales`)** — Date-filtered revenue/orders/AOV with comparable previous-period growth guards, daily/weekly/monthly granularity switcher, payment method share, and category breakdown.
3. **Customer Analytics (`/customers`)** — Unique buyer KPIs (`customer_unique_id`), repeat order distribution, rule-based RFM customer segments, and 6-month cohort retention matrix.
4. **Product & Category Performance (`/products`)** — Category revenue and deduplicated review ratings (`1–5 ★`), top-selling SKUs, rating distribution, and low-performing products.
5. **Regional & Geographic Analytics (`/regions`)** — State-by-state revenue share, AOV, delivery duration, late delivery rate, top cities, and documented geolocation zip coverage gaps.
6. **Orders Explorer (`/orders`)** — Server-side paginated explorer across all **99,441** orders with status/state/date/search filters and slide-over line-item, payment, and review detail drawer.
7. **Reports & Data Export (`/reports`)** — Live preview and one-click **CSV** and styled **Excel (`.xlsx`)** downloads for Sales, Customer Segments, Product Categories, and Regional Performance.
8. **Admin Panel (`/admin`)** — Role-based (`admin` only) user/role management with self-lockout protection, live PostgreSQL table row counts, business rule summary, and ETL data quality report viewer.

---

## Project Structure

```text
ecommerce-customer-sales-analytics/
├── backend/
│   ├── app/
│   │   ├── core/           # Config, JWT security, TTL analytics cache
│   │   ├── database/       # SQLAlchemy engine & session management
│   │   ├── routes/         # auth, dashboard, sales, customers, products, regions, orders, reports, admin
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── services/       # Verified SQL analytics queries & CSV/XLSX exporters
│   │   └── main.py         # FastAPI application entrypoint
│   ├── requirements.txt
│   └── verify_api.py       # Automated 27-endpoint latency, metric & EXPLAIN ANALYZE audit
├── etl/
│   └── run_etl.py          # Olist CSV cleaning, schema loading & data quality report generator
├── frontend/
│   ├── src/
│   │   ├── components/     # Reusable KPI cards, charts containers, loading/error states
│   │   ├── context/        # JWT authentication state provider
│   │   ├── layouts/        # Responsive sidebar & header shell
│   │   ├── pages/          # Dashboard, Sales, Customers, Products, Regions, Orders, Reports, Admin, Login
│   │   └── services/       # Axios client with Bearer token interceptor
│   └── package.json
├── sql/
│   ├── schema.sql          # Relational DDL for all 9 Olist tables
│   ├── users.sql           # Application users & RBAC table
│   └── analysis_queries.sql# Standalone analytical SQL verification queries
└── docs/
    ├── data_exploration_report.txt
    ├── data_quality_report.json
    └── data_quality_report.txt
```

---

## Local Setup & Run Guide (Windows PowerShell)

### 1. Database & ETL Setup
1. Create a PostgreSQL database named `shopinsight` and run `sql/schema.sql` and `sql/users.sql`.
2. Download the [Olist Brazilian E-Commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) into `data/raw/`.
3. Activate the Python virtual environment and run the ETL loader:
```powershell
.\venv\Scripts\Activate.ps1
python etl\run_etl.py
```

### 2. Start Backend API (`http://127.0.0.1:8000`)
Configure `backend/.env` (`DATABASE_URL`, `JWT_SECRET`), then run:
```powershell
cd backend
..\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
Interactive Swagger API docs are available at `http://127.0.0.1:8000/docs`.

### 3. Start Frontend Dashboard (`http://localhost:5173`)
```powershell
cd frontend
npm install
npm run dev
```
*(Note: The very first account registered via `/login` is automatically assigned the `admin` role.)*

### 4. Run Automated Verification & Performance Audit
With the backend running, execute:
```powershell
cd backend
..\venv\Scripts\python.exe verify_api.py
```

---

## Author

**Yash Gajanan Junghare**  
B.Tech Computer Engineering — Government College of Engineering, Yavatmal  
GitHub: [@Yashjunghare98](https://github.com/Yashjunghare98)