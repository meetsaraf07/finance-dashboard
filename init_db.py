from app import app
from models import db, Role

def seed_database():
    with app.app_context():
        # Create the database and tables
        db.create_all()
        
        # Check if roles already exist
        if not Role.query.first():
            admin = Role(name='Admin')
            analyst = Role(name='Analyst')
            viewer = Role(name='Viewer')
            
            db.session.add_all([admin, analyst, viewer])
            db.session.commit()
            print("Database initialized and roles seeded!")
        else:
            print("Database already exists.")

if __name__ == '__main__':
    seed_database()