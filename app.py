from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session
)
from werkzeug.security import (
    generate_password_hash, check_password_hash
)
from db import get_db_connection
import os
import traceback
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("Set SECRET_KEY in your local .env file before running the app.")


# ---------------- DATABASE HELPERS ----------------

def close_db(cursor=None, connection=None):
    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            pass

    if connection is not None:
        try:
            connection.close()
        except Exception:
            pass


def login_required():
    return "user_id" in session


# ---------------- HOME ----------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------- REGISTER ----------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                "SELECT id FROM users WHERE email = %s",
                (email,)
            )

            if cursor.fetchone():
                flash("This email is already registered.")
                return redirect(url_for("register"))

            password_hash = generate_password_hash(password)

            cursor.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
                """,
                (name, email, password_hash, "student")
            )

            connection.commit()
            flash("Registration successful! You can now log in.")
            return redirect(url_for("login"))

        except Exception:
            if connection is not None:
                try:
                    connection.rollback()
                except Exception:
                    pass

            print("REGISTRATION ERROR:")
            traceback.print_exc()
            flash("Registration failed. Check the terminal.")

        finally:
            close_db(cursor, connection)

    return render_template("register.html")


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter your email and password.")
            return redirect(url_for("login"))

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT id, name, email, password_hash, role
                FROM users
                WHERE email = %s
                LIMIT 1
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user is None:
                flash("Invalid email or password.")
                return redirect(url_for("login"))

            stored_hash = user.get("password_hash")

            if not stored_hash:
                flash("This account has no valid password.")
                return redirect(url_for("login"))

            try:
                password_is_valid = check_password_hash(
                    stored_hash, password
                )
            except (ValueError, TypeError):
                password_is_valid = False

            if not password_is_valid:
                flash("Invalid email or password.")
                return redirect(url_for("login"))

            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_role"] = user["role"]

            flash("Login successful!")
            return redirect(url_for("dashboard"))

        except Exception:
            print("LOGIN ERROR:")
            traceback.print_exc()
            flash("Login failed. Check the terminal.")

        finally:
            close_db(cursor, connection)

    return render_template("login.html")


# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
def dashboard():
    if not login_required():
        flash("Please log in first.")
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        name=session.get("user_name", "Student"),
        role=session.get("user_role", "student")
    )


# ---------------- AVAILABLE COURSES ----------------

@app.route("/courses")
def courses():
    if not login_required():
        flash("Please log in first.")
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, title, description, instructor
            FROM courses
            ORDER BY created_at DESC, id DESC
            """
        )

        course_list = cursor.fetchall()

        print("TOTAL COURSES FETCHED:", len(course_list))

        return render_template(
            "courses.html",
            courses=course_list
        )

    except Exception:
        print("COURSES ERROR:")
        traceback.print_exc()
        flash("Unable to load courses.")
        return redirect(url_for("dashboard"))

    finally:
        close_db(cursor, connection)


# ---------------- COURSE DETAILS ----------------

@app.route("/course/<int:course_id>")
def course_details(course_id):
    if not login_required():
        flash("Please log in first.")
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM courses WHERE id = %s",
            (course_id,)
        )
        course = cursor.fetchone()

        if course is None:
            return "Course not found.", 404

        cursor.execute(
            """
            SELECT id, title, content, video_url, lesson_order
            FROM lessons
            WHERE course_id = %s
            ORDER BY lesson_order, id
            """,
            (course_id,)
        )
        lessons = cursor.fetchall()

        cursor.execute(
            """
            SELECT id
            FROM enrollments
            WHERE user_id = %s AND course_id = %s
            LIMIT 1
            """,
            (session["user_id"], course_id)
        )
        is_enrolled = cursor.fetchone() is not None

        return render_template(
            "course_details.html",
            course=course,
            lessons=lessons,
            is_enrolled=is_enrolled
        )

    except Exception:
        print("COURSE DETAILS ERROR:")
        traceback.print_exc()
        return "Unable to load course details. Check the terminal.", 500

    finally:
        close_db(cursor, connection)


# ---------------- ENROLL ----------------

