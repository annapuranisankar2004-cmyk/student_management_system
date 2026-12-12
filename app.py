"""
Smart Student Management System
-------------------------------
A full-stack Flask + SQLite web application for managing college student records,
academic departments, analytics, and CSV reporting.
"""

from __future__ import annotations

import csv
import io
import math
import os
import re
import sqlite3
from datetime import date, datetime
from typing import Any

from flask import (
    Flask,
    Response,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

# ---------------------------------------------------------------------------
# Application Configuration
# ---------------------------------------------------------------------------

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Centralized configuration settings for the Flask application."""

    APP_NAME = "Smart Student Management System"
    APP_SHORT_NAME = "SmartSMS"
    APP_VERSION = "1.0.0"
    SECRET_KEY = os.environ.get("SECRET_KEY", "smart-sms-dev-secret-key-2026")
    DATABASE = os.path.join(BASE_DIR, "student_management.db")
    ITEMS_PER_PAGE = 8
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB max CSV upload size


app = Flask(__name__)
app.config.from_object(Config)

# Allowed academic values
VALID_GENDERS = ("Male", "Female", "Other")
VALID_YEARS = ("1st Year", "2nd Year", "3rd Year", "4th Year")
SUGGESTED_COURSES = (
    "B.Sc Computer Science",
    "M.Sc Computer Science",
    "BCA",
    "MCA",
    "B.Sc Information Technology",
    "M.Sc Information Technology",
    "B.Sc Mathematics",
    "M.Sc Mathematics",
    "B.Sc Physics",
    "M.Sc Physics",
    "B.Sc Chemistry",
    "M.Sc Chemistry",
    "B.Com",
    "M.Com",
)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_ALLOWED_REGEX = re.compile(r"^[0-9+\-\s()]+$")

DEFAULT_DEPARTMENTS = [
    ("CS", "Computer Science", "Dr. Alan Turing", "Software engineering, AI, algorithms, and systems architecture."),
    ("IT", "Information Technology", "Dr. Grace Hopper", "Networking, cloud computing, cybersecurity, and enterprise IT."),
    ("MATH", "Mathematics", "Dr. Srinivasa Ramanujan", "Pure mathematics, applied statistics, and computational modeling."),
    ("PHY", "Physics", "Dr. Marie Curie", "Quantum mechanics, condensed matter, and experimental physics."),
    ("CHEM", "Chemistry", "Dr. Rosalind Franklin", "Organic, inorganic, analytical, and materials chemistry."),
    ("COM", "Commerce", "Prof. Amartya Sen", "Accounting, finance, business analytics, and corporate economics."),
]

SAMPLE_STUDENTS = [
    ("SMS-2026-0001", "Aarav Sharma", "Male", "2003-04-12", "aarav.sharma@college.edu", "+91 9876543210", "CS", "M.Sc Computer Science", "1st Year", "2026-07-10", "42 MG Road, Bengaluru, Karnataka"),
    ("SMS-2026-0002", "Priya Nair", "Female", "2002-09-23", "priya.nair@college.edu", "+91 9823456781", "CS", "M.Sc Computer Science", "2nd Year", "2025-07-14", "18 Marine Drive, Kochi, Kerala"),
    ("SMS-2026-0003", "Rohan Verma", "Male", "2004-01-19", "rohan.verma@college.edu", "+91 9811223344", "IT", "B.Sc Information Technology", "2nd Year", "2025-07-18", "105 Park Street, Kolkata, West Bengal"),
    ("SMS-2026-0004", "Ananya Iyer", "Female", "2003-11-05", "ananya.iyer@college.edu", "+91 9845098450", "IT", "M.Sc Information Technology", "1st Year", "2026-08-02", "74 Anna Salai, Chennai, Tamil Nadu"),
    ("SMS-2026-0005", "Kabir Malhotra", "Male", "2004-06-30", "kabir.malhotra@college.edu", "+91 9765432109", "MATH", "B.Sc Mathematics", "3rd Year", "2024-07-20", "19 Connaught Place, New Delhi"),
    ("SMS-2026-0006", "Sneha Kulkarni", "Female", "2002-12-14", "sneha.kulkarni@college.edu", "+91 9890123456", "MATH", "M.Sc Mathematics", "2nd Year", "2025-08-05", "22 FC Road, Pune, Maharashtra"),
    ("SMS-2026-0007", "Vikramaditya Rao", "Male", "2003-03-08", "vikram.rao@college.edu", "+91 9900112233", "PHY", "M.Sc Physics", "1st Year", "2026-08-19", "88 Banjara Hills, Hyderabad, Telangana"),
    ("SMS-2026-0008", "Meera Deshmukh", "Female", "2004-08-27", "meera.deshmukh@college.edu", "+91 9822334455", "PHY", "B.Sc Physics", "3rd Year", "2024-07-25", "11 Civil Lines, Nagpur, Maharashtra"),
    ("SMS-2026-0009", "Siddharth Joshi", "Male", "2005-02-11", "siddharth.joshi@college.edu", "+91 9712345678", "CHEM", "B.Sc Chemistry", "1st Year", "2026-09-03", "63 CG Road, Ahmedabad, Gujarat"),
    ("SMS-2026-0010", "Divya Menon", "Female", "2003-07-16", "divya.menon@college.edu", "+91 9632587410", "CHEM", "M.Sc Chemistry", "2nd Year", "2025-09-12", "30 Residency Road, Mysuru, Karnataka"),
    ("SMS-2026-0011", "Arjun Khanna", "Male", "2004-05-02", "arjun.khanna@college.edu", "+91 9541236987", "COM", "B.Com", "3rd Year", "2024-08-11", "51 Sector 17, Chandigarh"),
    ("SMS-2026-0012", "Neha Chatterjee", "Female", "2002-10-29", "neha.chatterjee@college.edu", "+91 9830011223", "COM", "M.Com", "2nd Year", "2025-10-04", "9 Salt Lake, Kolkata, West Bengal"),
    ("SMS-2026-0013", "Aditya Kulkarni", "Male", "2003-09-09", "aditya.kulkarni@college.edu", "+91 9881122334", "CS", "MCA", "2nd Year", "2025-11-15", "14 Kothrud, Pune, Maharashtra"),
    ("SMS-2026-0014", "Ishita Banerjee", "Female", "2004-04-21", "ishita.banerjee@college.edu", "+91 9874563210", "CS", "BCA", "4th Year", "2023-07-17", "27 Ballygunge, Kolkata, West Bengal"),
]


# ---------------------------------------------------------------------------
# Database Connection & Initialization
# ---------------------------------------------------------------------------

def get_db() -> sqlite3.Connection:
    """Return a per-request SQLite connection with foreign keys enabled."""
    if "db" not in g:
        conn = sqlite3.connect(app.config["DATABASE"])
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(_exception: BaseException | None = None) -> None:
    """Close the SQLite connection cleanly at the end of each request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Create tables if they do not exist and seed initial records on first setup."""
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL UNIQUE,
                head_of_department TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                gender TEXT NOT NULL CHECK (gender IN ('Male', 'Female', 'Other')),
                dob TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                phone TEXT NOT NULL,
                department_id INTEGER NOT NULL,
                course TEXT NOT NULL,
                year_of_study TEXT NOT NULL,
                admission_date TEXT NOT NULL,
                address TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE RESTRICT
            );

            CREATE INDEX IF NOT EXISTS idx_students_department
                ON students(department_id);
            CREATE INDEX IF NOT EXISTS idx_students_year
                ON students(year_of_study);
            CREATE INDEX IF NOT EXISTS idx_students_name
                ON students(full_name);
            """
        )

        # Seed departments and initial demo students only when the database is brand new
        dept_count = conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0]
        if dept_count == 0:
            conn.executemany(
                """
                INSERT INTO departments (code, name, head_of_department, description)
                VALUES (?, ?, ?, ?)
                """,
                DEFAULT_DEPARTMENTS,
            )

            dept_map = {
                row["code"]: row["id"]
                for row in conn.execute("SELECT id, code FROM departments").fetchall()
            }

            student_rows = [
                (
                    sid,
                    name,
                    gender,
                    dob,
                    email,
                    phone,
                    dept_map[dept_code],
                    course,
                    year_of_study,
                    admission_date,
                    address,
                )
                for (
                    sid,
                    name,
                    gender,
                    dob,
                    email,
                    phone,
                    dept_code,
                    course,
                    year_of_study,
                    admission_date,
                    address,
                ) in SAMPLE_STUDENTS
            ]
            conn.executemany(
                """
                INSERT INTO students (
                    student_id, full_name, gender, dob, email, phone,
                    department_id, course, year_of_study, admission_date, address
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                student_rows,
            )

        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------

def generate_student_id(conn: sqlite3.Connection) -> str:
    """Generate the next unique Student ID in the format SMS-YYYY-XXXX."""
    current_year = datetime.now().year
    prefix = f"SMS-{current_year}-"
    rows = conn.execute(
        "SELECT student_id FROM students WHERE student_id LIKE ?",
        (f"{prefix}%",),
    ).fetchall()

    max_seq = 0
    for row in rows:
        suffix = row["student_id"].replace(prefix, "")
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))

    return f"{prefix}{max_seq + 1:04d}"


def get_all_departments(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Fetch all departments ordered alphabetically."""
    return conn.execute(
        "SELECT id, code, name, head_of_department, description FROM departments ORDER BY name ASC"
    ).fetchall()


def parse_iso_date(value: str) -> date | None:
    """Parse a YYYY-MM-DD date string safely."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def validate_student_form(
    form: dict[str, Any],
    conn: sqlite3.Connection,
    exclude_pk: int | None = None,
) -> tuple[dict[str, Any], dict[str, str]]:
    """
    Validate and sanitize student form input.

    Returns:
        (cleaned_data, errors_by_field)
    """
    cleaned: dict[str, Any] = {
        "full_name": (form.get("full_name") or "").strip(),
        "gender": (form.get("gender") or "").strip(),
        "dob": (form.get("dob") or "").strip(),
        "email": (form.get("email") or "").strip().lower(),
        "phone": (form.get("phone") or "").strip(),
        "department_id": (form.get("department_id") or "").strip(),
        "course": (form.get("course") or "").strip(),
        "year_of_study": (form.get("year_of_study") or "").strip(),
        "admission_date": (form.get("admission_date") or "").strip(),
        "address": (form.get("address") or "").strip(),
    }
    errors: dict[str, str] = {}

    # Full name
    if not cleaned["full_name"]:
        errors["full_name"] = "Full name is required."
    elif len(cleaned["full_name"]) < 2 or len(cleaned["full_name"]) > 100:
        errors["full_name"] = "Full name must be between 2 and 100 characters."

    # Gender
    if cleaned["gender"] not in VALID_GENDERS:
        errors["gender"] = "Please select a valid gender."

    # Date of birth
    dob_parsed = parse_iso_date(cleaned["dob"])
    today = date.today()
    if not cleaned["dob"]:
        errors["dob"] = "Date of birth is required."
    elif dob_parsed is None:
        errors["dob"] = "Please enter a valid date of birth (YYYY-MM-DD)."
    elif dob_parsed >= today:
        errors["dob"] = "Date of birth must be in the past."
    elif (today.year - dob_parsed.year) < 14:
        errors["dob"] = "Student must be at least 14 years old."

    # Email format & uniqueness
    if not cleaned["email"]:
        errors["email"] = "Email address is required."
    elif not EMAIL_REGEX.match(cleaned["email"]):
        errors["email"] = "Please enter a valid email address."
    else:
        if exclude_pk is None:
            dup = conn.execute(
                "SELECT id FROM students WHERE LOWER(email) = LOWER(?)",
                (cleaned["email"],),
            ).fetchone()
        else:
            dup = conn.execute(
                "SELECT id FROM students WHERE LOWER(email) = LOWER(?) AND id != ?",
                (cleaned["email"], exclude_pk),
            ).fetchone()
        if dup is not None:
            errors["email"] = "A student with this email address already exists."

    # Phone number validation (10 to 15 digits)
    digits_only = re.sub(r"\D", "", cleaned["phone"])
    if not cleaned["phone"]:
        errors["phone"] = "Phone number is required."
    elif not PHONE_ALLOWED_REGEX.match(cleaned["phone"]) or not (10 <= len(digits_only) <= 15):
        errors["phone"] = "Enter a valid phone number containing 10 to 15 digits."

    # Department validation
    if not cleaned["department_id"]:
        errors["department_id"] = "Please select a department."
    else:
        try:
            dept_id_int = int(cleaned["department_id"])
            dept_row = conn.execute(
                "SELECT id FROM departments WHERE id = ?",
                (dept_id_int,),
            ).fetchone()
            if dept_row is None:
                errors["department_id"] = "Selected department does not exist."
            else:
                cleaned["department_id"] = dept_id_int
        except ValueError:
            errors["department_id"] = "Invalid department selection."

    # Course
    if not cleaned["course"]:
        errors["course"] = "Course name is required."
    elif len(cleaned["course"]) < 2 or len(cleaned["course"]) > 120:
        errors["course"] = "Course must be between 2 and 120 characters."

    # Year of study
    if cleaned["year_of_study"] not in VALID_YEARS:
        errors["year_of_study"] = "Please select a valid year of study."

    # Admission date
    adm_parsed = parse_iso_date(cleaned["admission_date"])
    if not cleaned["admission_date"]:
        errors["admission_date"] = "Admission date is required."
    elif adm_parsed is None:
        errors["admission_date"] = "Please enter a valid admission date (YYYY-MM-DD)."
    elif dob_parsed is not None and adm_parsed <= dob_parsed:
        errors["admission_date"] = "Admission date must be after date of birth."

    # Address
    if not cleaned["address"]:
        errors["address"] = "Address is required."
    elif len(cleaned["address"]) < 5 or len(cleaned["address"]) > 300:
        errors["address"] = "Address must be between 5 and 300 characters."

    return cleaned, errors


def build_student_filter_query(
    search: str,
    department_id: str,
    year_of_study: str,
) -> tuple[str, list[Any]]:
    """Build a parameterized SQL WHERE clause for student search & filtering."""
    conditions: list[str] = []
    params: list[Any] = []

    if search:
        like_term = f"%{search}%"
        conditions.append(
            "(s.full_name LIKE ? OR s.student_id LIKE ? OR s.email LIKE ? OR s.course LIKE ?)"
        )
        params.extend([like_term, like_term, like_term, like_term])

    if department_id and department_id.isdigit():
        conditions.append("s.department_id = ?")
        params.append(int(department_id))

    if year_of_study and year_of_study in VALID_YEARS:
        conditions.append("s.year_of_study = ?")
        params.append(year_of_study)

    where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    return where_sql, params


@app.context_processor
def inject_globals() -> dict[str, Any]:
    """Inject shared metadata into every Jinja template."""
    return {
        "app_name": app.config["APP_NAME"],
        "app_short_name": app.config["APP_SHORT_NAME"],
        "app_version": app.config["APP_VERSION"],
        "current_year": datetime.now().year,
    }


# ---------------------------------------------------------------------------
# Routes: Dashboard
# ---------------------------------------------------------------------------

@app.route("/")
def dashboard() -> str:
    """Render the Admin Dashboard with KPI metrics, charts, and recent records."""
    conn = get_db()

    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_departments = conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0]
    male_students = conn.execute(
        "SELECT COUNT(*) FROM students WHERE gender = 'Male'"
    ).fetchone()[0]
    female_students = conn.execute(
        "SELECT COUNT(*) FROM students WHERE gender = 'Female'"
    ).fetchone()[0]

    recent_students = conn.execute(
        """
        SELECT s.*, d.name AS department_name, d.code AS department_code
        FROM students s
        JOIN departments d ON s.department_id = d.id
        ORDER BY s.admission_date DESC, s.id DESC
        LIMIT 6
        """
    ).fetchall()

    dept_stats_rows = conn.execute(
        """
        SELECT
            d.id,
            d.code,
            d.name,
            COUNT(s.id) AS student_count,
            SUM(CASE WHEN s.gender = 'Male' THEN 1 ELSE 0 END) AS male_count,
            SUM(CASE WHEN s.gender = 'Female' THEN 1 ELSE 0 END) AS female_count
        FROM departments d
        LEFT JOIN students s ON d.id = s.department_id
        GROUP BY d.id
        ORDER BY student_count DESC, d.name ASC
        """
    ).fetchall()

    dept_stats = []
    for row in dept_stats_rows:
        count = row["student_count"] or 0
        pct = round((count / total_students) * 100, 1) if total_students > 0 else 0.0
        dept_stats.append(
            {
                "id": row["id"],
                "code": row["code"],
                "name": row["name"],
                "student_count": count,
                "male_count": row["male_count"] or 0,
                "female_count": row["female_count"] or 0,
                "percentage": pct,
            }
        )

    # Monthly enrollment trend (grouped by YYYY-MM of admission_date)
    trend_rows = conn.execute(
        """
        SELECT strftime('%Y-%m', admission_date) AS ym, COUNT(*) AS total
        FROM students
        WHERE admission_date IS NOT NULL AND admission_date != ''
        GROUP BY ym
        ORDER BY ym ASC
        LIMIT 12
        """
    ).fetchall()

    enrollment_labels: list[str] = []
    enrollment_counts: list[int] = []
    for row in trend_rows:
        ym = row["ym"]
        try:
            label = datetime.strptime(ym, "%Y-%m").strftime("%b %Y")
        except (ValueError, TypeError):
            label = ym or "Unknown"
        enrollment_labels.append(label)
        enrollment_counts.append(row["total"])

    # Year-of-study breakdown for secondary chart / quick view
    year_rows = conn.execute(
        """
        SELECT year_of_study, COUNT(*) AS total
        FROM students
        GROUP BY year_of_study
        """
    ).fetchall()
    year_map = {r["year_of_study"]: r["total"] for r in year_rows}
    year_counts = [year_map.get(y, 0) for y in VALID_YEARS]

    return render_template(
        "dashboard.html",
        total_students=total_students,
        total_departments=total_departments,
        male_students=male_students,
        female_students=female_students,
        recent_students=recent_students,
        dept_stats=dept_stats,
        dept_labels=[d["name"] for d in dept_stats],
        dept_counts=[d["student_count"] for d in dept_stats],
        enrollment_labels=enrollment_labels,
        enrollment_counts=enrollment_counts,
        year_labels=list(VALID_YEARS),
        year_counts=year_counts,
    )


# ---------------------------------------------------------------------------
# Routes: Student Registration & Management (CRUD)
# ---------------------------------------------------------------------------

@app.route("/add-student", methods=["GET", "POST"])
def add_student() -> str | Response:
    """Register a new student with full validation and auto-generated Student ID."""
    conn = get_db()
    departments = get_all_departments(conn)
    generated_id = generate_student_id(conn)

    if request.method == "POST":
        cleaned, errors = validate_student_form(request.form, conn)

        if errors:
            flash("Please correct the highlighted errors before submitting.", "danger")
            return render_template(
                "add_student.html",
                departments=departments,
                generated_id=generated_id,
                form_data=request.form,
                errors=errors,
                valid_genders=VALID_GENDERS,
                valid_years=VALID_YEARS,
                suggested_courses=SUGGESTED_COURSES,
            )

        # Authoritatively generate Student ID on insert to guarantee uniqueness
        final_student_id = generate_student_id(conn)
        try:
            cursor = conn.execute(
                """
                INSERT INTO students (
                    student_id, full_name, gender, dob, email, phone,
                    department_id, course, year_of_study, admission_date, address
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    final_student_id,
                    cleaned["full_name"],
                    cleaned["gender"],
                    cleaned["dob"],
                    cleaned["email"],
                    cleaned["phone"],
                    cleaned["department_id"],
                    cleaned["course"],
                    cleaned["year_of_study"],
                    cleaned["admission_date"],
                    cleaned["address"],
                ),
            )
            conn.commit()
            flash(
                f"Student '{cleaned['full_name']}' ({final_student_id}) registered successfully!",
                "success",
            )
            return redirect(url_for("student_details", id=cursor.lastrowid))
        except sqlite3.IntegrityError:
            conn.rollback()
            flash("Could not register student because of a duplicate email or ID.", "danger")
            return render_template(
                "add_student.html",
                departments=departments,
                generated_id=generated_id,
                form_data=request.form,
                errors={"email": "This email address is already registered."},
                valid_genders=VALID_GENDERS,
                valid_years=VALID_YEARS,
                suggested_courses=SUGGESTED_COURSES,
            )

    default_form = {"admission_date": date.today().isoformat()}
    return render_template(
        "add_student.html",
        departments=departments,
        generated_id=generated_id,
        form_data=default_form,
        errors={},
        valid_genders=VALID_GENDERS,
        valid_years=VALID_YEARS,
        suggested_courses=SUGGESTED_COURSES,
    )


