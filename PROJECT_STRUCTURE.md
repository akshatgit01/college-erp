# College ERP — Project Directory Structure & Architecture

This document describes the comprehensive project structure, component layout, and architectural layers of the **College ERP / Academic Management System** through **Phase 11B (Database → Backend → UI Verification & Complete Testing)**.

---

## 1. Directory Tree

```text
College-ERP/
│
├── backend/                              # Core Django backend system
│   ├── manage.py                         # Backend CLI script (delegates to settings)
│   ├── config/                           # Project configuration package
│   │   ├── __init__.py
│   │   ├── settings.py                   # Central settings (apps, DB, static, auth, sessions)
│   │   ├── urls.py                       # Root URL dispatcher
│   │   ├── asgi.py                       # ASGI entrypoint for async server deployment
│   │   └── wsgi.py                       # WSGI entrypoint for WSGI servers (Gunicorn)
│   │
│   └── apps/                             # Modular application packages
│       ├── __init__.py                   # Apps package marker
│       └── main_app/                     # Primary Academic ERP application
│           ├── migrations/               # Django database migration history
│           │   ├── __init__.py
│           │   ├── 0001_initial.py       # Core institutional tables
│           │   ├── 0002_auto_20260920_2057.py # Class & enrollment models
│           │   ├── 0003_assignment_studentsubmission.py # Assignment & submission models
│           │   ├── 0004_attendance_academic_class.py # Class-based attendance FK
│           │   ├── 0005_auto_20260920_2211.py # Attendance unique constraints
│           │   ├── 0006_notice.py        # College & class notices
│           │   ├── 0007_auto_20260921_0812.py # Notice indexes & pinning
│           │   └── 0008_assessment_studentmark.py # Assessments & student marks
│           ├── management/               # Custom Django management commands
│           │   ├── __init__.py
│           │   └── commands/
│           │       ├── __init__.py
│           │       ├── populate_demo_data.py   # Phase 10 demo baseline data generator
│           │       └── expand_phase11a_data.py # Phase 11A large dataset expansion command
│           ├── __init__.py
│           ├── admin.py                  # Django admin site model registrations
│           ├── apps.py                   # MainAppConfig configuration
│           ├── forms.py                  # Django ModelForms (AcademicClass, Assignment, Assessment, Notice, etc.)
│           ├── models.py                 # Core ORM models (Users, Classes, Attendance, Assignments, Notices, Marks)
│           ├── middleware.py             # LoginCheckMiddleWare for RBAC & role-based routing
│           ├── EmailBackend.py           # Custom email-based authentication backend
│           ├── EditResultView.py         # Class-based view for legacy result modifications
│           ├── views.py                  # Public authentication, shared notice views & media download handlers
│           ├── hod_views.py              # Administrator (HOD) portal views & metrics
│           ├── staff_views.py            # Faculty / Staff coursework, attendance, marks & class views
│           ├── student_views.py          # Student portal coursework, attendance, marks & workspace views
│           ├── urls.py                   # Main application URL routes & endpoint mappings
│           │
│           ├── tests.py                  # Phase 1–4 unit & integration test suite
│           ├── test_phase5_attendance.py # Phase 5 class attendance test suite
│           ├── test_phase6_notices.py    # Phase 6 college & class notice test suite
│           ├── test_phase7_marks.py      # Phase 7 assessment & marks grading test suite
│           ├── test_phase8_dashboard.py  # Phase 8 unified academic dashboard test suite
│           └── test_phase9_security_quality.py # Phase 9 security, IDOR & quality test suite
│
├── frontend/                             # User interface assets and presentation templates
│   ├── templates/                        # Django HTML templates
│   │   ├── base/                         # Master layout templates
│   │   │   ├── base.html                 # Master layout (navbar, theme toggle, sidebar layout)
│   │   │   ├── sidebar.html              # Responsive role-aware sidebar navigation
│   │   │   └── footer.html               # Standard footer component
│   │   │
│   │   ├── auth/                         # Authentication and password recovery templates
│   │   │   ├── login.html                # Unified login portal (Admin, Faculty, Student)
│   │   │   ├── password_reset_form.html
│   │   │   ├── password_reset_done.html
│   │   │   ├── password_reset_confirm.html
│   │   │   └── password_reset_complete.html
│   │   │
│   │   ├── hod/                          # HOD / Administrator portal templates
│   │   │   ├── home.html                 # Institutional administrative dashboard
│   │   │   ├── add_staff.html            # Faculty registration form
│   │   │   ├── manage_staff.html         # Faculty directory & management
│   │   │   ├── edit_staff.html           # Faculty profile modification
│   │   │   ├── add_student.html          # Student enrollment form
│   │   │   ├── manage_student.html       # Student directory & management
│   │   │   ├── edit_student.html         # Student profile modification
│   │   │   ├── add_course.html           # Course / Degree program creation
│   │   │   ├── manage_course.html        # Course list & management
│   │   │   ├── edit_course.html          # Course edit form
│   │   │   ├── add_subject.html          # Subject creation form
│   │   │   ├── manage_subject.html       # Subject list & management
│   │   │   ├── edit_subject.html         # Subject edit form
│   │   │   ├── add_session.html          # Academic session creation
│   │   │   ├── manage_session.html       # Academic session management
│   │   │   ├── edit_session.html         # Academic session edit
│   │   │   ├── admin_view_profile.html   # Admin profile viewer & updater
│   │   │   ├── admin_view_attendance.html # Institutional attendance overview
│   │   │   ├── student_leave.html        # Student leave request review
│   │   │   ├── staff_leave.html          # Faculty leave request review
│   │   │   ├── student_feedback.html     # Student feedback review & response
│   │   │   ├── staff_feedback.html       # Faculty feedback review & response
│   │   │   ├── student_notification.html # Push notifications to students
│   │   │   └── staff_notification.html   # Push notifications to faculty
│   │   │
│   │   ├── staff/                        # Faculty / Staff portal templates
│   │   │   ├── home.html                 # Faculty academic dashboard
│   │   │   ├── staff_take_attendance.html# Subject-based attendance marking (legacy)
│   │   │   ├── staff_update_attendance.html # Attendance modification tool (legacy)
│   │   │   ├── staff_add_result.html     # Direct marks upload form
│   │   │   ├── edit_student_result.html  # Marks revision tool
│   │   │   ├── staff_apply_leave.html    # Leave application form
│   │   │   ├── staff_feedback.html       # Feedback submission form
│   │   │   ├── staff_view_profile.html   # Faculty profile management
│   │   │   └── staff_view_notification.html # Notifications inbox
│   │   │
│   │   ├── student/                      # Student portal templates
│   │   │   ├── home.html                 # Student academic dashboard & coursework summary
│   │   │   ├── student_view_attendance.html # Overall attendance analytics
│   │   │   ├── student_view_result.html  # Examination result viewer
│   │   │   ├── student_apply_leave.html  # Leave application form
│   │   │   ├── student_feedback.html     # Feedback submission form
│   │   │   ├── student_view_profile.html # Student profile management
│   │   │   └── student_view_notification.html # Student notifications inbox
│   │   │
│   │   ├── class/                        # Academic Class Management templates (Phase 3)
│   │   │   ├── staff_create_class.html   # Faculty class creation with unique join code
│   │   │   ├── staff_my_classes.html     # Faculty class directory with quick stats
│   │   │   ├── staff_class_workspace.html# Faculty workspace (Coursework, Attendance, Marks, Notices, Roster)
│   │   │   ├── student_join_class.html   # Student join class form via join code
│   │   │   ├── student_my_classes.html   # Student enrolled classes grid
│   │   │   └── student_class_workspace.html # Student class workspace & coursework hub
│   │   │
│   │   ├── assignment/                   # Coursework & Assignment templates (Phase 4)
│   │   │   ├── staff_create_assignment.html # Faculty assignment creation with attachments
│   │   │   ├── staff_edit_assignment.html # Faculty assignment modification
│   │   │   ├── staff_assignment_submissions.html # Faculty submission tracking & review roster
│   │   │   └── student_view_assignment.html # Student assignment detail & solution submission
│   │   │
│   │   ├── attendance/                   # Class-Based Attendance templates (Phase 5)
│   │   │   ├── staff_class_take_attendance.html # Batch attendance marking for class roster
│   │   │   ├── staff_class_attendance_history.html # Historical session logs & percentage summaries
│   │   │   ├── staff_class_edit_attendance.html # Session attendance modification
│   │   │   └── student_class_attendance.html # Student class attendance timeline & percentage
│   │   │
│   │   ├── notice/                       # Notice & Announcement templates (Phase 6)
│   │   │   ├── admin_manage_notices.html # Administrator college notices manager
│   │   │   ├── admin_create_notice.html  # Create/edit college-wide notice form
│   │   │   ├── staff_notice_form.html    # Faculty class notice creation form
│   │   │   └── notice_detail.html        # Shared notice viewer with secure download
│   │   │
│   │   ├── marks/                        # Examination & Marks Grading templates (Phase 7)
│   │   │   ├── staff_class_marks.html    # Faculty assessment overview & class performance
│   │   │   ├── staff_assessment_form.html# Assessment creation & edit form
│   │   │   ├── staff_enter_marks.html    # Roster-wide marks & remarks grading sheet
│   │   │   └── student_class_marks.html  # Student read-only examination marks & feedback
│   │   │
│   │   ├── shared/                       # Shared reusable template snippets
│   │   │   └── form_template.html        # Standardized Bootstrap form renderer
│   │   │
│   │   └── registration/                 # Django authentication view overrides
│   │       ├── password_reset_form.html
│   │       ├── password_reset_done.html
│   │       ├── password_reset_confirm.html
│   │       └── password_reset_complete.html
│   │
│   └── static/                           # Client-side static assets
│       ├── css/                          # Stylesheets
│       │   └── erpnext-style.css         # Modern academic ERP stylesheet
│       ├── js/                           # Client JavaScript scripts
│       ├── images/                       # Graphical logos, avatars, and favicon
│       │   ├── favicon1.ico
│       │   └── AdminLTELogo.png
│       └── vendor/                       # Third-party frontend libraries
│           ├── bootstrap/                # Bootstrap framework
│           ├── fontawesome-free/         # FontAwesome icon library
│           ├── jquery/                   # jQuery core
│           ├── chart.js/                 # Chart.js charting library
│           └── adminlte/                 # AdminLTE dashboard components
│
├── database/                             # Database storage
│   └── development.sqlite3               # Active development SQLite database (Phase 11A expanded data)
│
├── media/                                # User and academic media storage
│   ├── assignments/                      # Faculty assignment resources & student submission files
│   └── notices/                          # Institutional circulars & notice attachments
│
├── documents/                            # Academic reports and project documentation
│   └── College_ERP_Major_Project_Synopsis.pdf # Official project synopsis
│
├── scratch/                              # Diagnostic, verification & audit test scripts
│   ├── audit_counts.py                   # Lightweight model count dumper
│   ├── audit_db.py                       # Ground-truth database baseline auditor
│   ├── test_dashboards_render.py         # Multi-role dashboard client render test
│   ├── validate_database_integrity.py    # Foreign-key & constraint validation script
│   ├── verify_data_integrity.py          # Data consistency & orphan detection script
│   ├── verify_phase11b_dataflow.py       # Phase 11B DB → Backend → Template dataflow audit
│   ├── verify_phase11b_security.py       # Phase 11B RBAC, IDOR & HTTP method audit
│   └── verify_phase11b_e2e.py            # Phase 11B complete E2E lifecycle simulation
│
├── static_collected/                     # Collected static assets for Whitenoise production serving
│
├── manage.py                             # Root Django CLI wrapper (auto-configures sys.path)
├── start_project.bat                     # Windows one-click startup script (auto-detects Python & venv)
├── Procfile                              # Deployment process configuration
├── requirements.txt                      # Python dependencies specification
├── .env.example                          # Environment variable configuration template
├── .gitignore                            # Version control exclusion rules
│
├── DEMO_CREDENTIALS.md                   # Full roster of demo accounts, personas & join codes
├── PROJECT_AUDIT.md                      # Comprehensive project audit report (Phases 1 & 2)
├── PHASE_2_TEST_REPORT.md                # Phase 2 test report
├── PHASE_3_TEST_REPORT.md                # Phase 3 test report (Academic Classes)
├── PHASE_4_TEST_REPORT.md                # Phase 4 test report (Assignments)
├── PHASE_5_TEST_REPORT.md                # Phase 5 test report (Attendance)
├── PHASE_6_TEST_REPORT.md                # Phase 6 test report (Notices)
├── PHASE_7_TEST_REPORT.md                # Phase 7 test report (Marks)
├── PHASE_8_TEST_REPORT.md                # Phase 8 test report (Dashboards)
├── PHASE_9_TEST_REPORT.md                # Phase 9 test report (Security & Quality)
├── PHASE_10_TEST_REPORT.md               # Phase 10 test report (Demo Baseline Data)
├── PHASE_11A_TEST_REPORT.md              # Phase 11A test report (Large Data Expansion)
├── PHASE_11B_TEST_REPORT.md              # Phase 11B test report (End-to-End Verification)
├── PROJECT_STRUCTURE.md                  # This file
└── README.md                             # Project overview & quickstart guide
```

