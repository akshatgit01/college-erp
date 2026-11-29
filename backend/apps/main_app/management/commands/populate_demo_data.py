"""
Django Management Command: populate_demo_data
Populates a large, realistic, and interconnected demo dataset for College ERP Phase 10.

Usage:
    python manage.py populate_demo_data [--force-refresh]
"""

import os
import random
from datetime import datetime, date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from main_app.models import (
    CustomUser, Admin, Staff, Student, Course, Subject, Session,
    AcademicClass, ClassEnrollment, Assignment, StudentSubmission,
    Attendance, AttendanceReport, Notice, Assessment, StudentMark
)


MINIMAL_PDF_BYTES = b"""%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj
4 0 obj << /Length 58 >> stream
BT /F1 16 Tf 50 720 Td (College ERP - Official Academic Document) Tj ET
endstream
endobj
5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj
xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000266 00000 n 
0000000376 00000 n 
trailer << /Size 6 /Root 1 0 R >>
startxref
455
%%EOF
"""

SAMPLE_TXT_CONTENT = """============================================================
COLLEGE ERP - DEMO ACADEMIC ATTACHMENT
============================================================
Course / Program: B.Tech Computer Science & Engineering
Document Type: Official Academic Reference Material
Status: Active & Verified
Instructions:
Please review the contents of this syllabus and submission guidelines
thoroughly before the scheduled assessment deadline.
============================================================
"""


