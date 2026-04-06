from flask import Flask, get_flashed_messages, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy import case, func
from models import db, User, Role, Transaction
from functools import wraps
from datetime import datetime, timedelta, date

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

# --- AUTH & PROFILE ROUTES (UNCHANGED) ---
@app.route('/')
def index():
    if current_user.is_authenticated: return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username, password = request.form.get('username'), request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            if not user.is_active:
                flash("Account deactivated.")
                return redirect(url_for('login'))
            get_flashed_messages() 
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.')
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
        pwd = request.form.get('password')
        conf_pwd = request.form.get('confirm_password')
        
        if pwd != conf_pwd:
            flash("Error: Passwords did not match.")
        else:
            current_user.set_password(pwd)
            db.session.commit()
            flash("Security updated: Password changed successfully.")
            
    return render_template('profile.html', user=current_user)

# --- DASHBOARD & FILTERING ---

@app.route('/dashboard')
@login_required
def dashboard():
    filter_type = request.args.get('type')
    quick_range = request.args.get('range')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    today = date.today()

    # --- BUG 2 FIX: Range Validation ---
    if start_date and end_date:
        if start_date > end_date:
            flash("Error: 'From' date cannot be after 'To' date.")
            start_date = end_date = None

    # --- Quick Filter Logic ---
    if quick_range == 'FY':
        start_year = today.year if today.month >= 4 else today.year - 1
        start_date, end_date = f"{start_year}-04-01", f"{start_year + 1}-03-31"
    elif quick_range == 'Q':
        curr_q = (today.month - 1) // 3 + 1
        s_month = (curr_q - 1) * 3 + 1
        start_date = today.replace(month=s_month, day=1).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')

    tx_query = Transaction.query
    
    if start_date and end_date:
        try:
            s_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
            e_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            # USE txn_date for business logic filtering
            tx_query = tx_query.filter(Transaction.txn_date >= s_dt, Transaction.txn_date <= e_dt)
        except ValueError: pass

    filtered_ids = [t.id for t in tx_query.all()]

    income_val = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.id.in_(filtered_ids), Transaction.type == 'Income').scalar() or 0
    expense_val = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.id.in_(filtered_ids), Transaction.type == 'Expense').scalar() or 0

    if not filter_type:
        chart_data = db.session.query(Transaction.type, func.sum(Transaction.amount)).filter(
            Transaction.id.in_(filtered_ids)).group_by(Transaction.type).all()
        # Sort by txn_date primarily, then system entry time
        transactions = tx_query.order_by(Transaction.txn_date.desc(), Transaction.created_at.desc()).all()
    else:
        chart_data = db.session.query(Transaction.category, func.sum(Transaction.amount)).filter(
            Transaction.id.in_(filtered_ids), Transaction.type == filter_type).group_by(Transaction.category).all()
        transactions = tx_query.filter_by(type=filter_type).order_by(Transaction.txn_date.desc()).all()

    report_data = db.session.query(
        func.strftime('%Y-%m', Transaction.txn_date).label('month'),
        func.sum(case((Transaction.type == 'Income', Transaction.amount), else_=0)).label('inc'),
        func.sum(case((Transaction.type == 'Expense', Transaction.amount), else_=0)).label('exp')
    ).filter(Transaction.id.in_(filtered_ids)).group_by('month').order_by('month').all()

    return render_template('index.html', 
                           user=current_user, 
                           income=income_val, 
                           expense=expense_val, 
                           balance=income_val - expense_val,
                           transactions=transactions, 
                           chart_data=chart_data,
                           report_data=report_data,
                           today_date=today.strftime('%Y-%m-%d')) 

# --- TRANSACTION CRUD ---

@app.route('/add_transaction', methods=['POST'])
@login_required
@admin_required
def add_transaction():
    amount = request.form.get('amount')
    category = request.form.get('category')
    date_str = request.form.get('txn_date')
    
    if not amount or not category or not date_str:
        flash("Missing required fields.")
        return redirect(request.referrer or url_for('dashboard'))

    try:
        selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        if selected_date > date.today():
            flash("Error: Future dates are not allowed.")
            return redirect(request.referrer or url_for('dashboard'))

        new_tx = Transaction(
            amount=float(amount),
            type=request.form.get('type'),
            category=category,
            description=request.form.get('description'),
            txn_date=selected_date,
            user_id=current_user.id
        )
        db.session.add(new_tx)
        db.session.commit()
        flash("Transaction recorded successfully!")
    except Exception as e:
        db.session.rollback()
        flash(f"Error: {str(e)}")
        
    # FIX: Redirect back to the page you were just on
    return redirect(request.referrer or url_for('dashboard'))

@app.route('/edit_transaction/<int:id>', methods=['POST'])
@login_required
@admin_required
def edit_transaction(id):
    tx = Transaction.query.get_or_404(id)
    date_str = request.form.get('txn_date')
    try:
        selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        if selected_date > date.today():
            flash("Error: Future dates are not allowed.")
            return redirect(request.referrer or url_for('dashboard'))

        tx.amount = float(request.form.get('amount'))
        tx.type = request.form.get('type')
        tx.category = request.form.get('category')
        tx.description = request.form.get('description')
        tx.txn_date = selected_date
        
        db.session.commit()
        flash("Record updated!")
    except Exception:
        db.session.rollback()
        flash("Update failed.")
    return redirect(request.referrer or url_for('dashboard'))

@app.route('/delete_transaction/<int:id>')
@login_required
@admin_required
def delete_transaction(id):
    tx = Transaction.query.get_or_404(id)
    db.session.delete(tx)
    db.session.commit()
    flash("Record deleted.")
    # FIX: Use request.referrer to stay on the Management page
    return redirect(request.referrer or url_for('dashboard'))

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

@app.route('/transactions')
@login_required
@admin_required
def manage_transactions():
    # Primary sort: When it was added to the system (Newest first)
    transactions = Transaction.query.order_by(Transaction.created_at.desc()).all()
    today_date = date.today().strftime('%Y-%m-%d')
    return render_template('transactions.html', 
                           transactions=transactions, 
                           today_date=today_date)

if __name__ == '__main__':
    app.run(debug=True)