---

## 2. Architectural Layers & Separation Principles

### A. Presentation Layer (`frontend/`)
- **`templates/`**: Organized strictly by academic module and role:
  - `hod/`, `staff/`, `student/`: Role dashboards, profile views, feedback, and leave management.
  - `class/`: Academic class lifecycle (creation, join codes, rosters, workspaces).
  - `assignment/`: Coursework definitions, deadline tracking, and submission file management.
  - `attendance/`: Session rosters, batch attendance marking, and historical tracking.
  - `notice/`: College circulars and class announcements with scoped permissions.
  - `marks/`: Examination assessments, grading sheets, and student grade reports.
- **`static/`**: Contains modular CSS, JavaScript, and third-party vendor libraries (Bootstrap, Chart.js, FontAwesome, AdminLTE).

### B. Controller & Routing Layer (`backend/apps/main_app/`)
- **`urls.py`**: Declares REST-style, semantic routes for all academic modules and role actions.
- **`views.py`**: Authentication handling, login/logout, session management, shared notice detail, and secure file downloads.
- **`hod_views.py`**: Administrative institutional overview, faculty/student CRUD, course/subject management, and college notices.
- **`staff_views.py`**: Faculty class workspaces, assignment creation, submission review, class attendance sessions, assessment creation, and marks grading.
- **`student_views.py`**: Student coursework submission, class enrollment, attendance tracking, marks inspection, and profile management.
- **`middleware.py` (`LoginCheckMiddleWare`)**: Enforces strict Role-Based Access Control (RBAC), intercepting unauthorized cross-role requests.

