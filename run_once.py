"""Create the first admin account. Asks for an email and password."""
from getpass import getpass

import bcrypt

# Import ALL models first so SQLAlchemy can resolve relationships
from app.core.database import SessionLocal, engine, Base
from app.models.user import User, UserRole       # noqa: F401
from app.models.course import Course, Module, Lab, Enrollment  # noqa: F401

email = input("Admin email: ").strip()
password = getpass("Admin password (at least 8 characters): ")
if not email or not 8 <= len(password.encode("utf-8")) <= 72:
    raise SystemExit("Enter an email and a password of 8 to 72 characters.")

# Create tables if they don't exist
Base.metadata.create_all(bind=engine)

db = SessionLocal()
try:
    if db.query(User).filter(User.email == email).first():
        print("Admin already exists!")
    else:
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        db.add(User(
            email=email,
            full_name="Platform Admin",
            hashed_password=hashed,
            role=UserRole.admin,
            faculty_status=None,
        ))
        db.commit()
        print(f"Admin created: {email}")
finally:
    db.close()
