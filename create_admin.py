from getpass import getpass
from app import app
from extensions import db
from models.user import User

with app.app_context():
    username = input("Admin username: ").strip()

    if User.query.filter_by(username=username).first():
        print("Ye username pehle se hai!")
    else:
        password = getpass("Admin password: ")
        admin = User(username=username, role="admin")
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        print("Admin ban gaya!")