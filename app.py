from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Role, Transaction
from werkzeug.security import check_password_hash
from datetime import datetime
from sqlalchemy import func
from functools import wraps

# --- CUSTOM DECORATORS ---

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Added a safety check to ensure current_user.role exists
        if not current_user.is_authenticated or not current_user.role or current_user.role.name != 'Admin':
            flash("Access Denied: Administrative privileges required.")
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

app = Flask(__name__)

# 1. Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///finance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'dev-skill-check-2026'

# 2. Initialize Extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# 3. Routes

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        # Check if user exists, password is correct, and account is active
        if user and user.check_password(password):
            if not user.is_active:
                flash('This account has been deactivated. Please contact an Admin.')
                return redirect(url_for('login'))
            
            login_user(user)
            return redirect(url_for('dashboard'))
        
        flash('Invalid username or password')
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    # --- TIER 1: GLOBAL SUMMARY (All Roles) ---
    total_income = db.session.query(func.sum(Transaction.amount)).filter(Transaction.type == 'Income').scalar() or 0
    total_expense = db.session.query(func.sum(Transaction.amount)).filter(Transaction.type == 'Expense').scalar() or 0
    balance = total_income - total_expense

    transactions = []
    category_insights = []
    
    # Safety check for role name
    role_name = current_user.role.name if current_user.role else "Viewer"

    # --- TIER 2: RECENT ACTIVITY & TRENDS (Analyst & Admin Only) ---
    if role_name in ['Admin', 'Analyst']:
        # Fetch full transaction list globally
        transactions = Transaction.query.order_by(Transaction.date.desc()).all()
        
        # SQL Aggregation for Insights (Requirement #3)
        category_insights = db.session.query(
            Transaction.category, 
            func.sum(Transaction.amount).label('total')
        ).group_by(Transaction.category).all()

    return render_template('index.html', 
                           user=current_user, 
                           income=total_income, 
                           expense=total_expense, 
                           balance=balance,
                           transactions=transactions,
                           category_insights=category_insights)

@app.route('/add_transaction', methods=['POST'])
@login_required
def add_transaction():
    # BACKEND ENFORCEMENT: Only Admin can modify data
    if current_user.role.name != 'Admin':
        flash("Unauthorized: Your role does not permit data entry.")
        return redirect(url_for('dashboard'))
    
    try:
        amount = request.form.get('amount')
        t_type = request.form.get('type')
        category = request.form.get('category')
        description = request.form.get('description')

        if not amount or float(amount) <= 0:
            flash("Invalid amount. Please enter a positive number.")
            return redirect(url_for('dashboard'))

        new_tx = Transaction(
            amount=float(amount),
            type=t_type,
            category=category,
            description=description,
            user_id=current_user.id
        )
        
        db.session.add(new_tx)
        db.session.commit()
        flash('Transaction recorded successfully!')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}')
        
    return redirect(url_for('dashboard'))

@app.route('/delete_transaction/<int:id>')
@login_required
@admin_required # This already handles the role check
def delete_transaction(id):
    tx = Transaction.query.get_or_404(id)
    
    # Logic Fix: Admin should be able to delete ANY transaction in a global system
    # We removed the 'tx.user_id != current_user.id' restriction
    db.session.delete(tx)
    db.session.commit()
    flash('Transaction permanently removed.')
    return redirect(url_for('dashboard'))

# --- ADMIN USER MANAGEMENT ---

@app.route('/admin/users')
@login_required
@admin_required
def manage_users():
    all_users = User.query.all()
    all_roles = Role.query.all()
    return render_template('manage_users.html', users=all_users, roles=all_roles)

@app.route('/admin/add_user', methods=['POST'])
@login_required
@admin_required
def admin_add_user():
    username = request.form.get('username')
    password = request.form.get('password')
    role_id = request.form.get('role_id')

    if User.query.filter_by(username=username).first():
        flash("Error: Username already exists.")
        return redirect(url_for('manage_users'))

    new_user = User(username=username, role_id=role_id)
    new_user.set_password(password)
    
    db.session.add(new_user)
    db.session.commit()
    flash(f"User {username} added to the system.")
    return redirect(url_for('manage_users'))

@app.route('/admin/update_user/<int:id>', methods=['POST'])
@login_required
@admin_required
def update_user(id):
    user_to_edit = User.query.get_or_404(id)
    new_role_id = request.form.get('role_id')
    new_status = request.form.get('is_active') == 'true'

    if user_to_edit.id == current_user.id:
        flash("Security Alert: You cannot deactivate your own account.")
        return redirect(url_for('manage_users'))

    user_to_edit.role_id = new_role_id
    user_to_edit.is_active = new_status
    db.session.commit()
    flash(f"Permissions updated for {user_to_edit.username}.")
    return redirect(url_for('manage_users'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)