@app.route("/enroll/<int:course_id>", methods=["POST"])
def enroll(course_id):
    if not login_required():
        flash("Please log in first.")
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM courses WHERE id = %s",
            (course_id,)
        )

        if cursor.fetchone() is None:
            flash("Course not found.")
            return redirect(url_for("courses"))

        cursor.execute(
            """
            SELECT id
            FROM enrollments
            WHERE user_id = %s AND course_id = %s
            LIMIT 1
            """,
            (session["user_id"], course_id)
        )

        if cursor.fetchone():
            flash("You are already enrolled in this course.")
        else:
            cursor.execute(
                """
                INSERT INTO enrollments (user_id, course_id)
                VALUES (%s, %s)
                """,
                (session["user_id"], course_id)
            )
            connection.commit()
            flash("Successfully enrolled in the course!")

        return redirect(
            url_for("course_details", course_id=course_id)
        )

    except Exception:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass

        print("ENROLLMENT ERROR:")
        traceback.print_exc()
        flash("Enrollment failed. Check the terminal.")

        return redirect(
            url_for("course_details", course_id=course_id)
        )

    finally:
        close_db(cursor, connection)


# ---------------- MY COURSES ----------------

@app.route("/my-courses")
def my_courses():
    if not login_required():
        flash("Please log in first.")
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                c.id,
                c.title,
                c.description,
                c.instructor,
                COUNT(DISTINCT l.id) AS total_lessons,
                COUNT(
                    DISTINCT CASE
                        WHEN lp.completed = 1 THEN l.id
                    END
                ) AS completed_lessons
            FROM enrollments AS e
            JOIN courses AS c ON c.id = e.course_id
            LEFT JOIN lessons AS l ON l.course_id = c.id
            LEFT JOIN lesson_progress AS lp
                ON lp.lesson_id = l.id
                AND lp.enrollment_id = e.id
            WHERE e.user_id = %s
            GROUP BY
                c.id, c.title, c.description,
                c.instructor, e.id
            ORDER BY e.id DESC
            """,
            (session["user_id"],)
        )

        enrolled_courses = cursor.fetchall()

        for course in enrolled_courses:
            total = int(course["total_lessons"] or 0)
            completed = int(course["completed_lessons"] or 0)

            course["progress_percentage"] = (
                round(completed * 100 / total) if total else 0
            )
            course["remaining_lessons"] = max(
                total - completed, 0
            )

        return render_template(
            "my_courses.html",
            courses=enrolled_courses
        )

    except Exception:
        print("MY COURSES ERROR:")
        traceback.print_exc()
        return "Unable to load My Courses. Check the terminal.", 500

    finally:
        close_db(cursor, connection)


# ---------------- MY PROGRESS ----------------

@app.route("/my-progress")
def my_progress():
    if not login_required():
        flash("Please log in first.")
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                c.id AS course_id,
                c.title,
                c.description,
                c.instructor,
                e.id AS enrollment_id,
                COUNT(DISTINCT l.id) AS total_lessons,
                COUNT(
                    DISTINCT CASE
                        WHEN lp.completed = 1 THEN l.id
                    END
                ) AS completed_lessons
            FROM enrollments AS e
            JOIN courses AS c ON c.id = e.course_id
            LEFT JOIN lessons AS l ON l.course_id = c.id
            LEFT JOIN lesson_progress AS lp
                ON lp.lesson_id = l.id
                AND lp.enrollment_id = e.id
            WHERE e.user_id = %s
            GROUP BY
                c.id, c.title, c.description,
                c.instructor, e.id
            ORDER BY e.id DESC
            """,
            (session["user_id"],)
        )

        progress_courses = cursor.fetchall()

        for course in progress_courses:
            total = int(course["total_lessons"] or 0)
            completed = int(course["completed_lessons"] or 0)

            course["progress_percentage"] = (
                round(completed * 100 / total) if total else 0
            )
            course["remaining_lessons"] = max(
                total - completed, 0
            )

        return render_template(
            "my_progress.html",
            courses=progress_courses
        )

    except Exception:
        print("MY PROGRESS ERROR:")
        traceback.print_exc()
        return "Unable to load My Progress. Check the terminal.", 500

    finally:
        close_db(cursor, connection)


# ---------------- COURSE LESSONS ----------------

