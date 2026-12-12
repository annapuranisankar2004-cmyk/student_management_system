# Smart Student Management System

A complete, full-stack web application built with **Python**, **Flask**, **SQLite**, **Bootstrap 5**, and **Chart.js** for managing college student records, academic departments, enrollment analytics, and CSV reporting.

---

## Project Introduction

**Smart Student Management System (SmartSMS)** is designed as a modern, real-world academic administration portal suitable for colleges and university departments. Administrators can register students with auto-generated Student IDs, inspect complete academic profiles, edit or delete records safely, filter and search large student directories with pagination, monitor department-wise enrollment metrics, and export records as CSV files.

---

## Objectives

- Centralize college student records in a persistent, relational **SQLite** database (`student_management.db`).
- Enforce data integrity with primary keys, foreign keys (`PRAGMA foreign_keys = ON`), unique email constraints, and parameterized SQL queries.
- Provide a modern, responsive, glassmorphic Admin Dashboard featuring live Chart.js visualizations.
- Deliver complete **CRUD** (Create, Read, Update, Delete) functionality with client-side and server-side validation.
- Support rapid search, multi-criteria filtering, pagination, print-ready student profiles, and CSV export.

---

## Key Features

### 1. Admin Dashboard
- KPI summary cards: **Total Students**, **Total Departments**, **Male Students**, and **Female Students**.
- **Student Enrollment Chart** (line/area chart showing intake trends) and **Department Distribution Chart** (doughnut breakdown).
- **Recent Student Registrations** table and **Department-wise Statistics** progress bars.
- Quick action buttons for rapid navigation.

### 2. Student Registration
- Automatic unique Student ID generation (`SMS-YYYY-XXXX`).
- Full validation for required fields, email format, phone number (10–15 digits), date logic, and duplicate email prevention.
- Flash notifications and inline validation feedback.

### 3. Student Management Directory
- Paginated table view (8 records per page).
- Search by Student Name, Student ID, Email, or Course.
- Filter by **Department** and **Year of Study**.
- View Student Details, Edit Student Info, and Delete Student with a confirmation modal dialog.

### 4. Department Management
- Pre-configured departments: **Computer Science**, **Information Technology**, **Mathematics**, **Physics**, **Chemistry**, and **Commerce**.
- Department-wise total, male, and female student counts with enrollment share percentages.
- Ability to add new academic departments.

### 5. Additional Capabilities
- **Bulk CSV Import** (`/students/import`) with downloadable sample template, department code/name matching, per-row validation reporting, and duplicate email protection.
- **CSV Export** (`students_export_YYYYMMDD_HHMMSS.csv`) respecting active search and filter parameters.
- **Print-Ready Student Profiles** via CSS `@media print` styling.
- **Responsive Mobile Sidebar** and loading overlay feedback.
- Friendly **empty-state** views when filters return no records.

---

## Technologies Used

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python 3.11+, Flask 3.0 |
| **Database** | SQLite3 (`student_management.db`) |
| **Frontend** | HTML5, CSS3, JavaScript (ES6+) |
| **UI Framework** | Bootstrap 5.3, Bootstrap Icons |
| **Charts** | Chart.js 4.4 |
| **Typography** | Google Fonts (`Inter`, `Plus Jakarta Sans`) |

---

## Folder Structure

```text
student-management-system/
├── app.py
├── requirements.txt
├── README.md
├── student_management.db
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── add_student.html
│   ├── import_students.html
│   ├── students.html
│   ├── edit_student.html
│   ├── student_details.html
│   ├── departments.html
│   └── about.html
└── static/
    ├── css/
    │   └── style.css
    ├── js/
    │   └── script.js
    └── images/
        └── logo.svg
```

---

## Installation Steps

1. **Clone or open the project directory:**
   ```bash
   cd "c:\student management system"
   ```

2. **(Optional) Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # On Windows PowerShell:
   .\venv\Scripts\Activate.ps1
   ```

3. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## Execution Steps

1. **Start the Flask application:**
   ```bash
   python app.py
   ```
   On first launch, `app.py` automatically creates `student_management.db`, sets up the `departments` and `students` tables, and seeds 6 departments along with 14 sample students.

2. **Open in your browser:**
   Navigate to:
   ```text
   http://127.0.0.1:5000/
   ```

3. **Access the SQLite database directly (optional):**
   ```bash
   python -c "import sqlite3; conn=sqlite3.connect('student_management.db'); print(conn.execute('SELECT student_id, full_name FROM students').fetchall())"
   ```
   Or open `student_management.db` using **DB Browser for SQLite** or the VS Code SQLite extension.

---

## Screenshots

> Add your captured UI screenshots in `static/images/` and link them below for portfolio presentation.

- **Admin Dashboard:** `![Dashboard](static/images/screenshot-dashboard.png)` *(KPI cards, Enrollment Chart, Department Breakdown)*
- **Student Registration:** `![Add Student](static/images/screenshot-add-student.png)` *(Auto Student ID & Validation)*
- **Students Directory:** `![Students Table](static/images/screenshot-students.png)` *(Search, Filters, Pagination, CSV Export)*
- **Student Details:** `![Student Details](static/images/screenshot-details.png)` *(Printable Academic Profile)*
- **Department Management:** `![Departments](static/images/screenshot-departments.png)` *(Department Cards & Headcount Summary)*

---

## License

Developed as an **M.Sc Computer Science** full-stack portfolio project.