class Command(BaseCommand):
    help = "Populates realistic, interconnected demo dataset for College ERP Phase 10."

    def add_arguments(self, parser):
        parser.add_argument(
            '--force-refresh',
            action='store_true',
            help='Forces refreshing/overwriting generated sample files on disk',
        )

    def _create_sample_file(self, rel_path, is_pdf=True):
        media_root = settings.MEDIA_ROOT
        full_path = os.path.join(media_root, rel_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        if not os.path.exists(full_path):
            with open(full_path, 'wb' if is_pdf else 'w') as f:
                if is_pdf:
                    f.write(MINIMAL_PDF_BYTES)
                else:
                    f.write(SAMPLE_TXT_CONTENT)
        return rel_path

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Starting Phase 10 Demo Data Population..."))
        now = timezone.now()
        today = now.date()

        # ----------------------------------------------------
        # 1. ACADEMIC SESSIONS
        # ----------------------------------------------------
        session_current, _ = Session.objects.get_or_create(
            start_year=date(2023, 8, 1),
            end_year=date(2027, 6, 30),
        )
        self.stdout.write(f"[1/13] Academic Sessions verified. Active session: {session_current}")

        # ----------------------------------------------------
        # 2. COURSES / PROGRAMS (Preserve existing 7 courses)
        # ----------------------------------------------------
        course_names = [
            "Computer Science & Engineering",
            "Information Technology",
            "Data Science & Algorithms",
            "IoT & Cyber Security",
            "Electrical Engineering",
            "Mechanical Engineering",
            "Civil Engineering",
        ]
        courses = {}
        for cname in course_names:
            c, _ = Course.objects.get_or_create(name=cname)
            courses[cname] = c
        self.stdout.write(f"[2/13] Courses verified: {Course.objects.count()} total courses.")

        # ----------------------------------------------------
        # 3. FACULTY / STAFF PROFILES (Target: 30-40 total)
        # ----------------------------------------------------
        # Define 34 new fictional faculty members
        faculty_roster = [
            # Heavy workload (3-5 classes)
            ("Rajesh", "Sharma", "prof.sharma@college.edu", "M", "CSE Department, Block A", "Computer Science & Engineering"),
            ("Sunita", "Verma", "prof.verma@college.edu", "F", "IT Department, Block B", "Information Technology"),
            ("Amit", "Patel", "prof.patel@college.edu", "M", "Data Science Lab, Block C", "Data Science & Algorithms"),
            ("Neha", "Singh", "prof.singh@college.edu", "F", "Cybersecurity Research Wing", "IoT & Cyber Security"),
            # Normal workload (1-2 classes)
            ("Vikram", "Gupta", "prof.gupta@college.edu", "M", "Systems & OS Lab, Block A", "Computer Science & Engineering"),
            ("Priya", "Reddy", "prof.reddy@college.edu", "F", "Networks Lab, Block B", "Information Technology"),
            ("Suresh", "Nair", "prof.nair@college.edu", "M", "Electrical Dept, Block D", "Electrical Engineering"),
            ("Ananya", "Sen", "prof.sen@college.edu", "F", "Theory of Computation Lab", "Computer Science & Engineering"),
            ("Manoj", "Das", "prof.das@college.edu", "M", "Mechanical Dept, Block E", "Mechanical Engineering"),
            ("Deepa", "Rao", "prof.rao@college.edu", "F", "Civil Engineering Dept, Block F", "Civil Engineering"),
            # Light / New / Departmental faculty (0 active classes for clean empty states)
            ("Meenakshi", "Iyer", "prof.iyer@college.edu", "F", "Algorithms Research Group", "Computer Science & Engineering"),
            ("Kavita", "Kulkarni", "prof.kulkarni@college.edu", "F", "Data Analytics Center", "Data Science & Algorithms"),
            ("Siddharth", "Joshi", "prof.joshi@college.edu", "M", "Information Security Cell", "IoT & Cyber Security"),
            ("Alok", "Mishra", "prof.mishra@college.edu", "M", "VLSI & Embedded Systems", "Electrical Engineering"),
            ("Pooja", "Chopra", "prof.chopra@college.edu", "F", "Software Engineering Group", "Information Technology"),
            ("Rakesh", "Bansal", "prof.bansal@college.edu", "M", "Thermal Engineering Lab", "Mechanical Engineering"),
            ("Sneha", "Mukherjee", "prof.mukherjee@college.edu", "F", "Structural Engineering Lab", "Civil Engineering"),
            ("Harish", "Bhatt", "prof.bhatt@college.edu", "M", "Cloud & Virtualization Cell", "Computer Science & Engineering"),
            ("Swati", "Deshmukh", "prof.deshmukh@college.edu", "F", "Machine Learning Lab", "Data Science & Algorithms"),
            ("Gaurav", "Saxena", "prof.saxena@college.edu", "M", "Applied Cryptography Group", "IoT & Cyber Security"),
            ("Ritu", "Pandey", "prof.pandey@college.edu", "F", "Microprocessors Lab", "Electrical Engineering"),
            ("Mohit", "Chauhan", "prof.chauhan@college.edu", "M", "Robotics & Automation Lab", "Mechanical Engineering"),
            ("Naveen", "Kumar", "prof.kumar@college.edu", "M", "Geotechnical Engineering Lab", "Civil Engineering"),
            ("Bhavna", "Menon", "prof.menon@college.edu", "F", "High Performance Computing", "Computer Science & Engineering"),
            ("Kunal", "Kapoor", "prof.kapoor@college.edu", "M", "Distributed Systems Group", "Information Technology"),
            ("Divya", "Narayanan", "prof.narayanan@college.edu", "F", "Computer Vision Research", "Data Science & Algorithms"),
            ("Abhishek", "Tiwari", "prof.tiwari@college.edu", "M", "Digital Forensics Cell", "IoT & Cyber Security"),
            ("Preeti", "Sethi", "prof.sethi@college.edu", "F", "Power Electronics Lab", "Electrical Engineering"),
            ("Tarun", "Malhotra", "prof.malhotra@college.edu", "M", "CAD/CAM Design Studio", "Mechanical Engineering"),
            ("Shweta", "Bhardwaj", "prof.bhardwaj@college.edu", "F", "Environmental Engineering", "Civil Engineering"),
            ("Arun", "Venkatesh", "prof.venkatesh@college.edu", "M", "Formal Methods Lab", "Computer Science & Engineering"),
            ("Tanvi", "Sood", "prof.sood@college.edu", "F", "Natural Language Processing", "Data Science & Algorithms"),
            ("Nitin", "Aggarwal", "prof.aggarwal@college.edu", "M", "Mobile Computing Lab", "Information Technology"),
            ("Smita", "Rathore", "prof.rathore@college.edu", "F", "Wireless Sensor Networks", "IoT & Cyber Security"),
        ]

        faculty_staff_map = {}
        for fname, lname, email, gender, addr, crs_name in faculty_roster:
            user = CustomUser.objects.filter(email=email).first()
            if not user:
                user = CustomUser.objects.create_user(
                    email=email,
                    password="Demo@Password123",
                    user_type=2,
                    first_name=fname,
                    last_name=lname,
                    gender=gender,
                    address=addr
                )
            # Ensure staff profile has correct course
            if hasattr(user, 'staff'):
                staff_profile = user.staff
                staff_profile.course = courses[crs_name]
                staff_profile.save()
                faculty_staff_map[email] = staff_profile

        # Also register existing staff members
        for s in Staff.objects.all():
            if s.admin.email not in faculty_staff_map:
                faculty_staff_map[s.admin.email] = s

        self.stdout.write(f"[3/13] Faculty / Staff populated: {Staff.objects.count()} total staff records.")

        # ----------------------------------------------------
        # 4. SUBJECTS (Target: 15-25 total)
        # ----------------------------------------------------
        subject_specs = [
            ("Web Technologies & Full Stack", "Information Technology", "prof.verma@college.edu"),
            ("Cloud Computing & DevOps", "Information Technology", "prof.verma@college.edu"),
            ("Machine Learning Foundations", "Data Science & Algorithms", "prof.patel@college.edu"),
            ("Artificial Intelligence & Expert Systems", "Data Science & Algorithms", "prof.patel@college.edu"),
            ("Cybersecurity & Network Defense", "IoT & Cyber Security", "prof.singh@college.edu"),
            ("Operating Systems Architecture", "Computer Science & Engineering", "prof.gupta@college.edu"),
            ("Computer Networks & Protocols", "Information Technology", "prof.reddy@college.edu"),
            ("Digital Signal Processing", "Electrical Engineering", "prof.nair@college.edu"),
            ("Advanced Algorithms Seminar", "Computer Science & Engineering", "prof.sen@college.edu"),
            ("Compiler Design & Analysis", "Computer Science & Engineering", "prof.sharma@college.edu"),
            ("Software Engineering & Agile", "Information Technology", "prof.verma@college.edu"),
            ("Big Data Analytics", "Data Science & Algorithms", "prof.patel@college.edu"),
            ("IoT Architecture & Protocols", "IoT & Cyber Security", "prof.singh@college.edu"),
            ("Embedded Systems Programming", "Electrical Engineering", "prof.nair@college.edu"),
            ("Applied Natural Language Processing", "Data Science & Algorithms", "prof.patel@college.edu"),
        ]

        subjects = {}
        for sname, crs_name, staff_email in subject_specs:
            sub = Subject.objects.filter(name=sname).first()
            staff_obj = faculty_staff_map.get(staff_email, list(faculty_staff_map.values())[0])
            if not sub:
                sub = Subject.objects.create(
                    name=sname,
                    course=courses[crs_name],
                    staff=staff_obj
                )
            subjects[sname] = sub

        for sub in Subject.objects.all():
            subjects[sub.name] = sub
        self.stdout.write(f"[4/13] Subjects populated: {Subject.objects.count()} total subjects.")

        # ----------------------------------------------------
        # 5. STUDENTS (Target: 40 total, STU001 to STU035 new)
        # ----------------------------------------------------
        student_profiles_data = [
            # High Performers (STU001 - STU008)
            ("Aarav", "Sharma", "stu001@student.college.edu", "M", "Hostel 1, Room 101", "Computer Science & Engineering", "HIGH"),
            ("Diya", "Patel", "stu002@student.college.edu", "F", "Hostel 2, Room 204", "Computer Science & Engineering", "HIGH"),
            ("Rohan", "Mehta", "stu003@student.college.edu", "M", "City Residence, Sector 14", "Information Technology", "HIGH"),
            ("Ananya", "Iyer", "stu004@student.college.edu", "F", "Hostel 2, Room 112", "Data Science & Algorithms", "HIGH"),
            ("Ishaan", "Joshi", "stu005@student.college.edu", "M", "Hostel 3, Room 305", "IoT & Cyber Security", "HIGH"),
            ("Tanvi", "Verma", "stu006@student.college.edu", "F", "City Residence, Green Park", "Computer Science & Engineering", "HIGH"),
            ("Aditya", "Rao", "stu007@student.college.edu", "M", "Hostel 1, Room 209", "Information Technology", "HIGH"),
            ("Sneha", "Kulkarni", "stu008@student.college.edu", "F", "Hostel 2, Room 308", "Data Science & Algorithms", "HIGH"),
            # Average Performers (STU009 - STU025)
            ("Kavya", "Nair", "stu009@student.college.edu", "F", "Hostel 2, Room 102", "Computer Science & Engineering", "AVERAGE"),
            ("Kunal", "Bansal", "stu010@student.college.edu", "M", "Hostel 3, Room 114", "Computer Science & Engineering", "AVERAGE"),
            ("Pooja", "Chauhan", "stu011@student.college.edu", "F", "City Residence, Sector 21", "Information Technology", "AVERAGE"),
            ("Varun", "Deshmukh", "stu012@student.college.edu", "M", "Hostel 1, Room 315", "Information Technology", "AVERAGE"),
            ("Ritu", "Saxena", "stu013@student.college.edu", "F", "Hostel 2, Room 218", "Data Science & Algorithms", "AVERAGE"),
            ("Gaurav", "Mishra", "stu014@student.college.edu", "M", "Hostel 3, Room 220", "Data Science & Algorithms", "AVERAGE"),
            ("Bhavna", "Pandey", "stu015@student.college.edu", "F", "City Residence, South Ext", "IoT & Cyber Security", "AVERAGE"),
            ("Naveen", "Gupta", "stu016@student.college.edu", "M", "Hostel 1, Room 122", "IoT & Cyber Security", "AVERAGE"),
            ("Shweta", "Chopra", "stu017@student.college.edu", "F", "Hostel 2, Room 325", "Electrical Engineering", "AVERAGE"),
            ("Harish", "Malhotra", "stu018@student.college.edu", "M", "Hostel 3, Room 128", "Electrical Engineering", "AVERAGE"),
            ("Megha", "Bhatt", "stu019@student.college.edu", "F", "City Residence, Model Town", "Computer Science & Engineering", "AVERAGE"),
            ("Siddharth", "Reddy", "stu020@student.college.edu", "M", "Hostel 1, Room 231", "Computer Science & Engineering", "AVERAGE"),
            ("Divya", "Sen", "stu021@student.college.edu", "F", "Hostel 2, Room 134", "Information Technology", "AVERAGE"),
            ("Tarun", "Aggarwal", "stu022@student.college.edu", "M", "Hostel 3, Room 236", "Information Technology", "AVERAGE"),
            ("Preeti", "Sood", "stu023@student.college.edu", "F", "City Residence, Civil Lines", "Data Science & Algorithms", "AVERAGE"),
            ("Abhishek", "Venkatesh", "stu024@student.college.edu", "M", "Hostel 1, Room 340", "Data Science & Algorithms", "AVERAGE"),
            ("Swati", "Tiwari", "stu025@student.college.edu", "F", "Hostel 2, Room 242", "IoT & Cyber Security", "AVERAGE"),
            # At-Risk Students (STU026 - STU031)
            ("Alok", "Choudhury", "stu026@student.college.edu", "M", "Hostel 3, Room 105", "Computer Science & Engineering", "AT_RISK"),
            ("Kriti", "Bhardwaj", "stu027@student.college.edu", "F", "Hostel 2, Room 107", "Computer Science & Engineering", "AT_RISK"),
            ("Mohit", "Rathore", "stu028@student.college.edu", "M", "Hostel 1, Room 108", "Information Technology", "AT_RISK"),
            ("Nidhi", "Goyal", "stu029@student.college.edu", "F", "City Residence, Vikas Marg", "Data Science & Algorithms", "AT_RISK"),
            ("Rajiv", "Menon", "stu030@student.college.edu", "M", "Hostel 3, Room 110", "IoT & Cyber Security", "AT_RISK"),
            ("Sanjana", "Seth", "stu031@student.college.edu", "F", "Hostel 2, Room 111", "Electrical Engineering", "AT_RISK"),
            # Partially Active (STU032 - STU033)
            ("Karan", "Kapoor", "stu032@student.college.edu", "M", "Day Scholar, Sector 5", "Computer Science & Engineering", "PARTIAL"),
            ("Isha", "Dubey", "stu033@student.college.edu", "F", "Day Scholar, Sector 8", "Information Technology", "PARTIAL"),
            # Minimal / New Students (STU034 - STU035)
            ("Pranav", "Nambiar", "stu034@student.college.edu", "M", "Newly Admitted, Campus Hostel", "Computer Science & Engineering", "MINIMAL"),
            ("Anushka", "Tripathi", "stu035@student.college.edu", "F", "Newly Admitted, Day Scholar", "Information Technology", "MINIMAL"),
        ]

        students_map = {}  # email -> (student_obj, profile_type)
        for fname, lname, email, gender, addr, crs_name, ptype in student_profiles_data:
            user = CustomUser.objects.filter(email=email).first()
            if not user:
                user = CustomUser.objects.create_user(
                    email=email,
                    password="Demo@Password123",
                    user_type=3,
                    first_name=fname,
                    last_name=lname,
                    gender=gender,
                    address=addr
                )
            if hasattr(user, 'student'):
                student_profile = user.student
                student_profile.course = courses[crs_name]
                student_profile.session = session_current
                student_profile.save()
                students_map[email] = (student_profile, ptype)

        # Also register existing students
        for st in Student.objects.all():
            if st.admin.email not in students_map:
                students_map[st.admin.email] = (st, "AVERAGE")

        self.stdout.write(f"[5/13] Students populated: {Student.objects.count()} total students.")

        # ----------------------------------------------------
        # 6. ACADEMIC CLASSES (Target: 15-25 total)
        # ----------------------------------------------------
        class_definitions = [
            # Heavily populated classes (24-28 students)
            {
                "name": "Data Structures & Algorithms - Sec A",
                "course": courses["Computer Science & Engineering"],
                "subject": subjects.get("Data Structures"),
                "staff": faculty_staff_map["prof.sharma@college.edu"],
                "semester": "Semester 3",
                "section": "Section A",
                "join_code": "DSA3-SECA",
                "description": "Core computer science fundamentals: linear and non-linear data structures, algorithm efficiency, and tree/graph operations.",
                "size": 28,
            },
            {
                "name": "Data Structures & Algorithms - Sec B",
                "course": courses["Computer Science & Engineering"],
                "subject": subjects.get("Data Structures"),
                "staff": faculty_staff_map["prof.sharma@college.edu"],
                "semester": "Semester 3",
                "section": "Section B",
                "join_code": "DSA3-SECB",
                "description": "Section B: In-depth exploration of memory layouts, recursion, sorting, and binary trees.",
                "size": 26,
            },
            {
                "name": "Database Management Systems - Sec A",
                "course": courses["Computer Science & Engineering"],
                "subject": subjects.get("DBMS"),
                "staff": faculty_staff_map["prof.sharma@college.edu"],
                "semester": "Semester 4",
                "section": "Section A",
                "join_code": "DBMS-SECA",
                "description": "Relational schema design, SQL querying, normalization principles, transaction management, and indexing.",
                "size": 28,
            },
            {
                "name": "Web Technologies & Full Stack - Sec A",
                "course": courses["Information Technology"],
                "subject": subjects.get("Web Technologies & Full Stack"),
                "staff": faculty_staff_map["prof.verma@college.edu"],
                "semester": "Semester 5",
                "section": "Section A",
                "join_code": "WEBT-SECA",
                "description": "Full-stack web application engineering, RESTful APIs, client-side frameworks, and responsive design systems.",
                "size": 25,
            },
            {
                "name": "Cloud Computing & DevOps - Sec A",
                "course": courses["Information Technology"],
                "subject": subjects.get("Cloud Computing & DevOps"),
                "staff": faculty_staff_map["prof.verma@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "CLD6-SECA",
                "description": "Containerization with Docker, CI/CD orchestration, infrastructure as code, and cloud microservices.",
                "size": 24,
            },
            {
                "name": "Machine Learning Foundations - Sec A",
                "course": courses["Data Science & Algorithms"],
                "subject": subjects.get("Machine Learning Foundations"),
                "staff": faculty_staff_map["prof.patel@college.edu"],
                "semester": "Semester 5",
                "section": "Section A",
                "join_code": "MLF5-SECA",
                "description": "Supervised and unsupervised learning, model evaluation, gradient descent, neural networks, and scikit-learn.",
                "size": 26,
            },
            {
                "name": "Artificial Intelligence & Expert Systems",
                "course": courses["Data Science & Algorithms"],
                "subject": subjects.get("Artificial Intelligence & Expert Systems"),
                "staff": faculty_staff_map["prof.patel@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "AI60-SECA",
                "description": "Search algorithms, knowledge representation, game-playing minimax, probabilistic reasoning, and agent architectures.",
                "size": 24,
            },
            {
                "name": "Cybersecurity & Network Defense - Sec A",
                "course": courses["IoT & Cyber Security"],
                "subject": subjects.get("Cybersecurity & Network Defense"),
                "staff": faculty_staff_map["prof.singh@college.edu"],
                "semester": "Semester 5",
                "section": "Section A",
                "join_code": "CYB5-SECA",
                "description": "Cryptographic protocols, penetration testing fundamentals, packet auditing, firewalls, and vulnerability mitigation.",
                "size": 22,
            },
            # Medium / normal classes
            {
                "name": "Operating Systems Architecture - Sec A",
                "course": courses["Computer Science & Engineering"],
                "subject": subjects.get("Operating Systems Architecture"),
                "staff": faculty_staff_map["prof.gupta@college.edu"],
                "semester": "Semester 4",
                "section": "Section A",
                "join_code": "OSA4-SECA",
                "description": "Kernel architecture, process scheduling, concurrency primitives, virtual memory management, and file systems.",
                "size": 25,
            },
            {
                "name": "Computer Networks & Protocols - Sec A",
                "course": courses["Information Technology"],
                "subject": subjects.get("Computer Networks & Protocols"),
                "staff": faculty_staff_map["prof.reddy@college.edu"],
                "semester": "Semester 5",
                "section": "Section A",
                "join_code": "CNP5-SECA",
                "description": "OSI/TCP-IP models, subnetting, socket programming, routing algorithms, transport layer congestion control.",
                "size": 24,
            },
            {
                "name": "Digital Signal Processing - Sec A",
                "course": courses["Electrical Engineering"],
                "subject": subjects.get("Digital Signal Processing"),
                "staff": faculty_staff_map["prof.nair@college.edu"],
                "semester": "Semester 4",
                "section": "Section A",
                "join_code": "DSP4-SECA",
                "description": "Discrete-time signals and systems, Z-transforms, FFT algorithms, digital filter design and spectral analysis.",
                "size": 15,
            },
            # Small cohort class (3 students)
            {
                "name": "Advanced Algorithms Seminar - Honors",
                "course": courses["Computer Science & Engineering"],
                "subject": subjects.get("Advanced Algorithms Seminar"),
                "staff": faculty_staff_map["prof.sen@college.edu"],
                "semester": "Semester 7",
                "section": "Honors",
                "join_code": "ALGO-HONR",
                "description": "Selected topics in advanced graph algorithms, randomized techniques, NP-completeness, and approximation.",
                "size": 3,
            },
            # Active class with no students (empty state testing)
            {
                "name": "Emerging Tech Forum - Research Track",
                "course": courses["Computer Science & Engineering"],
                "subject": subjects.get("Compiler Design & Analysis"),
                "staff": faculty_staff_map["prof.sharma@college.edu"],
                "semester": "Semester 8",
                "section": "Research",
                "join_code": "EMRG-TECH",
                "description": "Open seminar on cutting-edge research topics. Currently accepting initial student proposals.",
                "size": 0,
            }
        ]

        active_classes = []
        for cdef in class_definitions:
            ac = AcademicClass.objects.filter(join_code=cdef["join_code"]).first()
            if not ac:
                ac = AcademicClass.objects.create(
                    name=cdef["name"],
                    course=cdef["course"],
                    subject=cdef["subject"],
                    session=session_current,
                    semester=cdef["semester"],
                    section=cdef["section"],
                    staff=cdef["staff"],
                    join_code=cdef["join_code"],
                    description=cdef["description"]
                )
            active_classes.append((ac, cdef["size"]))

        self.stdout.write(f"[6/13] Academic Classes populated: {AcademicClass.objects.count()} total classes.")

        # ----------------------------------------------------
        # 7. CLASS ENROLLMENTS (Target: 250-400 total)
        # ----------------------------------------------------
        # Deterministically order students so high, average, at-risk are distributed
        all_students_list = [st_tuple[0] for st_tuple in students_map.values()]
        # Exclude minimal activity students STU034, STU035 from most classes to test empty state
        active_student_pool = [st for st in all_students_list if st.admin.email not in ("stu034@student.college.edu", "stu035@student.college.edu")]

        for ac, target_size in active_classes:
            if target_size == 0:
                continue
            
            # Select cohort for this class
            # Rotate or slice deterministically
            cohort = active_student_pool[:target_size]
            for st in cohort:
                ClassEnrollment.objects.get_or_create(
                    academic_class=ac,
                    student=st,
                    defaults={'is_active': True}
                )

        # Enroll STU034 into just 1 class (DSP or AdvAlgo) for minimal state
        stu034 = CustomUser.objects.filter(email="stu034@student.college.edu").first()
        if stu034 and hasattr(stu034, 'student'):
            dsp_class = active_classes[10][0] # DSP
            ClassEnrollment.objects.get_or_create(
                academic_class=dsp_class,
                student=stu034.student,
                defaults={'is_active': True}
            )

        self.stdout.write(f"[7/13] Class Enrollments populated: {ClassEnrollment.objects.count()} total enrollments.")

        # ----------------------------------------------------
        # 8. ATTACHMENTS REPOSITORY (Representative Academic Files)
        # ----------------------------------------------------
        sample_attachments = {
            "dsa_syllabus.pdf": self._create_sample_file("assignments/resources/dsa_syllabus_2024.pdf", is_pdf=True),
            "dbms_schema.pdf": self._create_sample_file("assignments/resources/dbms_schema_sample.pdf", is_pdf=True),
            "webtech_spec.pdf": self._create_sample_file("assignments/resources/webtech_assignment_specs.pdf", is_pdf=True),
            "cloud_docker.pdf": self._create_sample_file("assignments/resources/cloud_docker_guide.pdf", is_pdf=True),
            "ml_notes.pdf": self._create_sample_file("assignments/resources/ml_regression_notes.pdf", is_pdf=True),
            "cyber_lab.pdf": self._create_sample_file("assignments/resources/cyber_wireshark_manual.pdf", is_pdf=True),
            "os_sched.pdf": self._create_sample_file("assignments/resources/os_scheduling_algorithms.pdf", is_pdf=True),
            "cn_subnet.pdf": self._create_sample_file("assignments/resources/cn_subnetting_cheatsheet.pdf", is_pdf=True),
            "academic_cal.pdf": self._create_sample_file("notices/attachments/academic_calendar_2024_25.pdf", is_pdf=True),
            "midterm_sched.pdf": self._create_sample_file("notices/attachments/midterm_exam_timetable.pdf", is_pdf=True),
            "hackathon.pdf": self._create_sample_file("notices/attachments/hackathon_guidelines_2024.pdf", is_pdf=True),
            "placement.pdf": self._create_sample_file("notices/attachments/placement_cell_circular.pdf", is_pdf=True),
            "sub_stu001.pdf": self._create_sample_file("assignments/submissions/stu001_dsa_linkedlist.pdf", is_pdf=True),
            "sub_stu002.pdf": self._create_sample_file("assignments/submissions/stu002_dbms_solution.pdf", is_pdf=True),
            "sub_stu003.pdf": self._create_sample_file("assignments/submissions/stu003_webtech_project.pdf", is_pdf=True),
            "sub_stu004.pdf": self._create_sample_file("assignments/submissions/stu004_ml_notebook.pdf", is_pdf=True),
            "sub_stu005.pdf": self._create_sample_file("assignments/submissions/stu005_cyber_report.pdf", is_pdf=True),
            "sub_doc1.txt": self._create_sample_file("assignments/submissions/stu010_code_summary.txt", is_pdf=False),
            "sub_doc2.txt": self._create_sample_file("assignments/submissions/stu026_partial_submission.txt", is_pdf=False),
            "exam_rules.pdf": self._create_sample_file("notices/attachments/examination_hall_rules.pdf", is_pdf=True),
        }
        self.stdout.write(f"[8/13] Representative attachments generated ({len(sample_attachments)} files).")

        # ----------------------------------------------------
        # 9. ASSIGNMENTS (Target: 60-100 total)
        # ----------------------------------------------------
        # Generate 5-6 assignments per major academic class
        assignment_templates = [
            # DSA Sec A
            ("DSA3-SECA", "Assignment 1: Singly and Doubly Linked List Operations",
             "Implement complete pointer-based singly and doubly linked list data structures with insert, delete, search, and reverse methods.",
             -35, "dsa_syllabus.pdf"),
            ("DSA3-SECA", "Assignment 2: Stack & Queue Applications",
             "Implement an arithmetic expression parser converting infix to postfix notation and evaluating using an array-backed stack.",
             -25, None),
            ("DSA3-SECA", "Assignment 3: Binary Search Tree Balancing & Traversals",
             "Construct a BST and write functions for in-order, pre-order, post-order, and level-order traversals with height calculation.",
             -14, None),
            ("DSA3-SECA", "Assignment 4: Dijkstra & Graph Shortest Path",
             "Implement adjacency list representation and Dijkstra's algorithm for single-source shortest paths on weighted directed graphs.",
             -3, None),
            ("DSA3-SECA", "Assignment 5: Dynamic Programming Knapsack Problem",
             "Formulate 0/1 Knapsack problem using memoization and dynamic programming table. Analyze time and space complexity.",
             8, None),

            # DSA Sec B
            ("DSA3-SECB", "Assignment 1: Dynamic Arrays and Memory Allocation",
             "Implement a resizable dynamic array in C++ with exponential growth and amortized O(1) append performance.",
             -32, "dsa_syllabus.pdf"),
            ("DSA3-SECB", "Assignment 2: Circular Queues & Deque Implementation",
             "Design and simulate a ring buffer queue with wraparound index arithmetic and boundary condition handling.",
             -20, None),
            ("DSA3-SECB", "Assignment 3: Heap Sort & Priority Queues",
             "Implement max-heap and min-heap data structures and demonstrate heap sort with benchmark comparisons.",
             -10, None),
            ("DSA3-SECB", "Assignment 4: Red-Black Tree Verification",
             "Write verification routines to check tree balancing invariants, black-height consistency, and node color rules.",
             -2, None),
            ("DSA3-SECB", "Assignment 5: Graph Cycle Detection with DFS",
             "Detect back-edges and cycles in directed graphs using 3-color depth first search traversal.",
             10, None),

            # DBMS Sec A
            ("DBMS-SECA", "Assignment 1: Relational Algebra & Complex SQL Queries",
             "Write SQL queries involving multi-table INNER and LEFT JOINs, aggregate grouping, HAVING clauses, and correlated subqueries.",
             -40, "dbms_schema.pdf"),
            ("DBMS-SECA", "Assignment 2: Conceptual Schema & ER Modeling",
             "Design an entity-relationship diagram for a hospital management system including cardinality constraints and weak entity sets.",
             -28, None),
            ("DBMS-SECA", "Assignment 3: Normalization up to BCNF",
             "Decompose non-normalized relation schemas into 1NF, 2NF, 3NF, and Boyce-Codd Normal Form with dependency preservation checks.",
             -16, None),
            ("DBMS-SECA", "Assignment 4: ACID Transactions & Concurrency Control",
             "Simulate Two-Phase Locking (2PL) and identify phantom reads, non-repeatable reads, and deadlock resolution strategies.",
             -4, None),
            ("DBMS-SECA", "Assignment 5: B-Tree & Hash Index Optimization",
             "Benchmark query execution plans before and after composite indexing on high-cardinality foreign key columns.",
             7, None),

            # Web Technologies Sec A
            ("WEBT-SECA", "Assignment 1: Responsive Layout with Semantic HTML & Modern CSS",
             "Build a fully responsive university portal homepage using CSS Grid, Flexbox, media queries, and accessible HTML5 semantics.",
             -38, "webtech_spec.pdf"),
            ("WEBT-SECA", "Assignment 2: Asynchronous JavaScript & RESTful Consumption",
             "Create an interactive data table with live debounced search, client-side pagination, and Fetch API communication.",
             -24, None),
            ("WEBT-SECA", "Assignment 3: Single Page Application Architecture",
             "Build a client-side routed SPA with state management and dynamic view mounting.",
             -12, None),
            ("WEBT-SECA", "Assignment 4: Token Authentication & Security Headers",
             "Implement secure session authentication with CSRF tokens, secure cookies, and password hashing guards.",
             -1, None),
            ("WEBT-SECA", "Assignment 5: Full Stack CRUD Application Capstone",
             "Deploy a complete end-to-end full stack web application with relational database persistence and test coverage.",
             12, None),

            # Cloud Computing Sec A
            ("CLD6-SECA", "Assignment 1: Multi-Stage Dockerfile Optimization",
             "Package a Python web application using minimal alpine multi-stage Docker build producing a sub-100MB production image.",
             -36, "cloud_docker.pdf"),
            ("CLD6-SECA", "Assignment 2: CI/CD Automated Testing Pipeline",
             "Write a pipeline configuration running linting, database migrations, unit tests, and artifact publishing.",
             -22, None),
            ("CLD6-SECA", "Assignment 3: Kubernetes Pod & Service Orchestration",
             "Author declarative YAML manifests for Deployment, ClusterIP Service, and Horizontal Pod Autoscaler.",
             -9, None),
            ("CLD6-SECA", "Assignment 4: Infrastructure as Code with Terraform",
             "Define virtual private cloud, public subnets, security groups, and compute instances using modular HCL code.",
             5, None),

            # Machine Learning Sec A
            ("MLF5-SECA", "Assignment 1: Linear & Logistic Regression from Scratch",
             "Implement batch gradient descent, cost function computation, and regularization without using high-level ML libraries.",
             -42, "ml_notes.pdf"),
            ("MLF5-SECA", "Assignment 2: Decision Trees & Information Gain",
             "Implement Shannon entropy, Gini impurity, and recursive tree splitting algorithms on classification datasets.",
             -26, None),
            ("MLF5-SECA", "Assignment 3: Support Vector Machines & Kernel Trick",
             "Train soft-margin SVM classifiers with linear and RBF kernels. Plot decision boundaries and margin contours.",
             -11, None),
            ("MLF5-SECA", "Assignment 4: Multilayer Perceptron & Backpropagation",
             "Implement forward propagation, cross-entropy loss, and backpropagation gradients for a 2-hidden-layer neural network.",
             -3, None),
            ("MLF5-SECA", "Assignment 5: Unsupervised Clustering & PCA",
             "Implement K-Means clustering with k-means++ initialization and Principal Component Analysis for dimensionality reduction.",
             9, None),

            # AI & Expert Systems
            ("AI60-SECA", "Assignment 1: A* Search with Admissible Heuristics",
             "Implement A* search for the 8-puzzle problem comparing Manhattan distance vs misplaced tiles heuristics.",
             -34, None),
            ("AI60-SECA", "Assignment 2: Adversarial Minimax with Alpha-Beta Pruning",
             "Build a Connect-Four or Tic-Tac-Toe game engine utilizing depth-limited minimax search and alpha-beta cutoff optimizations.",
             -18, None),
            ("AI60-SECA", "Assignment 3: Constraint Satisfaction & Backtracking",
             "Formulate and solve Map Coloring and N-Queens problems using AC-3 arc consistency and backtracking with MRV heuristic.",
             -5, None),
            ("AI60-SECA", "Assignment 4: Forward & Backward Chaining Rule Engines",
             "Construct a medical diagnostic knowledge base and write an inference engine executing modus ponens deductions.",
             8, None),

            # Cybersecurity Sec A
            ("CYB5-SECA", "Assignment 1: Classical & Modern Cryptographic Ciphers",
             "Implement AES block encryption modes (CBC vs ECB) and demonstrate padding oracle concepts.",
             -37, "cyber_lab.pdf"),
            ("CYB5-SECA", "Assignment 2: Packet Analysis & Protocol Inspection",
             "Capture and analyze PCAP trace files in Wireshark to identify plaintext credential leakage and TCP handshake anomalies.",
             -21, None),
            ("CYB5-SECA", "Assignment 3: OWASP Top 10 Web Vulnerability Assessment",
             "Document vulnerability remediation for SQL Injection, Stored XSS, and Broken Access Controls in a test environment.",
             -8, None),
            ("CYB5-SECA", "Assignment 4: Snort Intrusion Detection Rule Engineering",
             "Write customized IDS signatures to detect port scans, SYN floods, and malicious payload patterns.",
             6, None),

            # Operating Systems Sec A
            ("OSA4-SECA", "Assignment 1: CPU Scheduling Simulation (FCFS, SJF, RR)",
             "Simulate CPU scheduling algorithms and calculate average waiting time, turnaround time, and response time metrics.",
             -39, "os_sched.pdf"),
            ("OSA4-SECA", "Assignment 2: Producer-Consumer Thread Synchronization",
             "Implement thread-safe bounded buffer using POSIX mutexes and condition variables to eliminate race conditions.",
             -23, None),
            ("OSA4-SECA", "Assignment 3: Banker's Algorithm for Deadlock Avoidance",
             "Write safety algorithm routines to verify whether allocation states are in a safe sequence and detect deadlock risk.",
             -7, None),
            ("OSA4-SECA", "Assignment 4: Demand Paging & Page Replacement (FIFO, LRU)",
             "Simulate memory reference strings under FIFO, Optimal, and Least Recently Used page replacement policies.",
             4, None),

            # Computer Networks Sec A
            ("CNP5-SECA", "Assignment 1: VLSM Subnetting Design & IP Allocation",
             "Design hierarchical IPv4 addressing scheme across multiple regional branches maximizing address space utilization.",
             -33, "cn_subnet.pdf"),
            ("CNP5-SECA", "Assignment 2: Multi-threaded TCP Chat Server",
             "Write a socket server in Python accepting multiple simultaneous client connections with broadcasting capabilities.",
             -19, None),
            ("CNP5-SECA", "Assignment 3: Distance Vector vs Link State Routing",
             "Simulate Bellman-Ford algorithm and Dijkstra routing updates under link failure topology transitions.",
             -6, None),
            ("CNP5-SECA", "Assignment 4: Protocol Header Analysis (DNS, DHCP, HTTP)",
             "Analyze Wireshark traces to verify DNS query resolution steps, DHCP 4-way DORA handshake, and HTTP/2 headers.",
             7, None),

            # DSP Sec A
            ("DSP4-SECA", "Assignment 1: Discrete Fourier Transform & Fast Fourier Transform",
             "Implement radix-2 Cooley-Tukey FFT algorithm and benchmark speedups against naive O(N^2) DFT formulation.",
             -30, None),
            ("DSP4-SECA", "Assignment 2: FIR Filter Design via Windowing Techniques",
             "Design low-pass and band-pass FIR filters utilizing Hamming and Kaiser windows meeting attenuation specifications.",
             -15, None),
            ("DSP4-SECA", "Assignment 3: Spectrogram & Audio Processing",
             "Compute short-time Fourier transform (STFT) on acoustic speech signals and visualize time-frequency spectrograms.",
             6, None),

            # Advanced Algorithms Honors
            ("ALGO-HONR", "Assignment 1: Randomized Algorithms & Skip Lists",
             "Implement a concurrent skip list data structure with randomized forward pointer height selection.",
             -20, None),
            ("ALGO-HONR", "Assignment 2: Network Flow & Edmonds-Karp Implementation",
             "Implement maximum bipartite matching and residual graph augmentation using BFS Edmonds-Karp algorithm.",
             5, None),

            # Additional Assignments to reach 70-75 total
            ("DSA3-SECA", "Assignment 6: Huffman Coding & Greedy Optimization",
             "Implement priority queue-based Huffman tree encoding and decoding with variable length prefix codes.",
             -18, None),
            ("DSA3-SECA", "Assignment 7: Minimum Spanning Tree (Prim & Kruskal)",
             "Compare Prim's and Kruskal's MST algorithms using Disjoint Set Union (DSU) data structure.",
             14, None),
            ("DSA3-SECB", "Assignment 6: Topological Sorting & DAG Shortest Path",
             "Compute topological ordering using Kahn's algorithm and find critical paths in DAGs.",
             12, None),
            ("DBMS-SECA", "Assignment 6: Database Trigger & Stored Procedure Engineering",
             "Write PL/SQL triggers for audit logging and procedures calculating cumulative GPA aggregates.",
             -20, None),
            ("DBMS-SECA", "Assignment 7: NoSQL Document Store Modeling",
             "Model hierarchical JSON documents in MongoDB and analyze read/write trade-offs vs relational schemas.",
             15, None),
            ("WEBT-SECA", "Assignment 6: WebSocket Real-Time Notification Service",
             "Build a bi-directional WebSocket notification service with reconnect logic and broadcast events.",
             14, None),
            ("CLD6-SECA", "Assignment 5: Microservice Observability & Distributed Tracing",
             "Integrate Prometheus metrics, Grafana dashboards, and OpenTelemetry spans across services.",
             -15, None),
            ("CLD6-SECA", "Assignment 6: Serverless Functions & Event-Driven Workflows",
             "Deploy serverless API handlers reacting to cloud storage events with dead-letter queue retries.",
             10, None),
            ("MLF5-SECA", "Assignment 6: Ensemble Methods & XGBoost Tuning",
             "Implement gradient boosting trees and evaluate ROC-AUC curves across cross-validation folds.",
             -18, None),
            ("MLF5-SECA", "Assignment 7: Convolutional Neural Networks for Image Classification",
             "Build a PyTorch CNN with convolutional layers, max pooling, and dropout on CIFAR-10.",
             16, None),
            ("AI60-SECA", "Assignment 5: Markov Decision Processes & Q-Learning",
             "Simulate grid-world navigation and implement tabular Q-learning with epsilon-greedy exploration.",
             -12, None),
            ("CYB5-SECA", "Assignment 5: Buffer Overflow & Stack Exploitation Lab",
             "Analyze memory layout, stack frame pointers, and return address overwrite mechanics in controlled sandbox.",
             -14, None),
            ("CYB5-SECA", "Assignment 6: Public Key Infrastructure & Certificate Authority",
             "Generate root and intermediate X.509 certificates and configure TLS mutual authentication.",
             12, None),
            ("OSA4-SECA", "Assignment 5: Custom Linux Shell Implementation",
             "Write a UNIX command line shell supporting piping (|), file redirection (<, >), and background jobs (&).",
             -16, None),
            ("OSA4-SECA", "Assignment 6: File System Inode & Directory Traversal",
             "Parse ext4 inode tables and implement recursive file tree traversal without library helpers.",
             11, None),
            ("CNP5-SECA", "Assignment 5: Network Address Translation (NAT) Simulation",
             "Simulate PAT / NAPT router tracking connection state tables and port remapping.",
             -14, None),
            ("CNP5-SECA", "Assignment 6: Software Defined Networking with OpenFlow",
             "Implement flow table controller rules managing path failover in a Mininet virtual topology.",
             15, None),
            ("DSP4-SECA", "Assignment 4: Adaptive Noise Cancellation with LMS Algorithm",
             "Implement Least Mean Squares adaptive filtering to cancel background acoustic noise.",
             -8, None),
            ("ALGO-HONR", "Assignment 3: String Matching with KMP & Aho-Corasick",
             "Implement Knuth-Morris-Pratt failure function and multi-pattern Aho-Corasick trie automaton.",
             -10, None),
        ]

        class_by_code = {ac.join_code: ac for ac, _ in active_classes}
        created_assignments = []

        for code, title, desc, days_offset, att_key in assignment_templates:
            ac = class_by_code.get(code)
            if not ac:
                continue
            due_dt = now + timedelta(days=days_offset)
            att_path = sample_attachments.get(att_key) if att_key else None

            asg = Assignment.objects.filter(academic_class=ac, title=title).first()
            if not asg:
                asg = Assignment.objects.create(
                    title=title,
                    description=desc,
                    academic_class=ac,
                    created_by=ac.staff,
                    due_date=due_dt,
                    is_active=True
                )
            if att_path and not asg.attachment:
                asg.attachment.name = att_path
                asg.save(update_fields=['attachment'])
            created_assignments.append(asg)

        self.stdout.write(f"[9/13] Assignments populated: {Assignment.objects.count()} total assignments.")

        # ----------------------------------------------------
        # 10. STUDENT SUBMISSIONS (Target: 300-600 total)
        # ----------------------------------------------------
        # Clean previous generated submissions if count is outside target range, preserving original submissions (IDs 1, 6)
        if StudentSubmission.objects.count() > 500:
            StudentSubmission.objects.exclude(id__in=[1, 6]).delete()

        # Select first 2 past assignments per class to receive submissions
        # to land at ~420-450 total submissions (target 300-600)
        class_past_assignments = {}
        for asg in created_assignments:
            if asg.is_past_due or asg.due_date < now + timedelta(days=2):
                class_past_assignments.setdefault(asg.academic_class.id, []).append(asg)

        sample_sub_files = [
            sample_attachments["sub_stu001.pdf"],
            sample_attachments["sub_stu002.pdf"],
            sample_attachments["sub_stu003.pdf"],
            sample_attachments["sub_stu004.pdf"],
            sample_attachments["sub_stu005.pdf"],
            sample_attachments["sub_doc1.txt"],
        ]

        submission_count = 0
        for class_id, asg_list in class_past_assignments.items():
            primary_asgs = asg_list[:2]

            for asg in primary_asgs:
                enrolled = ClassEnrollment.objects.filter(academic_class=asg.academic_class, is_active=True).select_related('student__admin')
                for enr in enrolled:
                    st = enr.student
                    email = st.admin.email
                    _, ptype = students_map.get(email, (st, "AVERAGE"))

                    if ptype == "HIGH":
                        status = "APPROVED" if random.random() < 0.85 else "REVIEWED"
                        feedback = random.choice([
                            "Outstanding work! Implementation is rigorous with comprehensive edge-case handling.",
                            "Excellent analysis and clean coding style. Full marks awarded.",
                            "Well-documented submission adhering to all specifications.",
                        ])
                        submitted_dt = asg.due_date - timedelta(days=random.randint(1, 4), hours=random.randint(1, 8))
                        rev_dt = submitted_dt + timedelta(days=random.randint(1, 2))
                        sub, created = StudentSubmission.objects.get_or_create(
                            assignment=asg,
                            student=st,
                            defaults={
                                'status': status,
                                'faculty_feedback': feedback,
                                'submission_text': f"Completed assignment covering all requirements.\nAuthor: {st.admin.first_name} {st.admin.last_name}",
                                'reviewed_at': rev_dt,
                            }
                        )
                        if created:
                            sub.submission_file.name = random.choice(sample_sub_files)
                            sub.save(update_fields=['submission_file'])
                            submission_count += 1

                    elif ptype == "AVERAGE":
                        if random.random() < 0.82:
                            status = random.choice(["APPROVED", "APPROVED", "REVIEWED", "SUBMITTED"])
                            feedback = "Good submission. Logic is mostly sound; review minor comments on modularization." if status != "SUBMITTED" else ""
                            submitted_dt = asg.due_date - timedelta(hours=random.randint(2, 36))
                            rev_dt = submitted_dt + timedelta(days=1) if status != "SUBMITTED" else None
                            sub, created = StudentSubmission.objects.get_or_create(
                                assignment=asg,
                                student=st,
                                defaults={
                                    'status': status,
                                    'faculty_feedback': feedback,
                                    'submission_text': f"Attached solution for {asg.title}.",
                                    'reviewed_at': rev_dt,
                                }
                            )
                            if created:
                                sub.submission_file.name = random.choice(sample_sub_files)
                                sub.save(update_fields=['submission_file'])
                                submission_count += 1

                    elif ptype == "AT_RISK":
                        if random.random() < 0.40:
                            status = random.choice(["REVISION_REQUESTED", "SUBMITTED"])
                            feedback = "Incomplete submission. Test cases are failing for boundary inputs. Please revise and resubmit." if status == "REVISION_REQUESTED" else ""
                            submitted_dt = asg.due_date + timedelta(hours=random.randint(1, 24))
                            rev_dt = submitted_dt + timedelta(days=1) if status == "REVISION_REQUESTED" else None
                            sub, created = StudentSubmission.objects.get_or_create(
                                assignment=asg,
                                student=st,
                                defaults={
                                    'status': status,
                                    'faculty_feedback': feedback,
                                    'submission_text': "Submitted solution (partial implementation).",
                                    'reviewed_at': rev_dt,
                                }
                            )
                            if created:
                                sub.submission_file.name = sample_attachments["sub_doc2.txt"]
                                sub.save(update_fields=['submission_file'])
                                submission_count += 1

                    elif ptype == "PARTIAL":
                        if random.random() < 0.50:
                            status = random.choice(["APPROVED", "SUBMITTED"])
                            feedback = "Satisfactory work." if status == "APPROVED" else ""
                            submitted_dt = asg.due_date - timedelta(hours=random.randint(4, 20))
                            sub, created = StudentSubmission.objects.get_or_create(
                                assignment=asg,
                                student=st,
                                defaults={
                                    'status': status,
                                    'faculty_feedback': feedback,
                                    'submission_text': "Assignment submission attached.",
                                    'reviewed_at': submitted_dt + timedelta(days=1) if status == "APPROVED" else None,
                                }
                            )
                            if created:
                                sub.submission_file.name = sample_attachments["sub_doc1.txt"]
                                sub.save(update_fields=['submission_file'])
                                submission_count += 1

        self.stdout.write(f"[10/13] Student Submissions populated: {StudentSubmission.objects.count()} total submissions.")

        # ----------------------------------------------------
        # 11. ATTENDANCE SESSIONS & REPORTS (Target: 100-180 sessions, 2,500-5,000+ reports)
        # ----------------------------------------------------
        calendar_dates = []
        curr_d = today - timedelta(days=60)
        while curr_d <= today:
            if curr_d.weekday() < 5:  # Monday to Friday
                calendar_dates.append(curr_d)
            curr_d += timedelta(days=1)

        total_new_sessions = 0
        total_new_reports = 0

        for ac, target_size in active_classes:
            if target_size == 0:
                continue

            class_dates = [d for i, d in enumerate(calendar_dates) if (i + ac.id) % 3 == 0][:11]
            enrolled_students = list(ClassEnrollment.objects.filter(academic_class=ac, is_active=True).select_related('student__admin'))

            for s_date in class_dates:
                att_session = Attendance.objects.filter(academic_class=ac, date=s_date).first()
                if not att_session:
                    att_session = Attendance.objects.create(
                        session=session_current,
                        subject=ac.subject if ac.subject else subjects[list(subjects.keys())[0]],
                        academic_class=ac,
                        date=s_date
                    )
                    total_new_sessions += 1

                for enr in enrolled_students:
                    st = enr.student
                    email = st.admin.email
                    _, ptype = students_map.get(email, (st, "AVERAGE"))

                    if ptype == "HIGH":
                        is_present = random.random() < 0.96
                    elif ptype == "AVERAGE":
                        is_present = random.random() < 0.85
                    elif ptype == "AT_RISK":
                        is_present = random.random() < 0.65
                    elif ptype == "PARTIAL":
                        is_present = random.random() < 0.75
                    else:
                        is_present = False

                    _, rep_created = AttendanceReport.objects.get_or_create(
                        attendance=att_session,
                        student=st,
                        defaults={'status': is_present}
                    )
                    if rep_created:
                        total_new_reports += 1

        self.stdout.write(f"[11/13] Attendance populated: {Attendance.objects.count()} sessions, {AttendanceReport.objects.count()} reports.")

        # ----------------------------------------------------
        # 12. NOTICES (Target: 10-15 College, 30-50 Class)
        # ----------------------------------------------------
        admin_user = CustomUser.objects.filter(user_type=1).first()

        college_notices_data = [
            ("Academic Calendar & Key Semester Milestones 2024-25",
             "The academic senate has officially released the schedule for instructional weeks, mid-semester evaluations, and end-term examinations for the 2024-25 academic year. All students and faculty are advised to consult the attached calendar.",
             True, sample_attachments["academic_cal.pdf"]),
            ("Mid-Semester Examination Schedule Announcement",
             "Mid-semester examinations will commence from the 2nd week of next month. Seating arrangements and detailed subject-wise schedules will be published by the examination cell in due course.",
             True, sample_attachments["midterm_sched.pdf"]),
            ("Annual Technical Symposium & Hackathon Registrations Open",
             "Registrations are now open for HackTech 2024, our annual inter-college hackathon focusing on Generative AI, Sustainable Tech, and Cyber Defense. Attractive prizes and internship opportunities await winning teams.",
             False, sample_attachments["hackathon.pdf"]),
            ("Campus Placement Drive: Top Tier Technology Firms Visiting",
             "Training and Placement Cell informs final and pre-final year students that prominent tech recruiters will begin on-campus drives next month. Eligible candidates must ensure their academic records and resumes are updated.",
             False, sample_attachments["placement.pdf"]),
            ("Central Library Extended Reading Room Hours for Exam Period",
             "To assist students with examination preparation, the Central Library reading halls and digital access labs will remain open until midnight throughout the examination period.",
             False, None),
            ("Faculty Development Workshop on Cloud Native & Microservices",
             "A three-day workshop on microservices architecture, container security, and serverless computing will be held in Seminar Hall 2. Interested faculty members should register through their department heads.",
             False, None),
            ("National Holiday Announcement — Campus Closure Notice",
             "The college administrative offices and instructional departments will remain closed on upcoming national holidays as per university guidelines. Essential campus services will remain functional.",
             False, None),
            ("Semester Tuition Fee Payment & Scholarship Renewal Guidelines",
             "Students availing institutional merit scholarships or government fellowships must submit their academic progress reports and renew fee clearances before the semester deadline.",
             False, None),
            ("Inter-Department Sports Week & Cultural Fest Inauguration",
             "The annual inter-departmental sports meet featuring cricket, badminton, basketball, and track events begins this Friday. All students are encouraged to participate and support their departmental teams.",
             False, None),
            ("Internal Quality Assurance Cell (IQAC) Student Feedback Form",
             "Students are requested to complete the online teaching evaluation and course feedback survey available on their student portals before the conclusion of the instructional period.",
             False, None),
            ("University Anti-Ragging & Student Safety Compliance Guidelines",
             "The institution adheres to a zero-tolerance policy against ragging in any form. Anti-ragging committee contacts and student grievance reporting channels are available 24x7 across all campus hostels.",
             False, sample_attachments["exam_rules.pdf"]),
        ]

        for title, content, pinned, att_path in college_notices_data:
            cn = Notice.objects.filter(title=title, scope='COLLEGE').first()
            if not cn:
                cn = Notice.objects.create(
                    title=title,
                    content=content,
                    scope='COLLEGE',
                    created_by=admin_user,
                    is_pinned=pinned,
                    academic_class=None
                )
            if att_path and not cn.attachment:
                cn.attachment.name = att_path
                cn.save(update_fields=['attachment'])

        class_notice_templates = [
            ("Unit Test 1 Syllabus and Formula Sheet",
             "Please find the syllabus breakdown and approved formula reference sheets for the upcoming unit test. Programmable calculators are strictly disallowed.",
             True, "dsa_syllabus.pdf"),
            ("Lab Manual & Submission Guidelines for Practical Sessions",
             "All students must maintain updated lab workbooks and upload digital code files to the submission portal 24 hours prior to their practical evaluation slot.",
             False, None),
            ("Rescheduled Lecture Notification for Wednesday",
             "Please note that Wednesday's instructional session has been rescheduled from 10:00 AM to 2:00 PM due to departmental faculty symposium participation.",
             False, None),
            ("Capstone Project Proposal Guidelines & Team Formation",
             "Final project teams consisting of 3-4 members must submit their problem statements, architecture diagrams, and methodology documents by Friday.",
             False, "webtech_spec.pdf"),
        ]

        for ac, target_size in active_classes:
            if target_size == 0:
                continue
            for ntitle_suffix, ncontent, npinned, natt_key in class_notice_templates:
                ntitle = f"[{ac.section if ac.section else 'Class'}] {ntitle_suffix}"
                cl_notice = Notice.objects.filter(academic_class=ac, title=ntitle).first()
                if not cl_notice:
                    cl_notice = Notice.objects.create(
                        title=ntitle,
                        content=ncontent,
                        scope='CLASS',
                        academic_class=ac,
                        created_by=ac.staff.admin,
                        is_pinned=npinned
                    )
                if natt_key and sample_attachments.get(natt_key) and not cl_notice.attachment:
                    cl_notice.attachment.name = sample_attachments[natt_key]
                    cl_notice.save(update_fields=['attachment'])

        self.stdout.write(f"[12/13] Notices populated: {Notice.objects.filter(scope='COLLEGE').count()} College, {Notice.objects.filter(scope='CLASS').count()} Class.")

        # ----------------------------------------------------
        # 13. ASSESSMENTS & STUDENT MARKS (Target: 50-80 assessments, 1,500-3,000+ marks)
        # ----------------------------------------------------
        # Generate 6 assessments per active class with varied max marks (10, 20, 25, 50, 100)
        assessment_definitions = [
            ("Internal Assessment 1 (IA-1)", "INTERNAL", Decimal('20.00'), -45),
            ("Mid-Term Theory Examination", "MID_TERM", Decimal('50.00'), -25),
            ("Surprise Quiz & Concept Test", "UNIT_TEST", Decimal('10.00'), -15),
            ("Practical Lab Assessment & Viva", "PRACTICAL", Decimal('25.00'), -5),
            ("Continuous Evaluation & Viva Voce", "INTERNAL", Decimal('20.00'), -35),
            ("End-Term Semester Examination", "END_TERM", Decimal('100.00'), 10),
        ]

        total_new_assessments = 0
        total_new_marks = 0

        for ac, target_size in active_classes:
            if target_size == 0:
                continue

            enrolled_students = list(ClassEnrollment.objects.filter(academic_class=ac, is_active=True).select_related('student__admin'))

            for atitle, atype, max_m, days_offset in assessment_definitions:
                a_date = today + timedelta(days=days_offset)
                assmt = Assessment.objects.filter(academic_class=ac, title=atitle).first()
                if not assmt:
                    assmt = Assessment.objects.create(
                        academic_class=ac,
                        title=atitle,
                        assessment_type=atype,
                        max_marks=max_m,
                        date=a_date,
                        created_by=ac.staff
                    )
                    total_new_assessments += 1

                # Fully grade the first 5 assessments, and grade ~55% of students on End-Term to demonstrate grading progress
                grade_fraction = 0.55 if atype == "END_TERM" else 1.0

                for enr in enrolled_students:
                    st = enr.student
                    email = st.admin.email
                    _, ptype = students_map.get(email, (st, "AVERAGE"))

                    if grade_fraction < 1.0 and random.random() > grade_fraction:
                        continue  # Leave ungraded for realistic grading progress

                    max_f = float(max_m)
                    if ptype == "HIGH":
                        pct = random.uniform(0.85, 0.98)
                        remarks = random.choice(["Outstanding performance", "Excellent comprehension", "Top tier submission"])
                    elif ptype == "AVERAGE":
                        pct = random.uniform(0.62, 0.84)
                        remarks = random.choice(["Good grasp of concepts", "Satisfactory performance", "Consistent effort"])
                    elif ptype == "AT_RISK":
                        pct = random.uniform(0.35, 0.58)
                        remarks = random.choice(["Needs improvement in fundamentals", "Additional practice required", "Below threshold"])
                    elif ptype == "PARTIAL":
                        pct = random.uniform(0.50, 0.70)
                        remarks = "Adequate performance"
                    else:
                        pct = random.uniform(0.40, 0.60)
                        remarks = ""

                    score = Decimal(str(round(max_f * pct, 2)))
                    if score > max_m:
                        score = max_m
                    if score < Decimal('0.00'):
                        score = Decimal('0.00')

                    _, mark_created = StudentMark.objects.get_or_create(
                        assessment=assmt,
                        student=st,
                        defaults={
                            'marks_obtained': score,
                            'remarks': remarks
                        }
                    )
                    if mark_created:
                        total_new_marks += 1

        self.stdout.write(f"[13/13] Examination & Marks populated: {Assessment.objects.count()} assessments, {StudentMark.objects.count()} student marks.")

        self.stdout.write(self.style.SUCCESS("Demo data population completed successfully!"))

