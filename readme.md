# 💰 Personal Finance Dashboard 2.0

A professional-grade Flask application for tracking personal income, expenses, and monthly financial trends. Featuring role-based access control and real-time analytics.

## 🚀 Features
* **Dual-Date Engine**: Separation of "System Entry Date" and "Actual Transaction Date" for accurate accounting.
* **Role-Based Access**: 
    * `Admin`: Full control over users and transactions.
    * `Analyst`: View-only access to all data and reports.
    * `Viewer`: Restricted high-level dashboard view.
* **Interactive Analytics**: Dynamic Pie Charts and Monthly Surplus/Deficit tracking.
* **Responsive Design**: Built with Bootstrap 5 and customized CSS for a clean, professional "ERP" feel.

## 🛠️ Tech Stack
* **Backend**: Python (Flask)
* **Database**: SQLAlchemy (SQLite)
* **Frontend**: Jinja2 Templates, Bootstrap 5, Chart.js
* **Security**: Flask-Login, Bcrypt Password Hashing

## 📦 Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone <your-repo-link>
   cd finance-dashboard