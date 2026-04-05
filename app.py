from flask import Flask, render_template
from models import db, Role, User, Transaction
from flask_login import LoginManager, login_user, logout_user, login_required, current_user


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

if __name__ == '__main__':
    app.run(debug=True)