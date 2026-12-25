# LMS Backend

A REST API for a learning management system with three roles: **admin**, **faculty** and **student**. Built with FastAPI and SQLAlchemy.

## Features

- **Authentication:** JWT login, with passwords hashed using bcrypt
- **Role-based access:** separate permissions for admins, faculty and students
- **Faculty approval:** new faculty accounts stay pending until an admin approves them
- **Courses:** faculty manage their own courses, modules and labs
- **Enrolment:** students can open a course only after enrolling, and only if it is published
- **File uploads:** thumbnails, module images and lab zip files, stored locally, on Cloudinary or on AWS S3

## How the data fits together

```mermaid
erDiagram
    USER ||--o{ COURSE : teaches
    USER ||--o{ ENROLLMENT : has
    COURSE ||--o{ ENROLLMENT : has
    COURSE ||--o{ MODULE : contains
    MODULE ||--o{ LAB : contains
```

## Main endpoints

| Method | Path | Who can use it |
|---|---|---|
| POST | `/auth/register`, `/auth/login` | Anyone |
| GET | `/courses` | Anyone (published courses) |
| POST | `/courses` | Approved faculty |
| POST | `/courses/{course_id}/modules` | The course's faculty |
| POST | `/modules/{module_id}/labs` | The course's faculty |
| POST | `/courses/{course_id}/enroll` | Students |
| GET | `/my-enrollments` | Students |
| GET | `/admin/faculty/pending` | Admin |
| PATCH | `/admin/faculty/{faculty_id}/status` | Admin |

The full list is in the interactive docs at `/docs` once the server is running.

## Run it locally

Use Python 3.10; some pinned packages do not install on the newest versions.

```bash
git clone https://github.com/ashilmathew/lms-backend.git
cd lms-backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
DATABASE_URL=sqlite:///./lms.db
SECRET_KEY=replace-with-a-long-random-string
ACCESS_TOKEN_EXPIRE_MINUTES=60
STORAGE_BACKEND=local
```

Create the admin account (it asks for an email and password), then start the server:

```bash
python run_once.py
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs to try the API.

## Project structure

```
app/
  core/       settings, database, security
  models/     SQLAlchemy models
  schemas/    Pydantic schemas
  routers/    auth, admin and course endpoints
  services/   file storage
run_once.py   creates the first admin account
```
