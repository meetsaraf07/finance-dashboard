from flask import Flask, get_flashed_messages, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy import func
from models import db, User, Role, Transaction
from functools import wraps
from datetime import datetime, timedelta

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

# --- CUSTOM DECORATORS ---
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role.name != 'Admin':
            flash("Access Denied: Admin privileges required.")
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# --- AUTH ROUTES ---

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
        
        if user and user.check_password(password):
            if not user.is_active:
                flash("Account is deactivated. Contact Admin.")
                return redirect(url_for('login'))
            
            # SUCCESS: Clear any old messages before moving to dashboard
            get_flashed_messages() 
            login_user(user)
            flash(f"Welcome back, {username}!")
            return redirect(url_for('dashboard'))
        
        # FAILURE: Flash the error
        flash('Invalid username or password.')
        return redirect(url_for('login')) # This triggers the redirect to show the message
        
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- PROFILE MANAGEMENT ---

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        new_password = request.form.get('password')
        if new_password:
            current_user.set_password(new_password)
            db.session.commit()
            flash("Password updated successfully!")
    return render_template('profile.html', user=current_user)

# --- DASHBOARD & FILTERING ---

@app.route('/dashboard')
@login_required
def dashboard():
    # --- 1. Get Filter Parameters ---
    filter_type = request.args.get('type')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # --- 2. Build the Base Query (Affected by Date Range) ---
    tx_query = Transaction.query
    
    if start_date and end_date:
        try:
            s_dt = datetime.strptime(start_date, '%Y-%m-%d')
            e_dt = datetime.strptime(end_date, '%Y-%m-%d')
            # Use filter to restrict all subsequent calculations to this range
            tx_query = tx_query.filter(Transaction.date >= s_dt, Transaction.date <= e_dt)
        except ValueError:
            flash("Invalid date format.")

    # Get IDs of transactions in the current filtered range to use in sub-queries
    filtered_tx_ids = [t.id for t in tx_query.all()]

    # --- 3. Calculate Summary Totals (Global within the Date Range) ---
    income_val = db.session.query(func.sum(Transaction.amount))\
        .filter(Transaction.id.in_(filtered_tx_ids), Transaction.type == 'Income').scalar() or 0
    
    expense_val = db.session.query(func.sum(Transaction.amount))\
        .filter(Transaction.id.in_(filtered_tx_ids), Transaction.type == 'Expense').scalar() or 0

    # --- 4. Chart Data Logic ---
    if not filter_type:
        # ALL VIEW: Show Income vs Expense (2 pieces)
        chart_data = db.session.query(Transaction.type, func.sum(Transaction.amount))\
            .filter(Transaction.id.in_(filtered_tx_ids))\
            .group_by(Transaction.type).all()
        # Table remains filtered by date, but shows both types
        transactions = tx_query.order_by(Transaction.date.desc()).all()
    else:
        # FILTERED VIEW: Show Categories for the selected type (e.g., Food, Rent)
        chart_data = db.session.query(Transaction.category, func.sum(Transaction.amount))\
            .filter(Transaction.id.in_(filtered_tx_ids), Transaction.type == filter_type)\
            .group_by(Transaction.category).all()
        # Table shows only the selected type
        transactions = tx_query.filter_by(type=filter_type).order_by(Transaction.date.desc()).all()

    # --- 5. Monthly Trends (Expenses only) ---
    monthly_trends = db.session.query(
        func.strftime('%Y-%m', Transaction.date).label('month'),
        func.sum(Transaction.amount)
    ).filter(Transaction.id.in_(filtered_tx_ids), Transaction.type == 'Expense')\
     .group_by('month').order_by('month').all()

    return render_template('index.html', 
                           user=current_user, 
                           income=income_val, 
                           expense=expense_val, 
                           balance=income_val - expense_val,
                           transactions=transactions, 
                           chart_data=chart_data,
                           monthly_trends=monthly_trends)

# --- TRANSACTION CRUD (Admin Only) ---

@app.route('/add_transaction', methods=['POST'])
@login_required
@admin_required
def add_transaction():
    amount = request.form.get('amount')
    category = request.form.get('category')
    
    # Basic Validation to prevent empty refreshes
    if not amount or not category:
        flash("Please fill in all required fields.")
        return redirect(url_for('dashboard'))

    try:
        new_tx = Transaction(
            amount=float(amount),
            type=request.form.get('type'),
            category=category,
            description=request.form.get('description'),
            user_id=current_user.id
        )
        db.session.add(new_tx)
        db.session.commit()
        flash("Transaction recorded successfully!")
    except ValueError:
        db.session.rollback()
        flash("Invalid amount format. Please use numbers.")
    except Exception:
        db.session.rollback()
        flash("An error occurred while saving the record.")
        
    return redirect(url_for('dashboard'))

# FIX: Added the missing edit_transaction route to solve BuildError
@app.route('/edit_transaction/<int:id>', methods=['POST'])
@login_required
@admin_required
def edit_transaction(id):
    tx = Transaction.query.get_or_404(id)
    try:
        tx.amount = float(request.form.get('amount'))
        tx.type = request.form.get('type')
        tx.category = request.form.get('category')
        tx.description = request.form.get('description')
        
        db.session.commit()
        flash("Transaction updated successfully!")
    except Exception:
        db.session.rollback()
        flash("Error: Could not update record.")
        
    return redirect(url_for('dashboard'))

@app.route('/delete_transaction/<int:id>')
@login_required
@admin_required
def delete_transaction(id):
    tx = Transaction.query.get_or_404(id)
    db.session.delete(tx)
    db.session.commit()
    flash("Record deleted.")
    return redirect(url_for('dashboard'))

# --- USER MANAGEMENT ---

@app.route('/admin/users')
@login_required
@admin_required
def manage_users():
    users = User.query.all()
    roles = Role.query.all()
    return render_template('manage_users.html', users=users, roles=roles)

@app.route('/admin/add_user', methods=['POST'])
@login_required
@admin_required
def admin_add_user():
    username = request.form.get('username')
    password = request.form.get('password')
    role_id = request.form.get('role_id')
    
    if User.query.filter_by(username=username).first():
        flash("User already exists!")
    else:
        new_user = User(username=username, role_id=role_id)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        flash(f"User {username} created.")
    return redirect(url_for('manage_users'))

@app.route('/admin/update_user/<int:id>', methods=['POST'])
@login_required
@admin_required
def update_user(id):
    user_to_edit = User.query.get_or_404(id)
    if user_to_edit.id != current_user.id:
        user_to_edit.role_id = request.form.get('role_id')
        user_to_edit.is_active = request.form.get('is_active') == 'true'
        db.session.commit()
        flash("User updated.")
    else:
        flash("Cannot modify your own status.")
    return redirect(url_for('manage_users'))

if __name__ == '__main__':
    app.run(debug=True)