### C. Data & Model Layer (`backend/apps/main_app/models.py`)
Encapsulates 15 core database models with strict relational constraints:
1. **User & Identity:** `CustomUser`, `Admin`, `Staff`, `Student`.
2. **Curriculum Structure:** `Course`, `Subject`, `Session`.
3. **Academic Classes:** `AcademicClass` (with unique `join_code`), `ClassEnrollment` (`unique_together = ('academic_class', 'student')`).
4. **Assignments & Submissions:** `Assignment`, `StudentSubmission` (`unique_together = ('assignment', 'student')`).
5. **Attendance:** `Attendance` (with class and date uniqueness), `AttendanceReport` (`unique_together = ('attendance', 'student')`).
6. **Notices:** `Notice` (with `COLLEGE` and `CLASS` scopes, pinning, and attachment tracking).
7. **Marks:** `Assessment`, `StudentMark` (`unique_together = ('assessment', 'student')`).

### D. Persistence & Media Storage
- **`database/development.sqlite3`**: Active SQLite database containing the expanded Phase 11A dataset. `backend/config/settings.py` resolves `database/development.sqlite3` by default, with automatic fallback to root `db.sqlite3`.
- **`media/`**: Dedicated storage for user uploads, split cleanly into `media/assignments/` and `media/notices/`.

