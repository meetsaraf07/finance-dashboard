from app import app, db
from models import Role, User

def initialize_database():
    with app.app_context():
        print("--- Starting Database Initialization ---")
        
        # 1. Create tables if they don't exist
        db.create_all()
        print("Tables verified/created.")

        # 2. Ensure essential Roles exist
        roles_to_create = ['Admin', 'Analyst', 'Viewer']
        for role_name in roles_to_create:
            existing_role = Role.query.filter_by(name=role_name).first()
            if not existing_role:
                new_role = Role(name=role_name)
                db.session.add(new_role)
                print(f"Role '{role_name}' created.")
        
        db.session.commit()

        # 3. Ensure Master Admin exists
        admin_role = Role.query.filter_by(name='Admin').first()
        
        # Check if an admin already exists to avoid duplicates
        admin_user = User.query.filter_by(username='admin').first()
        
        if not admin_user:
            new_admin = User(
                username='admin',
                role_id=admin_role.id,
                is_active=True
            )
            new_admin.set_password('admin123')
            db.session.add(new_admin)
            db.session.commit()
            print("Master Admin created (User: admin | Pass: admin123)")
        else:
            print("ℹMaster Admin already exists. Skipping creation.")

        print("--- Initialization Complete ---")

if __name__ == "__main__":
    initialize_database()