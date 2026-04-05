from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Role, Transaction
from werkzeug.security import check_password_hash
from datetime import datetime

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
    return render_template('index.html', user=current_user)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))



@app.route('/add_transaction', methods=['POST'])
@login_required
def add_transaction():
    amount = request.form.get('amount')
    t_type = request.form.get('type') # 'Income' or 'Expense'
    category = request.form.get('category')
    description = request.form.get('description')

    if not amount or not t_type or not category:
        flash('Please fill in all required fields')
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
    flash('Transaction added successfully!')
    return redirect(url_for('dashboard'))

@app.route('/delete_transaction/<int:id>')
@login_required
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

if __name__ == '__main__':
    app.run(debug=True)