@app.route("/students")
def list_students() -> str:
    """Display paginated student records with search, department, and year filtering."""
    conn = get_db()
    search = (request.args.get("q") or "").strip()
    dept_filter = (request.args.get("department") or "").strip()
    year_filter = (request.args.get("year") or "").strip()
    page = request.args.get("page", 1, type=int)
    if page < 1:
        page = 1

    per_page = app.config["ITEMS_PER_PAGE"]
    where_sql, params = build_student_filter_query(search, dept_filter, year_filter)

    total_count = conn.execute(
        f"SELECT COUNT(*) FROM students s {where_sql}",
        params,
    ).fetchone()[0]

    total_pages = max(1, math.ceil(total_count / per_page))
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * per_page

    students = conn.execute(
        f"""
        SELECT s.*, d.name AS department_name, d.code AS department_code
        FROM students s
        JOIN departments d ON s.department_id = d.id
        {where_sql}
        ORDER BY s.id DESC
        LIMIT ? OFFSET ?
        """,
        [*params, per_page, offset],
    ).fetchall()

    departments = get_all_departments(conn)

    start_index = offset + 1 if total_count > 0 else 0
    end_index = min(offset + len(students), total_count)

    # Build compact windowed page numbers (with None representing ellipsis)
    page_numbers: list[int | None] = []
    if total_pages <= 7:
        page_numbers = list(range(1, total_pages + 1))
    else:
        window = {1, total_pages, page - 1, page, page + 1}
        sorted_pages = sorted(p for p in window if 1 <= p <= total_pages)
        prev_p = 0
        for p in sorted_pages:
            if p - prev_p > 1:
                page_numbers.append(None)
            page_numbers.append(p)
            prev_p = p

    return render_template(
        "students.html",
        students=students,
        departments=departments,
        valid_years=VALID_YEARS,
        search=search,
        dept_filter=dept_filter,
        year_filter=year_filter,
        page=page,
        total_pages=total_pages,
        page_numbers=page_numbers,
        total_count=total_count,
        start_index=start_index,
        end_index=end_index,
    )


