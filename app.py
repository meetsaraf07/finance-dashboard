from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Role, Transaction
from werkzeug.security import check_password_hash
from datetime import datetime
from sqlalchemy import func
from functools import wraps

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # We check the role name associated with the user's role_id
        if current_user.role.name != 'Admin':
            flash("Access Denied: Admins only.")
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
    # If already logged in, go to dashboard, else login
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
            login_user(user)
            return redirect(url_for('dashboard'))
        
        flash('Invalid username or password')
    return render_template('login.html')



@app.route('/dashboard')
@login_required
def dashboard():
    # Efficiently calculate totals in the database, not in Python
    total_income = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == current_user.id, Transaction.type == 'Income'
    ).scalar() or 0
    
    total_expense = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == current_user.id, Transaction.type == 'Expense'
    ).scalar() or 0
    
    net_balance = total_income - total_expense

    # Table Logic: Explicitly fetch transactions for THIS user
    # We sort by date descending so the newest appear first
    transactions = Transaction.query.filter_by(user_id=current_user.id).order_by(Transaction.date.desc()).all()

    return render_template('index.html', 
                           user=current_user, 
                           income=total_income, 
                           expense=total_expense, 
                           balance=net_balance,
                           transactions=transactions)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))



@app.route('/add_transaction', methods=['POST'])
@login_required
def add_transaction():
    try:
        amount = request.form.get('amount')
        t_type = request.form.get('type')
        category = request.form.get('category')
        description = request.form.get('description')

        # Backend Validation: Never trust frontend input
        if not amount or float(amount) <= 0:
            flash("Invalid amount")
            return redirect(url_for('dashboard'))

        new_tx = Transaction(
            amount=float(amount),
            type=t_type,
            category=category,
            description=description,
            user_id=current_user.id  # CRITICAL: Must match logged in user
        )
        
        db.session.add(new_tx)
        db.session.commit() # Save to SQLite
        flash('Transaction added successfully!')
    except Exception as e:
        db.session.rollback() # Undo if something crashes
        flash(f'Error saving transaction: {str(e)}')
        
    return redirect(url_for('dashboard'))

@app.route('/delete_transaction/<int:id>')
@login_required
@admin_required
def delete_transaction(id):
    tx = Transaction.query.get_or_404(id)
    
    # Simple Access Control: Only the owner or an Admin can delete
    if tx.user_id != current_user.id:
        flash('Unauthorized action')
        return redirect(url_for('dashboard'))
        
    db.session.delete(tx)
    db.session.commit()
    flash('Transaction deleted')
    return redirect(url_for('dashboard'))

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
        flash("Username already exists!")
        return redirect(url_for('manage_users'))

    new_user = User(username=username, role_id=role_id)
    new_user.set_password(password) # Encrypts the credential
    
    db.session.add(new_user)
    db.session.commit()
    flash(f"User {username} created successfully.")
    return redirect(url_for('manage_users'))

@app.route('/admin/update_user/<int:id>', methods=['POST'])
@login_required
@admin_required
def update_user(id):
    user_to_edit = User.query.get_or_404(id)
    new_role_id = request.form.get('role_id')
    new_status = request.form.get('is_active') == 'true'

    # Prevent Admin from deactivating themselves
    if user_to_edit.id == current_user.id:
        flash("You cannot modify your own administrative status.")
        return redirect(url_for('manage_users'))

    user_to_edit.role_id = new_role_id
    user_to_edit.is_active = new_status
    db.session.commit()
    flash(f"User {user_to_edit.username} updated successfully.")
    return redirect(url_for('manage_users'))

if __name__ == '__main__':
    app.run(debug=True)