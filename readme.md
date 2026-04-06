# 💰 Finance Engine 

**A high-fidelity Personal Finance Management (PFM) system built with Flask.**


Finance Engine is designed for precision and auditability. It moves beyond simple expense tracking by implementing **dual-date audit trails** and a strict **Role-Based Access Control (RBAC)** engine to simulate real-world accounting environments.

-----

## 🌟 Key Highlights

### 🛡️ Secure RBAC System

The application logic is gated by three distinct user tiers:

  * **Admin**: Total control over users and financial data.
  * **Analyst**: Full read access to ledgers and deep-dive reporting.
  * **Viewer**: High-level "read-only" dashboard access (Charts & Summaries).

### 📑 Audit-Ready Ledger

Unlike basic trackers, every entry features **Dual-Date Tracking**:

1.  **Transaction Date**: When the money actually moved (Accounting).
2.  **System Date**: When the record was created (Audit/Forensics).

### 📊 Modern UI/UX

  * **Infinite Data Density**: "Invisible" scroll systems and sticky headers ensure the ledger remains usable even with thousands of rows.
  * **Dynamic Visuals**: Real-time Expense Breakdown powered by **Chart.js**.

-----

## 📂 System Architecture

### 1\. Analytics Hub (`/dashboard`)

  * **KPI Summary**: Instant calculation of Income, Expenses, and Net Balance.
  * **Visual Reports**: Category-wise spending distribution via dynamic pie charts.
  * **Monthly Performance**: A fiscal year table with auto-generated "Surplus/Deficit" status badges.

### 2\. Transaction Engine (`/manage_transactions`)

  * **Rapid Entry**: Form optimized for speed with radio-toggle logic.
  * **Inline Operations**: Edit or delete records via Bootstrap Modals to maintain workflow state without full-page reloads.

### 3\. Admin & Security

  * **User Hub**: Manage permissions, toggle account status, and audit user roles.
  * **Security Profile**: Encrypted password management with 2-step validation.

-----

## 🛠️ Technical Stack & API

| Component | Technology |
| :--- | :--- |
| **Backend** | Python / Flask |
| **Database** | SQLite (SQLAlchemy ORM) |
| **Security** | Bcrypt Hashing / Session-based Auth |
| **Frontend** | Jinja2 / Bootstrap 5 / Chart.js |

### Core Endpoints

| Route | Method | Access | Function |
| :--- | :--- | :--- | :--- |
| `/dashboard` | `GET` | All | High-level analytics and charts |
| `/manage_transactions` | `GET` | Admin | Full ledger management |
| `/add_transaction` | `POST` | Admin | Create financial record |
| `/manage_users` | `GET` | Admin | User status and RBAC management |

-----

## 🚀 Installation & Setup

1.  **Clone the Repository**

    ```bash
    git clone https://github.com/your-username/finance-engine-v2.git
    cd finance-engine-v2
    ```

2.  **Initialize Virtual Environment**

    ```bash
    python -m venv venv
    # Windows
    source venv/Scripts/activate
    # Mac/Linux
    source venv/bin/activate
    ```

3.  **Install Dependencies**

    ```bash
    pip install -r requirements.txt
    ```

4.  **Database Bootstrapping**

    ```bash
    python seed_admin.py  # Creates tables and default Admin account {user:admin , pass:admin123}
    python app.py      # Starts server at http://127.0.0.1:5000
    ```

-----

## 🔒 Security Policy

  * **Password Hashing**: Utilizes `flask-bcrypt` for industry-standard salting/hashing.
  * **Template Shielding**: Logic-level checks within Jinja2 templates prevent the rendering of UI elements (like "Delete" buttons) for unauthorized roles.

-----

*Developed for financial precision and modern web standards.*