@app.route("/students/<int:id>")
def student_details(id: int) -> str | Response:
    """Show complete academic and personal profile for a single student."""
    conn = get_db()
    student = conn.execute(
        """
        SELECT s.*, d.name AS department_name, d.code AS department_code, d.head_of_department
        FROM students s
        JOIN departments d ON s.department_id = d.id
        WHERE s.id = ?
        """,
        (id,),
    ).fetchone()

    if student is None:
        flash("Requested student record was not found.", "warning")
        return redirect(url_for("list_students"))

    return render_template("student_details.html", student=student)


@app.route("/students/<int:id>/edit", methods=["GET", "POST"])
def edit_student(id: int) -> str | Response:
    """Update an existing student's record with server-side validation."""
    conn = get_db()
    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (id,),
    ).fetchone()

    if student is None:
        flash("Cannot edit: student record not found.", "warning")
        return redirect(url_for("list_students"))

    departments = get_all_departments(conn)

    if request.method == "POST":
        cleaned, errors = validate_student_form(request.form, conn, exclude_pk=id)

        if errors:
            flash("Please fix the validation errors and try again.", "danger")
            return render_template(
                "edit_student.html",
                student=student,
                departments=departments,
                form_data=request.form,
                errors=errors,
                valid_genders=VALID_GENDERS,
                valid_years=VALID_YEARS,
                suggested_courses=SUGGESTED_COURSES,
            )

        try:
            conn.execute(
                """
                UPDATE students
                SET full_name = ?,
                    gender = ?,
                    dob = ?,
                    email = ?,
                    phone = ?,
                    department_id = ?,
                    course = ?,
                    year_of_study = ?,
                    admission_date = ?,
                    address = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    cleaned["full_name"],
                    cleaned["gender"],
                    cleaned["dob"],
                    cleaned["email"],
                    cleaned["phone"],
                    cleaned["department_id"],
                    cleaned["course"],
                    cleaned["year_of_study"],
                    cleaned["admission_date"],
                    cleaned["address"],
                    id,
                ),
            )
            conn.commit()
            flash(
                f"Student '{cleaned['full_name']}' ({student['student_id']}) updated successfully!",
                "success",
            )
            return redirect(url_for("student_details", id=id))
        except sqlite3.IntegrityError:
            conn.rollback()
            flash("Update failed: another student already uses that email address.", "danger")
            return render_template(
                "edit_student.html",
                student=student,
                departments=departments,
                form_data=request.form,
                errors={"email": "This email address is already taken."},
                valid_genders=VALID_GENDERS,
                valid_years=VALID_YEARS,
                suggested_courses=SUGGESTED_COURSES,
            )

    return render_template(
        "edit_student.html",
        student=student,
        departments=departments,
        form_data=dict(student),
        errors={},
        valid_genders=VALID_GENDERS,
        valid_years=VALID_YEARS,
        suggested_courses=SUGGESTED_COURSES,
    )


@app.route("/students/<int:id>/delete", methods=["POST"])
def delete_student(id: int) -> Response:
    """Delete a student record permanently from SQLite."""
    conn = get_db()
    student = conn.execute(
        "SELECT id, student_id, full_name FROM students WHERE id = ?",
        (id,),
    ).fetchone()

    if student is None:
        flash("Student record not found or already deleted.", "warning")
        return redirect(url_for("list_students"))

    conn.execute("DELETE FROM students WHERE id = ?", (id,))
    conn.commit()
    flash(
        f"Student '{student['full_name']}' ({student['student_id']}) has been deleted.",
        "success",
    )
    return redirect(url_for("list_students"))


@app.route("/students/export")
def export_students_csv() -> Response:
    """Export filtered or complete student records as a downloadable CSV file."""
    conn = get_db()
    search = (request.args.get("q") or "").strip()
    dept_filter = (request.args.get("department") or "").strip()
    year_filter = (request.args.get("year") or "").strip()

    where_sql, params = build_student_filter_query(search, dept_filter, year_filter)
    rows = conn.execute(
        f"""
        SELECT s.student_id, s.full_name, s.gender, s.dob, s.email, s.phone,
               d.name AS department_name, s.course, s.year_of_study,
               s.admission_date, s.address
        FROM students s
        JOIN departments d ON s.department_id = d.id
        {where_sql}
        ORDER BY s.student_id ASC
        """,
        params,
    ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Student ID",
            "Full Name",
            "Gender",
            "Date of Birth",
            "Email Address",
            "Phone Number",
            "Department",
            "Course",
            "Year of Study",
            "Admission Date",
            "Address",
        ]
    )

    for row in rows:
        writer.writerow(
            [
                row["student_id"],
                row["full_name"],
                row["gender"],
                row["dob"],
                row["email"],
                row["phone"],
                row["department_name"],
                row["course"],
                row["year_of_study"],
                row["admission_date"],
                row["address"],
            ]
        )

    csv_content = output.getvalue()
    output.close()

    filename = f"students_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        csv_content,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def normalize_csv_date(value: str) -> str:
    """Convert common CSV/Excel date strings into ISO YYYY-MM-DD when possible."""
    raw = value.strip()
    if not raw:
        return ""
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return raw


def generate_placeholder_email(conn: sqlite3.Connection, full_name: str, row_num: int) -> str:
    """Generate a unique institutional email when an imported academic CSV omits emails."""
    slug = re.sub(r"[^a-z0-9]+", ".", full_name.lower()).strip(".") or "student"
    candidate = f"{slug}.{row_num}@student.edu"
    suffix = row_num
    while conn.execute(
        "SELECT 1 FROM students WHERE LOWER(email) = LOWER(?)",
        (candidate,),
    ).fetchone() is not None:
        suffix += 1
        candidate = f"{slug}.{suffix}@student.edu"
    return candidate


def normalize_csv_row(
    raw_row: dict[str | None, str | None],
    dept_lookup: dict[str, str],
    conn: sqlite3.Connection | None = None,
    row_num: int = 2,
) -> tuple[dict[str, str], str]:
    """
    Normalize flexible CSV column headers (standard SMS export or academic roster CSVs).

    Returns:
        (form_like_dict, optional_student_id)
    """
    normalized_keys: dict[str, str] = {}
    for key, val in raw_row.items():
        if key is None:
            continue
        clean_key = re.sub(r"[\s_]+", " ", key.strip().lower())
        normalized_keys[clean_key] = (val or "").strip()

    def pick(*aliases: str) -> str:
        for alias in aliases:
            if alias in normalized_keys and normalized_keys[alias] != "":
                return normalized_keys[alias]
        return ""

    def has_any_header(*aliases: str) -> bool:
        return any(alias in normalized_keys for alias in aliases)

    full_name = pick("full name", "name of the student", "student name", "name")

    gender_map = {"male": "Male", "female": "Female", "other": "Other"}
    raw_gender = pick("gender")
    if raw_gender:
        gender = gender_map.get(raw_gender.lower(), raw_gender)
    elif not has_any_header("gender"):
        gender = "Other"
    else:
        gender = ""

    year_map = {
        "1": "1st Year",
        "1st": "1st Year",
        "1st year": "1st Year",
        "first year": "1st Year",
        "2": "1st Year" if has_any_header("semester") and not has_any_header("year of study", "year") else "2nd Year",
        "2nd": "1st Year" if has_any_header("semester") and not has_any_header("year of study", "year") else "2nd Year",
        "2nd year": "2nd Year",
        "second year": "2nd Year",
        "3": "2nd Year" if has_any_header("semester") and not has_any_header("year of study", "year") else "3rd Year",
        "3rd": "2nd Year" if has_any_header("semester") and not has_any_header("year of study", "year") else "3rd Year",
        "3rd year": "3rd Year",
        "third year": "3rd Year",
        "4": "2nd Year" if has_any_header("semester") and not has_any_header("year of study", "year") else "4th Year",
        "4th": "2nd Year" if has_any_header("semester") and not has_any_header("year of study", "year") else "4th Year",
        "4th year": "4th Year",
        "fourth year": "4th Year",
        "5": "3rd Year",
        "5th": "3rd Year",
        "6": "3rd Year",
        "6th": "3rd Year",
        "7": "4th Year",
        "7th": "4th Year",
        "8": "4th Year",
        "8th": "4th Year",
        "9": "4th Year",
        "9th": "4th Year",
        "10": "4th Year",
        "10th": "4th Year",
    }
    raw_year = pick("year of study", "year", "semester")
    year_of_study = year_map.get(raw_year.lower(), raw_year)

    program_name = pick("program name", "program")
    specialisation = pick("specialisation", "specialization")
    domain = pick("domain")

    course = pick("course")
    if not course:
        if program_name and specialisation:
            course = f"{program_name} ({specialisation})"
        else:
            course = program_name or specialisation

    raw_dept = pick("department", "department id", "department code", "dept")
    if raw_dept:
        department_id = dept_lookup.get(raw_dept.lower(), raw_dept)
    else:
        combined_academic = f"{specialisation} {domain} {program_name}".lower()
        if "information technology" in combined_academic:
            department_id = dept_lookup.get("it", dept_lookup.get("information technology", ""))
        elif "computer science" in combined_academic:
            department_id = dept_lookup.get("cs", dept_lookup.get("computer science", ""))
        elif "mathematics" in combined_academic:
            department_id = dept_lookup.get("math", dept_lookup.get("mathematics", ""))
        elif "physics" in combined_academic:
            department_id = dept_lookup.get("phy", dept_lookup.get("physics", ""))
        elif "chemistry" in combined_academic:
            department_id = dept_lookup.get("chem", dept_lookup.get("chemistry", ""))
        elif domain or program_name:
            department_id = dept_lookup.get("com", dept_lookup.get("commerce", ""))
        else:
            department_id = ""

    dob_raw = pick("date of birth", "dob", "birth date")
    if dob_raw:
        dob_value = normalize_csv_date(dob_raw)
    elif not has_any_header("date of birth", "dob", "birth date"):
        dob_value = "2002-01-01"
    else:
        dob_value = ""

    adm_raw = pick("admission date")
    admission_date = normalize_csv_date(adm_raw) if adm_raw else date.today().isoformat()

    email_val = pick("email address", "email")
    if not email_val and not has_any_header("email address", "email") and full_name and conn is not None:
        email_val = generate_placeholder_email(conn, full_name, row_num)

    phone_val = pick("phone number", "phone", "mobile")
    if not phone_val and not has_any_header("phone number", "phone", "mobile"):
        phone_val = "0000000000"

    address_val = pick("address", "residential address", "university", "college", "institution")

    form_data = {
        "full_name": full_name,
        "gender": gender,
        "dob": dob_value,
        "email": email_val,
        "phone": phone_val,
        "department_id": department_id,
        "course": course[:120],
        "year_of_study": year_of_study,
        "admission_date": admission_date,
        "address": address_val[:300],
    }
    optional_student_id = pick("student id")
    return form_data, optional_student_id


@app.route("/students/import/template")
def download_csv_template() -> Response:
    """Download a sample CSV template formatted for bulk student import."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Full Name",
            "Gender",
            "Date of Birth",
            "Email Address",
            "Phone Number",
            "Department",
            "Course",
            "Year of Study",
            "Admission Date",
            "Address",
        ]
    )
    writer.writerow(
        [
            "Camila Wood",
            "Female",
            "2003-06-15",
            "camila.wood@stanford.edu",
            "+1 650-555-0142",
            "Commerce",
            "B.Com (Honours)",
            "3rd Year",
            date.today().isoformat(),
            "450 Jane Stanford Way, Stanford, CA, USA",
        ]
    )
    writer.writerow(
        [
            "Liam Taylor",
            "Male",
            "2004-02-20",
            "liam.taylor@harvard.edu",
            "+1 617-555-0198",
            "IT",
            "B.Com (Accounting Analytics)",
            "2nd Year",
            date.today().isoformat(),
            "1350 Massachusetts Ave, Cambridge, MA, USA",
        ]
    )

    csv_content = output.getvalue()
    output.close()
    return Response(
        csv_content,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="students_import_template.csv"'},
    )