---

## 3. Execution Commands & Workflows

### Running Locally from Root
```bash
# Start Django development server (default: 127.0.0.1:8000)
python manage.py runserver 127.0.0.1:8000

# Apply database migrations
python manage.py migrate

# Create a new superuser
python manage.py createsuperuser

# Run system checks
python manage.py check
python manage.py makemigrations --check
```

### Running the Full Regression Test Suite
```bash
# Run all 195 unit and integration tests
python manage.py test main_app
```

### Running Verification & Audit Scripts
```bash
# Audit database counts against Phase 11A baseline
python scratch/audit_db.py

# Audit DB -> Backend -> Template data flow & calculations
python scratch/verify_phase11b_dataflow.py

# Audit RBAC, IDOR, CSRF, and destructive HTTP methods
python scratch/verify_phase11b_security.py

# Run complete Student, Faculty, and Admin End-to-End simulations
python scratch/verify_phase11b_e2e.py
```

### Windows One-Click Launch
Double-click `start_project.bat` from the root directory. It automatically:
1. Detects and activates your virtual environment (`venv`, `.venv`, or `env`).
2. Validates the Python installation and required dependencies.
3. Synchronizes database migrations.
4. Starts the development server at `http://127.0.0.1:8000/`.
5. Launches your default web browser to the login page.

