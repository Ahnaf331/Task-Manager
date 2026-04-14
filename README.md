# Task Manager

Task Manager is a REST API for managing projects and tasks, built with Django REST Framework.

## Tech Stack
- Python 3.12, Django 5
- Django REST Framework
- PostgreSQL
- Redis
- python-decouple

## Getting Started

1. Clone the repository: `git clone https://github.com/Ahnaf331/Task-Manager.git`
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate # Windows
   # source .venv/bin/activate # Linux/macOS
   ```
3. Install dependencies: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and configure your database settings.
5. Run migrations: `python manage.py migrate`
6. Start the server: `python manage.py runserver`

The API will be available at `http://localhost:8000`.

## API Endpoints Overview

All routes are prefixed with `/api/`.
- Auth: `/api/auth/register/`, `/api/auth/login/`, `/api/auth/refresh/`, `/api/auth/me/`
- Projects: `/api/projects/`
- Tasks: `/api/projects/{id}/tasks/`, `/api/tasks/{id}/assign/`
- Comments: `/api/tasks/{id}/comments/`

To test the application, run: 
```bash
python manage.py test apps.users apps.projects apps.tasks
```
