# Library Management System (LMS)

A collaborative web-based Library Management System built with a Python/Flask backend, modular frontend views, automated `pytest` test suite, and GitHub Actions CI/CD workflows.

## Team Members
- **Eman Fatima** (Team Leader)
- **Amna Shafiq**
- **Fatima Farhan**
- **Laiba Shafi**

## Key Features
- **Empty-Database Startup:** Initializes new databases with zero default seed users or books while preserving user registration and keeping local SQLite database files untracked.
- **Authentication & Roles:** Supports account registration, sign-in/sign-out, and role-based access (`member` and `admin`).
- **Catalogue & Book Management:** Browse/search books and categories, and manage books/copies with administrator privileges.
- **Loans Workflow (`#/loans`):** View current user loans via the authenticated `GET /api/loans/mine` endpoint with empty-state handling when no loans exist.
- **Dashboard & Stats:** Displays library overview metrics and operational views.

## Branching & CI/CD Workflow
- `main`: Production/release branch (updated via Pull Requests from `development`, tagged with `v1.0.0`).
- `development`: Integration and staging branch (`LMS CI Pipeline` and `LMS CD Staging` workflows).
- Feature and bug-fix branches (`fix/*`, `feature/*`, `docs/*`) merge into `development` via Pull Requests.

## v1.0.2 Production Notes
- `main` is the production branch; `development` is the staging branch.
- Required production environment variables: `SECRET_KEY`, `FLASK_ENV=production`, `INITIAL_ADMIN_EMAIL`, and `INITIAL_ADMIN_PASSWORD`.

## Local Setup & Testing
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the local app:
   ```bash
   python run.py
   ```
   Open `http://127.0.0.1:5000` in your browser.
   To create an administrator on startup, configure `INITIAL_ADMIN_EMAIL` and
   `INITIAL_ADMIN_PASSWORD` before starting the app. In PowerShell:
   ```powershell
   $env:INITIAL_ADMIN_EMAIL = "admin@example.com"
   $env:INITIAL_ADMIN_PASSWORD = "change-this-for-local-testing"
   python run.py
   ```
   If the configured email already belongs to a non-administrator account,
   startup stops with an error; choose a different email.
3. Run the test suite:
   ```bash
   python -m pytest -v
   ```
