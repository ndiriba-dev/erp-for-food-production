from app import app, db, bcrypt
from models import User, Customer, ProductPrice

def setup_database():
    with app.app_context():
        # 1. Reset the database (This deletes old data and creates new tables)
        db.drop_all()
        db.create_all()

        # 2. Create the Users
        users_to_create = [
            {"username": "admin", "password": "admin123", "role": "Admin"},
            {"username": "super", "password": "super123", "role": "Supervisor"},
            {"username": "driver", "password": "driver123", "role": "Driver"},
            {"username": "finance", "password": "finance123", "role": "Finance"}
        ]

        for user_data in users_to_create:
            hashed_pw = bcrypt.generate_password_hash(user_data["password"]).decode('utf-8')
            user = User(username=user_data["username"], password=hashed_pw, role=user_data["role"])
            db.session.add(user)

        # 3. Create a Sample Customer (so the Supervisor has someone to select)
        sample_customer = Customer(name="Bole Bakery", location="Bole, Addis Ababa", phone="0911000000")
        db.session.add(sample_customer)

        # 4. Save everything to the database
        db.session.commit()
        print("--- SETUP COMPLETE ---")
        print("Logins created:")
        print("Admin -> admin / admin123")
        print("Supervisor -> super / super123")
        print("Driver -> driver / driver123")
        print("Finance -> finance / finance123")

if __name__ == "__main__":
    setup_database()