import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Resume, User, StudentProfile
from app.schemas.schemas import RegisterRequest, LoginRequest, TokenResponse
from app.core.security import hash_password, verify_password, create_access_token
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = logging.getLogger(__name__)


@router.post("/register", response_model=TokenResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == str(payload.email))):
        raise HTTPException(409, "Email is already registered")
    user = User(name=payload.name, email=str(payload.email), hashed_password=hash_password(payload.password), role="student")
    db.add(user)
    db.flush()
    db.add(StudentProfile(user_id=user.id))
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(str(user.id), user.role), role=user.role)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    try:
        user = db.scalar(select(User).where(User.email == str(payload.email)))
    except SQLAlchemyError as exc:
        logger.error("Login database lookup failed (%s)", type(exc).__name__)
        raise HTTPException(
            503, "Authentication service is temporarily unavailable"
        ) from exc
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(401, "Incorrect email or password")
    return TokenResponse(access_token=create_access_token(str(user.id), user.role), role=user.role)


@router.post("/logout")
def logout():
    return {"message": "Logged out. Remove the access token from the client."}


@router.delete("/account")
def delete_account(
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    upload_directory = (Path(__file__).resolve().parents[2] / "uploads").resolve()
    resume_paths = []
    for stored_path in db.scalars(
        select(Resume.file_path).where(Resume.user_id == current.id)
    ).all():
        path = Path(stored_path).resolve()
        if path.parent != upload_directory or not path.name.startswith(f"{current.id}_"):
            raise HTTPException(500, "A stored resume path is invalid; account deletion was stopped")
        resume_paths.append(path)

    user_id = current.id
    db.delete(current)
    db.commit()

    failed_cleanup = False
    for path in resume_paths:
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            logger.error(
                "Could not remove a resume file after deleting user %s (%s)",
                user_id,
                type(exc).__name__,
            )
            failed_cleanup = True
    if failed_cleanup:
        raise HTTPException(
            500,
            "Account data was deleted, but one or more stored resume files could not be removed",
        )
    return {"message": "Account and associated data deleted"}


@router.get("/me")
def me(current: User = Depends(get_current_user)):
    return {"id": current.id, "name": current.name, "email": current.email, "role": current.role}
