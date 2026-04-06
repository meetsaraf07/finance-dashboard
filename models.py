from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class Role(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False) # Admin, Analyst, Viewer

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey('role.id'), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    role = db.relationship('Role', backref='users', lazy=True)
    transactions = db.relationship('Transaction', backref='author', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)
    type = db.Column(db.String(10), nullable=False) # 'Income' or 'Expense'
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(200))
    
    # 1. USER DATE: The date the transaction actually happened. 
    # Use db.Date instead of DateTime to avoid time-zone confusion in reports.
    txn_date = db.Column(db.Date, nullable=False, default=datetime.utcnow().date)
    
    # 2. SYSTEM DATE: When the record was physically added to the DB.
    # Useful for sorting transactions added on the same day.
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)