from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# ── Lab ───────────────────────────────────────────────────────────────────────

class LabCreate(BaseModel):
    title: str
    instructions: Optional[str] = None
    order_index: int = 0


class LabOut(BaseModel):
    id: int
    title: str
    instructions: Optional[str]
    starter_zip_url: Optional[str]
    solution_zip_url: Optional[str]
    order_index: int
    module_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Module ────────────────────────────────────────────────────────────────────

class ModuleCreate(BaseModel):
    title: str
    description: Optional[str] = None
    order_index: int = 0


class ModuleUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    order_index: Optional[int] = None


class ModuleOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    image_urls: List[str]
    order_index: int
    course_id: int
    labs: List[LabOut] = []
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Course ────────────────────────────────────────────────────────────────────

class CourseCreate(BaseModel):
    title: str
    description: Optional[str] = None


class CourseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    is_published: Optional[bool] = None


class CourseOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    thumbnail_url: Optional[str]
    is_published: bool
    faculty_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class CourseDetail(CourseOut):
    modules: List[ModuleOut] = []


# ── Enrollment ────────────────────────────────────────────────────────────────

class EnrollmentOut(BaseModel):
    id: int
    student_id: int
    course_id: int
    progress: dict
    enrolled_at: datetime

    model_config = {"from_attributes": True}