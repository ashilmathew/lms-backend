from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.security import get_current_user, require_approved_faculty, require_role
from app.models.course import Course, Module, Lab, Enrollment
from app.models.user import User
from app.schemas.course import (
    CourseCreate, CourseUpdate, CourseOut, CourseDetail,
    ModuleCreate, ModuleUpdate, ModuleOut,
    LabCreate, LabOut,
    EnrollmentOut,
)
from app.services.storage import save_file, ALLOWED_IMAGE_TYPES, ALLOWED_ZIP_TYPES

router = APIRouter(tags=["Courses"])


# ── Helper ────────────────────────────────────────────────────────────────────

def _get_course_or_404(course_id: int, db: Session) -> Course:
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


def _get_module_or_404(module_id: int, db: Session) -> Module:
    module = db.query(Module).filter(Module.id == module_id).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    return module


def _get_lab_or_404(lab_id: int, db: Session) -> Lab:
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise HTTPException(status_code=404, detail="Lab not found")
    return lab


def _assert_faculty_owns(course: Course, faculty: User):
    if course.faculty_id != faculty.id:
        raise HTTPException(status_code=403, detail="Not your course")


# ── Course endpoints ──────────────────────────────────────────────────────────

@router.post("/courses", response_model=CourseOut, status_code=201)
def create_course(
    payload: CourseCreate,
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    course = Course(**payload.model_dump(), faculty_id=faculty.id)
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.get("/courses", response_model=List[CourseOut])
def list_courses(db: Session = Depends(get_db)):
    """Public: list all published courses."""
    return db.query(Course).filter(Course.is_published == True).all()


@router.get("/courses/my", response_model=List[CourseOut])
def my_courses(
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    return db.query(Course).filter(Course.faculty_id == faculty.id).all()


@router.get("/courses/{course_id}", response_model=CourseDetail)
def get_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    course = _get_course_or_404(course_id, db)
    # Students can only see published courses they're enrolled in
    if current_user.role == "student":
        if not course.is_published:
            raise HTTPException(status_code=404, detail="Course not found")
        enrolled = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == course_id,
        ).first()
        if not enrolled:
            raise HTTPException(status_code=403, detail="Enroll in this course to access content")
    return course


@router.patch("/courses/{course_id}", response_model=CourseOut)
def update_course(
    course_id: int,
    payload: CourseUpdate,
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    course = _get_course_or_404(course_id, db)
    _assert_faculty_owns(course, faculty)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(course, field, value)
    db.commit()
    db.refresh(course)
    return course


@router.post("/courses/{course_id}/thumbnail")
async def upload_thumbnail(
    course_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    course = _get_course_or_404(course_id, db)
    _assert_faculty_owns(course, faculty)
    url = await save_file(file, subfolder="thumbnails", allowed_types=ALLOWED_IMAGE_TYPES)
    course.thumbnail_url = url
    db.commit()
    return {"thumbnail_url": url}


@router.delete("/courses/{course_id}", status_code=204)
def delete_course(
    course_id: int,
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    course = _get_course_or_404(course_id, db)
    _assert_faculty_owns(course, faculty)
    db.delete(course)
    db.commit()


# ── Module endpoints ──────────────────────────────────────────────────────────

@router.post("/courses/{course_id}/modules", response_model=ModuleOut, status_code=201)
def create_module(
    course_id: int,
    payload: ModuleCreate,
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    course = _get_course_or_404(course_id, db)
    _assert_faculty_owns(course, faculty)
    module = Module(**payload.model_dump(), course_id=course_id)
    db.add(module)
    db.commit()
    db.refresh(module)
    return module


@router.patch("/modules/{module_id}", response_model=ModuleOut)
def update_module(
    module_id: int,
    payload: ModuleUpdate,
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    module = _get_module_or_404(module_id, db)
    _assert_faculty_owns(module.course, faculty)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(module, field, value)
    db.commit()
    db.refresh(module)
    return module


@router.post("/modules/{module_id}/images")
async def upload_module_image(
    module_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    """Append an image to a module's image_urls list."""
    module = _get_module_or_404(module_id, db)
    _assert_faculty_owns(module.course, faculty)
    url = await save_file(file, subfolder="module-images", allowed_types=ALLOWED_IMAGE_TYPES)
    urls = list(module.image_urls or [])
    urls.append(url)
    module.image_urls = urls
    db.commit()
    return {"image_url": url, "all_images": module.image_urls}


@router.delete("/modules/{module_id}", status_code=204)
def delete_module(
    module_id: int,
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    module = _get_module_or_404(module_id, db)
    _assert_faculty_owns(module.course, faculty)
    db.delete(module)
    db.commit()


# ── Lab endpoints ─────────────────────────────────────────────────────────────

@router.post("/modules/{module_id}/labs", response_model=LabOut, status_code=201)
def create_lab(
    module_id: int,
    payload: LabCreate,
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    module = _get_module_or_404(module_id, db)
    _assert_faculty_owns(module.course, faculty)
    lab = Lab(**payload.model_dump(), module_id=module_id)
    db.add(lab)
    db.commit()
    db.refresh(lab)
    return lab


@router.post("/labs/{lab_id}/starter-zip")
async def upload_starter_zip(
    lab_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    lab = _get_lab_or_404(lab_id, db)
    _assert_faculty_owns(lab.module.course, faculty)
    url = await save_file(file, subfolder="starter-zips", allowed_types=ALLOWED_ZIP_TYPES)
    lab.starter_zip_url = url
    db.commit()
    return {"starter_zip_url": url}


@router.post("/labs/{lab_id}/solution-zip")
async def upload_solution_zip(
    lab_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    lab = _get_lab_or_404(lab_id, db)
    _assert_faculty_owns(lab.module.course, faculty)
    url = await save_file(file, subfolder="solution-zips", allowed_types=ALLOWED_ZIP_TYPES)
    lab.solution_zip_url = url
    db.commit()
    return {"solution_zip_url": url}


@router.delete("/labs/{lab_id}", status_code=204)
def delete_lab(
    lab_id: int,
    db: Session = Depends(get_db),
    faculty: User = Depends(require_approved_faculty),
):
    lab = _get_lab_or_404(lab_id, db)
    _assert_faculty_owns(lab.module.course, faculty)
    db.delete(lab)
    db.commit()


# ── Enrollment endpoints ──────────────────────────────────────────────────────

@router.post("/courses/{course_id}/enroll", response_model=EnrollmentOut, status_code=201)
def enroll(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    course = _get_course_or_404(course_id, db)
    if not course.is_published:
        raise HTTPException(status_code=404, detail="Course not found")
    already = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.course_id == course_id,
    ).first()
    if already:
        raise HTTPException(status_code=400, detail="Already enrolled")
    enrollment = Enrollment(student_id=current_user.id, course_id=course_id)
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.get("/my-enrollments", response_model=List[EnrollmentOut])
def my_enrollments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    return db.query(Enrollment).filter(Enrollment.student_id == current_user.id).all()
