
## 📋 Table of Contents

- [About](#-about)
- [Features](#-features)
- [Demo Credentials](#-demo-credentials)
- [Technology Stack](#-technology-stack)
- [Installation](#-installation)
- [Screenshots](#-screenshots)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)
- [Support](#-support)

---

## 🎯 About

**College ERP** is a comprehensive Enterprise Resource Planning system designed specifically for educational institutions. Built with Python and Django, this full-stack web application streamlines administrative tasks, student management, and staff operations in one unified platform.

### ✨ Why Choose This ERP?

- 🚀 **Modern Tech Stack** - Built with Django for robust performance
- 📊 **Data-Driven Insights** - Visual dashboards for performance tracking
- 👥 **Multi-Role Support** - Separate interfaces for Admin, Staff, and Students
- 🔒 **Secure** - Role-based access control and authentication
- 📱 **Responsive Design** - Works seamlessly on all devices

---

## 🚀 Features

### 👨‍💼 Admin Dashboard

<details>
<summary>Click to expand Admin features</summary>

- 📈 **Analytics Dashboard** - Overview charts for student/staff performance, courses, and subjects
- 👥 **Staff Management** - Complete CRUD operations for staff members
- 🎓 **Student Management** - Add, update, and delete student records
- 📚 **Course Management** - Organize and manage academic courses
- 📖 **Subject Management** - Handle subject assignments and details
- 📅 **Session Management** - Control academic sessions and terms
- ✅ **Attendance Monitoring** - View and track student attendance
- 💬 **Feedback System** - Review and respond to feedback from students/staff
- 🏖️ **Leave Management** - Approve or reject leave applications

</details>

### 👨‍🏫 Staff Portal

<details>
<summary>Click to expand Staff features</summary>

- 📊 **Performance Dashboard** - Track student progress and subject analytics
- ✏️ **Attendance Management** - Mark and update student attendance
- 📝 **Result Entry** - Add and modify student examination results
- 🏖️ **Leave Applications** - Apply for personal leave
- 💭 **Feedback Channel** - Send feedback to administration

</details>

### 🎓 Student Portal

<details>
<summary>Click to expand Student features</summary>

- 📊 **Personal Dashboard** - View attendance, results, and leave status
- 📅 **Attendance Tracking** - Monitor class attendance records
- 🎯 **Result Portal** - Access examination results and grades
- 🏖️ **Leave Requests** - Submit leave applications
- 💬 **Feedback System** - Provide feedback to HOD

</details>

---

### Login Details

| Role | Email | Password |
|------|-------|----------|
| 👨‍🎓 **Student** | `studentone@student.com` | `studentone` |
| 👨‍🏫 **Staff** | `staffone@staff.com` | `staffone` |

---

## 🛠️ Technology Stack

| Category | Technologies |
|----------|-------------|
| **Backend** | Python, Django Framework |
| **Frontend** | HTML5, CSS3, JavaScript, Bootstrap |
| **Database** | SQLite (Development), PostgreSQL (Production Ready) |
| **Authentication** | Django Auth, Google reCAPTCHA |
| **Deployment** | PythonAnywhere |

---

## 📥 Installation

### Prerequisites

Ensure you have the following installed:

- ✅ [Git](https://git-scm.com/) - Version control
- ✅ [Python 3.x](https://www.python.org/downloads/) - Programming language
- ✅ [pip](https://pip.pypa.io/en/stable/installing/) - Package manager


####  Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

####  Install Dependencies

```bash
pip install -r requirements.txt
```

####  Configure Settings

Open `settings.py` and update:

```python
ALLOWED_HOSTS = ['localhost', '127.0.0.1']
```

> ⚠️ **Security Note:** Never use `ALLOWED_HOSTS = ['*']` in production!

####  Database Setup

```bash
python manage.py migrate
python manage.py createsuperuser
```

Follow the prompts to create an admin account.

####  Run Development Server

```bash
# Windows
python manage.py runserver

# macOS/Linux
python3 manage.py runserver
```

🎉 **Success!** Visit `http://127.0.0.1:8000` in your browser

---

## 📸 Screenshots

![Demo Screenshot](docs/screenshots/Screenshot_04.png)
![Demo Screenshot](docs/screenshots/Screenshot_03.png)
![Demo Screenshot](docs/screenshots/Screenshot_01.png)
![Demo Screenshot](docs/screenshots/Screenshot_02.png)


---

### ✅ Completed Features

- [x] Multi-role authentication system
- [x] Complete CRUD operations for all entities
- [x] Attendance management system
- [x] Result management with CBVs
- [x] Leave application workflow
- [x] Feedback system
- [x] Email notifications
- [x] Google reCAPTCHA integration
- [x] Profile management for all roles
- [x] Dynamic dashboard analytics
- [x] Responsive design
- [x] Password reset functionality