@app.route("/students/import", methods=["GET", "POST"])
def import_students_csv() -> str | Response:
    """Bulk import student records from an uploaded CSV file."""
    conn = get_db()
    departments = get_all_departments(conn)
    import_summary: dict[str, Any] | None = None

    if request.method == "POST":
        uploaded_file = request.files.get("csv_file")
        if uploaded_file is None or not uploaded_file.filename:
            flash("Please choose a CSV file to upload.", "danger")
            return render_template(
                "import_students.html",
                departments=departments,
                import_summary=None,
            )

        if not uploaded_file.filename.lower().endswith(".csv"):
            flash("Invalid file type. Please upload a .csv file.", "danger")
            return render_template(
                "import_students.html",
                departments=departments,
                import_summary=None,
            )

        raw_bytes = uploaded_file.read()
        if not raw_bytes:
            flash("The uploaded CSV file is empty.", "danger")
            return render_template(
                "import_students.html",
                departments=departments,
                import_summary=None,
            )

        try:
            text_data = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                text_data = raw_bytes.decode("latin-1")
            except UnicodeDecodeError:
                flash("Unable to read file encoding. Please save the CSV as UTF-8.", "danger")
                return render_template(
                    "import_students.html",
                    departments=departments,
                    import_summary=None,
                )

        reader = csv.DictReader(io.StringIO(text_data))
        if not reader.fieldnames:
            flash("CSV file has no header row.", "danger")
            return render_template(
                "import_students.html",
                departments=departments,
                import_summary=None,
            )

        # Build lookup supporting department ID, code, or full name (case-insensitive)
        dept_lookup: dict[str, str] = {}
        for dept in departments:
            dept_id_str = str(dept["id"])
            dept_lookup[dept_id_str] = dept_id_str
            dept_lookup[dept["code"].strip().lower()] = dept_id_str
            dept_lookup[dept["name"].strip().lower()] = dept_id_str

        imported_students: list[dict[str, str]] = []
        row_errors: list[dict[str, Any]] = []
        total_rows = 0

        for row_num, raw_row in enumerate(reader, start=2):
            # Ignore completely empty lines
            if not any((v or "").strip() for v in raw_row.values()):
                continue

            total_rows += 1
            form_data, optional_sid = normalize_csv_row(raw_row, dept_lookup, conn=conn, row_num=row_num)
            cleaned, errors = validate_student_form(form_data, conn)

            # Validate optional Student ID if provided in CSV
            final_student_id = optional_sid
            if final_student_id:
                existing_sid = conn.execute(
                    "SELECT id FROM students WHERE UPPER(student_id) = UPPER(?)",
                    (final_student_id,),
                ).fetchone()
                if existing_sid is not None:
                    errors["student_id"] = f"Student ID '{final_student_id}' already exists."
            else:
                final_student_id = generate_student_id(conn)

            if errors:
                row_errors.append(
                    {
                        "row": row_num,
                        "name": form_data.get("full_name") or "—",
                        "email": form_data.get("email") or "—",
                        "reasons": list(errors.values()),
                    }
                )
                continue

            try:
                conn.execute(
                    """
                    INSERT INTO students (
                        student_id, full_name, gender, dob, email, phone,
                        department_id, course, year_of_study, admission_date, address
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        final_student_id,
                        cleaned["full_name"],
                        cleaned["gender"],
                        cleaned["dob"],
                        cleaned["email"],
                        cleaned["phone"],
                        cleaned["department_id"],
                        cleaned["course"],
                        cleaned["year_of_study"],
                        cleaned["admission_date"],
                        cleaned["address"],
                    ),
                )
                imported_students.append(
                    {
                        "student_id": final_student_id,
                        "full_name": cleaned["full_name"],
                        "email": cleaned["email"],
                    }
                )
            except sqlite3.IntegrityError as exc:
                row_errors.append(
                    {
                        "row": row_num,
                        "name": form_data.get("full_name") or "—",
                        "email": form_data.get("email") or "—",
                        "reasons": [f"Database integrity error: {exc}"],
                    }
                )

        if total_rows == 0:
            flash("No student data rows were found in the uploaded CSV file.", "warning")
        else:
            conn.commit()
            imported_count = len(imported_students)
            skipped_count = len(row_errors)
            import_summary = {
                "total_rows": total_rows,
                "imported_count": imported_count,
                "skipped_count": skipped_count,
                "imported_students": imported_students,
                "row_errors": row_errors,
            }

            if imported_count > 0 and skipped_count == 0:
                flash(f"Successfully imported all {imported_count} student records from CSV!", "success")
            elif imported_count > 0:
                flash(
                    f"Imported {imported_count} student(s); {skipped_count} row(s) skipped due to validation errors.",
                    "warning",
                )
            else:
                flash("No students were imported. Review the row errors below.", "danger")

    return render_template(
        "import_students.html",
        departments=departments,
        import_summary=import_summary,
    )


# ---------------------------------------------------------------------------
# Routes: Departments & About
# ---------------------------------------------------------------------------

@app.route("/departments", methods=["GET", "POST"])
def departments() -> str | Response:
    """View department-wise student statistics and optionally add a new department."""
    conn = get_db()

    if request.method == "POST":
        code = (request.form.get("code") or "").strip().upper()
        name = (request.form.get("name") or "").strip()
        hod = (request.form.get("head_of_department") or "").strip()
        description = (request.form.get("description") or "").strip()

        if not code or not name:
            flash("Department code and name are both required.", "danger")
        elif len(code) > 10 or not code.isalnum():
            flash("Department code must be alphanumeric (max 10 characters).", "danger")
        elif len(name) < 2 or len(name) > 80:
            flash("Department name must be between 2 and 80 characters.", "danger")
        else:
            existing = conn.execute(
                "SELECT id FROM departments WHERE LOWER(code) = LOWER(?) OR LOWER(name) = LOWER(?)",
                (code, name),
            ).fetchone()
            if existing:
                flash("A department with that code or name already exists.", "danger")
            else:
                conn.execute(
                    """
                    INSERT INTO departments (code, name, head_of_department, description)
                    VALUES (?, ?, ?, ?)
                    """,
                    (code, name, hod, description),
                )
                conn.commit()
                flash(f"Department '{name}' ({code}) added successfully!", "success")
                return redirect(url_for("departments"))

    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    dept_rows = conn.execute(
        """
        SELECT
            d.id,
            d.code,
            d.name,
            d.head_of_department,
            d.description,
            COUNT(s.id) AS total_count,
            SUM(CASE WHEN s.gender = 'Male' THEN 1 ELSE 0 END) AS male_count,
            SUM(CASE WHEN s.gender = 'Female' THEN 1 ELSE 0 END) AS female_count,
            SUM(CASE WHEN s.gender = 'Other' THEN 1 ELSE 0 END) AS other_count
        FROM departments d
        LEFT JOIN students s ON d.id = s.department_id
        GROUP BY d.id
        ORDER BY d.name ASC
        """
    ).fetchall()

    department_list = []
    for row in dept_rows:
        count = row["total_count"] or 0
        pct = round((count / total_students) * 100, 1) if total_students > 0 else 0.0
        department_list.append(
            {
                "id": row["id"],
                "code": row["code"],
                "name": row["name"],
                "head_of_department": row["head_of_department"],
                "description": row["description"],
                "total_count": count,
                "male_count": row["male_count"] or 0,
                "female_count": row["female_count"] or 0,
                "other_count": row["other_count"] or 0,
                "percentage": pct,
            }
        )

    return render_template(
        "departments.html",
        departments=department_list,
        total_students=total_students,
    )


@app.route("/about")
def about() -> str:
    """Render the About Project page with system architecture and stack overview."""
    conn = get_db()
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_departments = conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0]
    return render_template(
        "about.html",
        total_students=total_students,
        total_departments=total_departments,
    )


@app.route("/favicon.ico")
def favicon() -> Response:
    """Avoid spurious 404 flash alerts on browser favicon requests."""
    return Response("", status=204)


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def page_not_found(_error: Exception) -> tuple[str, int]:
    """Handle 404 Not Found errors cleanly without polluting session flash."""
    return (
        "<div style='font-family:Inter,sans-serif;max-width:520px;margin:4rem auto;padding:2rem;"
        "border:1px solid #e2e8f0;border-radius:16px;text-align:center;'>"
        "<h2 style='color:#0b192f;margin-bottom:0.5rem;'>404 &mdash; Page Not Found</h2>"
        "<p style='color:#64748b;margin-bottom:1.25rem;'>The page you requested does not exist.</p>"
        f"<a href='{url_for('dashboard')}' style='display:inline-block;padding:0.6rem 1.2rem;"
        "background:#6366f1;color:#fff;text-decoration:none;border-radius:10px;font-weight:600;'>"
        "Return to Dashboard</a></div>",
        404,
    )


@app.errorhandler(500)
def internal_server_error(_error: Exception) -> tuple[str, int]:
    """Handle unexpected 500 server errors gracefully."""
    return (
        "<h2>500 - Internal Server Error</h2>"
        "<p>Something went wrong. Please return to the <a href='/'>Dashboard</a>.</p>",
        500,
    )


# Initialize the SQLite database on startup
init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
