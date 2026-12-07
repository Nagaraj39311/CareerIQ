import os

from sqlalchemy import select

from app.core.security import hash_password
from app.database import SessionLocal
from app.models.models import User


def ensure_admin() -> dict:
    email = os.getenv("ADMIN_EMAIL", "admin@careeriq.example.com").strip().lower()
    password = os.getenv("ADMIN_PASSWORD")
    name = os.getenv("ADMIN_NAME", "CareerIQ Admin").strip()
    if not password:
        return {"created": False, "reason": "Set ADMIN_PASSWORD before seeding"}

    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == email))
        if user:
            if user.role != "admin":
                user.role = "admin"
                db.commit()
                return {"created": False, "updated": True, "email": email}
            return {"created": False, "updated": False, "email": email}

        db.add(User(name=name, email=email, hashed_password=hash_password(password), role="admin", is_active=True))
        db.commit()
        return {"created": True, "email": email}
    finally:
        db.close()