---

## 4. Default Demonstration Accounts

| Role / Profile | Email Address | Password | Purpose & Scenario |
| :--- | :--- | :--- | :--- |
| **Super Administrator** | `admin@admin.com` | `admin` | Full institutional dashboard, faculty/student directories, global metrics |
| **Principal Office** | `principal@college.edu` | `admin` | Academic executive overview & institutional circulars |
| **Faculty (Heavy Workload)** | `prof.sharma@college.edu` | `Demo@Password123` | 4 classes, active submission queues, attendance sessions, assessments |
| **Faculty (Data Science)** | `prof.patel@college.edu` | `Demo@Password123` | 2 classes, balanced coursework & marks grading |
| **Faculty (Clean Empty State)**| `prof.iyer@college.edu` | `Demo@Password123` | 0 classes (verifies empty-state dashboard handling) |
| **Student (High Performer)** | `stu001@student.college.edu` | `Demo@Password123` | 97.7% attendance, high marks (89.1%), active submissions |
| **Student (Average)** | `stu009@student.college.edu` | `Demo@Password123` | 84.8% attendance, solid performance across classes |
| **Student (At-Risk)** | `stu026@student.college.edu` | `Demo@Password123` | 48.0% attendance, overdue coursework, 46.4% marks |
| **Student (Clean Empty State)**| `stu035@student.college.edu` | `Demo@Password123` | 0 classes (verifies clean empty student workspace) |
| **Legacy Staff** | `staffone@staff.com` | `staffone` | Legacy testing faculty account |
| **Legacy Student** | `studentone@student.com` | `studentone` | Legacy testing student account |

*For the complete roster of all 90 students, 74 faculty members, and academic class join codes, refer to [DEMO_CREDENTIALS.md](file:///d:/College-ERP-main/DEMO_CREDENTIALS.md).*
