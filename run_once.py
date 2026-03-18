# Import ALL models first so SQLAlchemy can resolve relationships
from app.core.database import SessionLocal, engine, Base
from app.models.user import User, UserRole       # noqa: F401
from app.models.course import Course, Module, Lab, Enrollment  # noqa: F401
import bcrypt

# Create tables if they don't exist
Base.metadata.create_all(bind=engine)

db = SessionLocal()

existing = db.query(User).filter(User.email == "admin@lms.com").first()
if existing:
    print("Admin already exists!")
else:
    hashed = bcrypt.hashpw("admin123".encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    admin = User(
        email="admin@lms.com",
        full_name="Platform Admin",
        hashed_password=hashed,
        role=UserRole.admin,
        faculty_status=None,
    )
    db.add(admin)
    db.commit()
    print("Admin created!")
    print("  Email:    admin@lms.com")
    print("  Password: admin123")

db.close()