@app.route("/course/<int:course_id>/lessons")
def course_lessons(course_id):
    if not login_required():
        flash("Please log in first.")
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, title FROM courses WHERE id = %s",
            (course_id,)
        )
        course = cursor.fetchone()

        if course is None:
            return "Course not found.", 404

        cursor.execute(
            """
            SELECT id
            FROM enrollments
            WHERE user_id = %s AND course_id = %s
            LIMIT 1
            """,
            (session["user_id"], course_id)
        )
        enrollment = cursor.fetchone()

        if enrollment is None:
            flash("Please enroll in this course before viewing lessons.")
            return redirect(
                url_for("course_details", course_id=course_id)
            )

        cursor.execute(
            """
            SELECT
                l.id,
                l.title,
                l.content,
                l.video_url,
                l.lesson_order,
                COALESCE(lp.completed, 0) AS completed
            FROM lessons AS l
            LEFT JOIN lesson_progress AS lp
                ON lp.lesson_id = l.id
                AND lp.enrollment_id = %s
            WHERE l.course_id = %s
            ORDER BY l.lesson_order, l.id
            """,
            (enrollment["id"], course_id)
        )

        lessons = cursor.fetchall()

        return render_template(
            "lessons.html",
            course=course,
            lessons=lessons
        )

    except Exception:
        print("COURSE LESSONS ERROR:")
        traceback.print_exc()
        return "Unable to load lessons. Check the terminal.", 500

    finally:
        close_db(cursor, connection)



# ---------------- LESSON DETAILS ----------------

@app.route("/lesson/<int:lesson_id>")
def lesson_details(lesson_id):
    if not login_required():
        flash("Please log in first.")
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT id, title, course_id, content, video_url, lesson_order
            FROM lessons
            WHERE id = %s
            """,
            (lesson_id,)
        )
        lesson = cursor.fetchone()

        if lesson is None:
            return "Lesson not found.", 404

        # Students must be enrolled in the course to open its lessons.
        cursor.execute(
            """
            SELECT id
            FROM enrollments
            WHERE user_id = %s AND course_id = %s
            LIMIT 1
            """,
            (session["user_id"], lesson["course_id"])
        )
        enrollment = cursor.fetchone()
        if enrollment is None:
            flash("Please enroll in this course before opening the lesson.")
            return redirect(url_for("course_details", course_id=lesson["course_id"]))

        return render_template("lesson_details.html", lesson=lesson)

    except Exception:
        print("LESSON DETAILS ERROR:")
        traceback.print_exc()
        return "Unable to load this lesson. Check the terminal.", 500

    finally:
        close_db(cursor, connection)

# ---------------- MARK LESSON COMPLETED ----------------

@app.route("/lesson/<int:lesson_id>/complete", methods=["POST"])
def complete_lesson(lesson_id):
    if not login_required():
        flash("Please log in first.")
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, course_id FROM lessons WHERE id = %s",
            (lesson_id,)
        )

        lesson = cursor.fetchone()

        if lesson is None:
            return "Lesson not found.", 404

        cursor.execute(
            """
            SELECT id
            FROM enrollments
            WHERE user_id = %s AND course_id = %s
            LIMIT 1
            """,
            (session["user_id"], lesson["course_id"])
        )

        enrollment = cursor.fetchone()

        if enrollment is None:
            flash("You must enroll in this course first.")
            return redirect(
                url_for("course_details", course_id=lesson["course_id"])
            )

        cursor.execute(
            """
            SELECT id
            FROM lesson_progress
            WHERE enrollment_id = %s AND lesson_id = %s
            LIMIT 1
            """,
            (enrollment["id"], lesson_id)
        )

        progress = cursor.fetchone()

        if progress:
            cursor.execute(
                """
                UPDATE lesson_progress
                SET completed = 1,
                    completed_at = COALESCE(
                        completed_at, CURRENT_TIMESTAMP
                    )
                WHERE id = %s
                """,
                (progress["id"],)
            )
        else:
            cursor.execute(
                """
                INSERT INTO lesson_progress
                    (enrollment_id, lesson_id, completed, completed_at)
                VALUES (%s, %s, 1, CURRENT_TIMESTAMP)
                """,
                (enrollment["id"], lesson_id)
            )

        connection.commit()
        flash("Lesson marked as completed!")

        return redirect(
            url_for("lesson_details", lesson_id=lesson_id)
        )

    except Exception:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass

        print("COMPLETE LESSON ERROR:")
        traceback.print_exc()

        return "Unable to update lesson progress. Check the terminal.", 500

    finally:
        close_db(cursor, connection)


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":
    print("========== APPLICATION STARTING ==========")
    print("APP FILE:", os.path.abspath(__file__))
    print("CURRENT WORKING DIRECTORY:", os.getcwd())
    print("TEMPLATE FOLDER:", app.template_folder)
    print("TEMPLATE SEARCH PATHS:", app.jinja_loader.searchpath)
    print("==========================================")

    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")