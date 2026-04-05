from flask import Flask, render_template
from models import db, Role, User, Transaction

app = Flask(__name__)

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