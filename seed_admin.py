from app import app
from models import db, User, Role

def create_admin():
    with app.app_context():
        # Get the Admin Role
        admin_role = Role.query.filter_by(name='Admin').first()
        
        # Check if admin already exists
        if not User.query.filter_by(username='admin').first():
            new_admin = User(
                username='admin',
                role_id=admin_role.id
            )
            new_admin.set_password('admin123') # In real life, use a better password!
            db.session.add(new_admin)
            db.session.commit()
            print("Admin user created: admin / admin123")
        else:
            print("Admin user already exists.")

if __name__ == '__main__':
    create_admin()