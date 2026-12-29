# E-Learning Management System

A student-facing BCA project built with Python Flask, MySQL, HTML, CSS, JavaScript and Jinja2 templates. It contains five courses and 50 starter lessons. Lessons are text-based; video is not required.

## Features

- Student registration and login with Werkzeug password hashing
- Student dashboard
- Browse courses and view course details
- Enroll in courses (duplicate enrollment is prevented)
- Open course lessons after enrollment
- Mark lessons as completed
- View course-wise learning progress
- MySQL relational database with foreign keys and uniqueness constraints
- Environment-based database credentials (no password stored in source code)

## Requirements

- Python 3.10 or later
- MySQL Server 8.x (or compatible MySQL version)
- MySQL Workbench (recommended for running the SQL files)

## Setup on Windows

1. Extract the ZIP to a normal folder, for example `C:\BCA\e-learning-management-system-full`.
2. Start MySQL Server.
3. Open MySQL Workbench, connect to your local server, open `schema.sql`, and execute the complete script.
4. In the same Workbench connection, open and execute `seed_data.sql`. This inserts the five subjects and 50 lessons. The scripts can be run again safely for the starter records.
5. In the project folder, copy `.env.example` and rename the copy to `.env`.
6. Edit `.env`: set `DB_USER`, `DB_PASSWORD`, and, if needed, `DB_HOST`/`DB_PORT`. Replace `SECRET_KEY` with a long random value. Do not share or upload `.env`.
7. Open PowerShell or Command Prompt in the project folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

If PowerShell blocks activation, use Command Prompt and run `.venv\\Scripts\\activate.bat`, or run `run_windows.bat`.

8. Open `http://127.0.0.1:5000/` in your browser and register a student account.

## Main pages

- `/` — home page
- `/register` — student registration
- `/login` — login
- `/dashboard` — dashboard
- `/courses` — available courses
- `/course/<course_id>` — course details and enrollment
- `/my-courses` — enrolled courses and progress
- `/course/<course_id>/lessons` — lessons in an enrolled course
- `/lesson/<lesson_id>` — lesson content and completion
- `/my-progress` — progress summary
- `/logout` — logout

## Included subjects

1. Java Programming
2. Data Structures
3. DBMS Management System
4. Web Development
5. Python Programming

Each subject has 10 starter lessons. Lesson descriptions are introductory starter content and can be expanded in MySQL as part of your project development.

## Troubleshooting

- `Access denied for user`: check `DB_USER` and `DB_PASSWORD` in `.env`.
- `Unknown database`: execute `schema.sql` first.
- `Table doesn't exist`: make sure the whole `schema.sql` ran successfully.
- `No courses shown`: execute `seed_data.sql` after creating the schema.
- `ModuleNotFoundError`: activate the virtual environment and run `pip install -r requirements.txt`.

## Validation status

The Python files and Jinja templates are syntax-checked. The SQL scripts are included for execution in your own MySQL installation. A live end-to-end test requires your local MySQL server and credentials, so verify registration, login, enrollment and lesson completion after setup.
