from flask import Flask, render_template
from models import db, Role, User, Transaction
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask import request, redirect, url_resolve, flash
from werkzeug.security import check_password_hash

# ... existing code ...


app = Flask(__name__)


#login manager setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' # Where to redirect if not logged in

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Database Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///finance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'dev-skill-check-2026'

# Initialize the app with the extension
db.init_app(app)

@app.route('/')
def index():
    return "<h1>Finance Dashboard Backend is Running</h1>"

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
    # Only logged-in users reach here
    return render_template('index.html', user=current_user)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)