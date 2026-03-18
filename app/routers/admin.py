from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.security import require_role
from app.models.user import User, UserRole, FacultyStatus
from app.schemas.user import UserOut, FacultyApprovalAction

router = APIRouter(prefix="/admin", tags=["Admin"])

_admin_only = require_role("admin")


@router.get("/faculty/pending", response_model=List[UserOut])
def list_pending_faculty(
    db: Session = Depends(get_db),
    _=Depends(_admin_only),
):
    """Return all faculty accounts awaiting approval."""
    return (
        db.query(User)
        .filter(User.role == UserRole.faculty, User.faculty_status == FacultyStatus.pending)
        .all()
    )


@router.get("/faculty", response_model=List[UserOut])
def list_all_faculty(
    db: Session = Depends(get_db),
    _=Depends(_admin_only),
):
    """Return all faculty accounts with any status."""
    return db.query(User).filter(User.role == UserRole.faculty).all()


@router.patch("/faculty/{faculty_id}/status", response_model=UserOut)
def update_faculty_status(
    faculty_id: int,
    payload: FacultyApprovalAction,
    db: Session = Depends(get_db),
    _=Depends(_admin_only),
):
    """Approve or reject a pending faculty account."""
    faculty = db.query(User).filter(
        User.id == faculty_id, User.role == UserRole.faculty
    ).first()
    if not faculty:
        raise HTTPException(status_code=404, detail="Faculty not found")

    faculty.faculty_status = (
        FacultyStatus.approved if payload.action == "approve" else FacultyStatus.rejected
    )
    db.commit()
    db.refresh(faculty)
    return faculty


@router.get("/users", response_model=List[UserOut])
def list_all_users(
    db: Session = Depends(get_db),
    _=Depends(_admin_only),
):
    return db.query(User).all()


@router.patch("/users/{user_id}/deactivate", response_model=UserOut)
def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    _=Depends(_admin_only),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    db.commit()
    db.refresh(user)
    return user
