"""
Django Management Command: expand_phase11a_data
Phase 11A — Large Data Expansion & Database Integrity

Safely expands the existing College ERP database into a 2x-2.5x interconnected academic dataset.
Preserves all existing Phase 10 demo and test records.
Maintains relational integrity, student personas, faculty workloads, and database constraints.

Usage:
    python manage.py expand_phase11a_data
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
4 0 obj << /Length 64 >> stream
BT /F1 16 Tf 50 720 Td (College ERP - Phase 11A Academic Material) Tj ET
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
0000000382 00000 n 
trailer << /Size 6 /Root 1 0 R >>
startxref
461
%%EOF
"""

SAMPLE_TXT_TEMPLATE = """============================================================
COLLEGE ERP - PHASE 11A OFFICIAL ACADEMIC DOCUMENT
============================================================
Document: {title}
Department: {department}
Academic Term: 2024-2025
Verified Status: Approved & Active
Summary:
{summary}
============================================================
"""


class Command(BaseCommand):
    help = "Expands demo dataset for Phase 11A within defined target ranges and full relational integrity."

    def _create_sample_file(self, rel_path, is_pdf=True, title="Document", dept="Academic"):
        media_root = settings.MEDIA_ROOT
        full_path = os.path.join(media_root, rel_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        if not os.path.exists(full_path):
            with open(full_path, 'wb' if is_pdf else 'w') as f:
                if is_pdf:
                    f.write(MINIMAL_PDF_BYTES)
                else:
                    f.write(SAMPLE_TXT_TEMPLATE.format(
                        title=title,
                        department=dept,
                        summary="Official course reading material and practical specification guidelines."
                    ))
        return rel_path

    @transaction.atomic
    def handle(self, *args, **options):
        # Set deterministic seed for reproducible distributions
        random.seed(1102026)
        self.stdout.write(self.style.SUCCESS("Starting Phase 11A Large Data Expansion..."))
        now = timezone.now()
        today = now.date()

        # ----------------------------------------------------
        # 1. VERIFY ACADEMIC SESSION & COURSES
        # ----------------------------------------------------
        session_current = Session.objects.filter(start_year__year=2023).first()
        if not session_current:
            session_current, _ = Session.objects.get_or_create(
                start_year=date(2023, 8, 1),
                end_year=date(2027, 6, 30),
            )
        
        courses = {c.name: c for c in Course.objects.all()}
        self.stdout.write(f"[1/13] Session verified: {session_current}. Courses available: {len(courses)}.")

        # ----------------------------------------------------
        # 2. EXPAND FACULTY (Baseline: 36, Add: 38 -> Target: 74 [Range 65-90])
        # ----------------------------------------------------
        new_faculty_roster = [
            # Mechanical Engineering (8)
            ("Rajesh", "Kulkarni", "prof.rkulkarni@college.edu", "M", "Mechanical Dept, Block E", "Mechanical Engineering"),
            ("Arvind", "Joshi", "prof.ajoshi@college.edu", "M", "Thermal Systems Lab", "Mechanical Engineering"),
            ("Sunita", "Nair", "prof.snair@college.edu", "F", "Fluid Mechanics Wing", "Mechanical Engineering"),
            ("Deepak", "Verma", "prof.dverma@college.edu", "M", "Automotive Research Center", "Mechanical Engineering"),
            ("Sanjay", "Gupta", "prof.sgupta@college.edu", "M", "CAD/CAM Simulation Lab", "Mechanical Engineering"),
            ("Meera", "Rao", "prof.mrao@college.edu", "F", "Manufacturing Technology Lab", "Mechanical Engineering"),
            ("Ramesh", "Patel", "prof.rpatel@college.edu", "M", "Vibrations & Dynamics Cell", "Mechanical Engineering"),
            ("Geeta", "Sen", "prof.gsen@college.edu", "F", "Materials Science Division", "Mechanical Engineering"),

            # Civil Engineering (8)
            ("Anil", "Sharma", "prof.asharma@college.edu", "M", "Civil Dept, Block F", "Civil Engineering"),
            ("Rekha", "Iyer", "prof.riyer@college.edu", "F", "Structures & Concrete Lab", "Civil Engineering"),
            ("Pradeep", "Deshmukh", "prof.pdeshmukh@college.edu", "M", "Geotechnical Survey Wing", "Civil Engineering"),
            ("Vandana", "Saxena", "prof.vsaxena@college.edu", "F", "Hydraulics Engineering Lab", "Civil Engineering"),
            ("Manoj", "Mishra", "prof.mmishra@college.edu", "M", "Transportation Systems Wing", "Civil Engineering"),
            ("Anjali", "Pandey", "prof.apandey@college.edu", "F", "Environmental Testing Cell", "Civil Engineering"),
            ("Suresh", "Chauhan", "prof.schauhan@college.edu", "M", "Earthquake Engineering Lab", "Civil Engineering"),
            ("Neeta", "Kumar", "prof.nkumar@college.edu", "F", "Urban Planning & GIS Center", "Civil Engineering"),

            # Electrical Engineering (5)
            ("Vivek", "Menon", "prof.vmenon@college.edu", "M", "Electrical Dept, Block D", "Electrical Engineering"),
            ("Archana", "Kapoor", "prof.akapoor@college.edu", "F", "Power Systems Research Lab", "Electrical Engineering"),
            ("Nitin", "Narayanan", "prof.nnarayanan@college.edu", "M", "High Voltage Testing Facility", "Electrical Engineering"),
            ("Swati", "Tiwari", "prof.stiwari@college.edu", "F", "Control Systems Division", "Electrical Engineering"),
            ("Ashok", "Sethi", "prof.asethi@college.edu", "M", "Smart Grid Innovations Cell", "Electrical Engineering"),

            # Computer Science & Engineering (5)
            ("Devendra", "Malhotra", "prof.dmalhotra@college.edu", "M", "CSE Dept, Block A", "Computer Science & Engineering"),
            ("Shalini", "Bhardwaj", "prof.sbhardwaj@college.edu", "F", "Distributed Systems Group", "Computer Science & Engineering"),
            ("Kalyan", "Venkatesh", "prof.kvenkatesh@college.edu", "M", "Computer Graphics & VR Lab", "Computer Science & Engineering"),
            ("Aparna", "Sood", "prof.asood@college.edu", "F", "Software Verification & Testing", "Computer Science & Engineering"),
            ("Manish", "Aggarwal", "prof.maggarwal@college.edu", "M", "Advanced Compilers Wing", "Computer Science & Engineering"),

            # Information Technology (4)
            ("Vineet", "Rathore", "prof.vrathore@college.edu", "M", "IT Dept, Block B", "Information Technology"),
            ("Pallavi", "Choudhury", "prof.pchoudhury@college.edu", "F", "Enterprise Web Technologies", "Information Technology"),
            ("Sandeep", "Goyal", "prof.sgoyal@college.edu", "M", "Mobile Application Frameworks", "Information Technology"),
            ("Shashi", "Dubey", "prof.sdubey@college.edu", "F", "Cyber Law & Intellectual Property", "Information Technology"),

            # Data Science & Algorithms (4)
            ("Anand", "Tripathi", "prof.atripathi@college.edu", "M", "Data Science Dept, Block C", "Data Science & Algorithms"),
            ("Rashmi", "Nambiar", "prof.rnambiar@college.edu", "F", "Deep Learning Research Unit", "Data Science & Algorithms"),
            ("Chetan", "Shah", "prof.cshah@college.edu", "M", "Big Data Pipelines Lab", "Data Science & Algorithms"),
            ("Poonam", "Bhattacharya", "prof.pbhattacharya@college.edu", "F", "Reinforcement Learning Lab", "Data Science & Algorithms"),

            # IoT & Cyber Security (4)
            ("Girish", "Mukherjee", "prof.gmukherjee@college.edu", "M", "IoT Lab, Block C", "IoT & Cyber Security"),
            ("Sangeeta", "Bansal", "prof.sbansal@college.edu", "F", "Industrial IoT Security", "IoT & Cyber Security"),
            ("Tarun", "Joshi", "prof.tjoshi@college.edu", "M", "Ethical Hacking Sandbox", "IoT & Cyber Security"),
            ("Usha", "Saxena", "prof.usaxena@college.edu", "F", "Edge Computing & Protocols", "IoT & Cyber Security"),
        ]

        faculty_staff_map = {s.admin.email: s for s in Staff.objects.all().select_related('admin', 'course')}

        for fname, lname, email, gender, addr, crs_name in new_faculty_roster:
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
            if hasattr(user, 'staff'):
                staff_prof = user.staff
                staff_prof.course = courses[crs_name]
                staff_prof.save()
                faculty_staff_map[email] = staff_prof

        self.stdout.write(f"[2/13] Faculty expanded: {Staff.objects.count()} total staff (Target range: 65-90).")

        # ----------------------------------------------------
        # 3. EXPAND SUBJECTS (Baseline: 20, Add: 15 -> Target: 35)
        # ----------------------------------------------------
        new_subjects_def = [
            # Mechanical
            ("Thermodynamics & Heat Engines", "Mechanical Engineering", "prof.rkulkarni@college.edu"),
            ("Fluid Mechanics & Hydraulic Machinery", "Mechanical Engineering", "prof.snair@college.edu"),
            ("Heat & Mass Transfer", "Mechanical Engineering", "prof.ajoshi@college.edu"),
            ("Design of Machine Elements", "Mechanical Engineering", "prof.dverma@college.edu"),
            ("Robotics & Industrial Automation", "Mechanical Engineering", "prof.mrao@college.edu"),

            # Civil
            ("Structural Analysis & Design", "Civil Engineering", "prof.asharma@college.edu"),
            ("Concrete Technology & Construction", "Civil Engineering", "prof.riyer@college.edu"),
            ("Geotechnical & Foundation Engineering", "Civil Engineering", "prof.pdeshmukh@college.edu"),
            ("Transportation Engineering & Planning", "Civil Engineering", "prof.mmishra@college.edu"),
            ("Environmental Engineering & Sanitation", "Civil Engineering", "prof.apandey@college.edu"),

            # Electrical
            ("Power System Operation & Control", "Electrical Engineering", "prof.vmenon@college.edu"),
            ("Control Systems Engineering", "Electrical Engineering", "prof.stiwari@college.edu"),
            ("High Voltage Engineering", "Electrical Engineering", "prof.nnarayanan@college.edu"),

            # CSE & IT
            ("Distributed Systems Architecture", "Computer Science & Engineering", "prof.sbhardwaj@college.edu"),
            ("Deep Learning & Neural Networks", "Data Science & Algorithms", "prof.rnambiar@college.edu"),
        ]

        subjects = {s.name: s for s in Subject.objects.all()}
        for sname, crs_name, staff_email in new_subjects_def:
            sub = Subject.objects.filter(name=sname).first()
            if not sub:
                staff_obj = faculty_staff_map.get(staff_email)
                sub = Subject.objects.create(
                    name=sname,
                    course=courses[crs_name],
                    staff=staff_obj
                )
            subjects[sname] = sub

        self.stdout.write(f"[3/13] Subjects expanded: {Subject.objects.count()} total subjects.")

        # ----------------------------------------------------
        # 4. EXPAND STUDENTS (Baseline: 40, Add: 50 -> Target: 90 [Range 80-100])
        # ----------------------------------------------------
        # Personas:
        # STU036 - STU045: High Performers (10)
        # STU046 - STU065: Average Performers (20)
        # STU066 - STU072: Low-Attendance Performers (7)
        # STU073 - STU079: At-Risk Students (7)
        # STU080 - STU083: Partially Active (4)
        # STU084 - STU085: Minimal / New Admissions (2)
        new_students_roster = [
            # High Performers
            ("Aayush", "Bansal", "stu036@student.college.edu", "M", "Hostel 1, Room 401", "Computer Science & Engineering", "HIGH"),
            ("Ishita", "Sarin", "stu037@student.college.edu", "F", "Hostel 2, Room 402", "Information Technology", "HIGH"),
            ("Nikhil", "Chhabra", "stu038@student.college.edu", "M", "Hostel 3, Room 403", "Data Science & Algorithms", "HIGH"),
            ("Rhea", "Nambiar", "stu039@student.college.edu", "F", "City Residence, Sector 15", "IoT & Cyber Security", "HIGH"),
            ("Samir", "Vora", "stu040@student.college.edu", "M", "Hostel 1, Room 405", "Electrical Engineering", "HIGH"),
            ("Tarini", "Roy", "stu041@student.college.edu", "F", "Hostel 2, Room 406", "Mechanical Engineering", "HIGH"),
            ("Utkarsh", "Mehta", "stu042@student.college.edu", "M", "Hostel 3, Room 407", "Civil Engineering", "HIGH"),
            ("Vidhi", "Shah", "stu043@student.college.edu", "F", "City Residence, Sector 22", "Computer Science & Engineering", "HIGH"),
            ("Yash", "Kapur", "stu044@student.college.edu", "M", "Hostel 1, Room 409", "Information Technology", "HIGH"),
            ("Zoya", "Khan", "stu045@student.college.edu", "F", "Hostel 2, Room 410", "Data Science & Algorithms", "HIGH"),

            # Average Performers
            ("Abhay", "Singhal", "stu046@student.college.edu", "M", "Hostel 3, Room 411", "Mechanical Engineering", "AVERAGE"),
            ("Bani", "Dua", "stu047@student.college.edu", "F", "City Residence, Sector 45", "Civil Engineering", "AVERAGE"),
            ("Chirag", "Puri", "stu048@student.college.edu", "M", "Hostel 1, Room 413", "Electrical Engineering", "AVERAGE"),
            ("Dhriti", "Bakshi", "stu049@student.college.edu", "F", "Hostel 2, Room 414", "Computer Science & Engineering", "AVERAGE"),
            ("Eshan", "Kaul", "stu050@student.college.edu", "M", "Hostel 3, Room 415", "Information Technology", "AVERAGE"),
            ("Falguni", "Garg", "stu051@student.college.edu", "F", "City Residence, Sector 18", "Data Science & Algorithms", "AVERAGE"),
            ("Girish", "Thakur", "stu052@student.college.edu", "M", "Hostel 1, Room 417", "IoT & Cyber Security", "AVERAGE"),
            ("Himani", "Seth", "stu053@student.college.edu", "F", "Hostel 2, Room 418", "Mechanical Engineering", "AVERAGE"),
            ("Indrajit", "Sen", "stu054@student.college.edu", "M", "Hostel 3, Room 419", "Civil Engineering", "AVERAGE"),
            ("Jhanvi", "Luthra", "stu055@student.college.edu", "F", "City Residence, Sector 9", "Electrical Engineering", "AVERAGE"),
            ("Kabir", "Bhasin", "stu056@student.college.edu", "M", "Hostel 1, Room 421", "Computer Science & Engineering", "AVERAGE"),
            ("Lavanya", "Somani", "stu057@student.college.edu", "F", "Hostel 2, Room 422", "Information Technology", "AVERAGE"),
            ("Manan", "Jain", "stu058@student.college.edu", "M", "Hostel 3, Room 423", "Data Science & Algorithms", "AVERAGE"),
            ("Nupur", "Wadhwa", "stu059@student.college.edu", "F", "City Residence, Sector 12", "IoT & Cyber Security", "AVERAGE"),
            ("Ojas", "Tandon", "stu060@student.college.edu", "M", "Hostel 1, Room 425", "Mechanical Engineering", "AVERAGE"),
            ("Paridhi", "Katyal", "stu061@student.college.edu", "F", "Hostel 2, Room 426", "Civil Engineering", "AVERAGE"),
            ("Qasim", "Rizvi", "stu062@student.college.edu", "M", "Hostel 3, Room 427", "Electrical Engineering", "AVERAGE"),
            ("Radhika", "Sabharwal", "stu063@student.college.edu", "F", "City Residence, Sector 28", "Computer Science & Engineering", "AVERAGE"),
            ("Sahil", "Bajaj", "stu064@student.college.edu", "M", "Hostel 1, Room 429", "Information Technology", "AVERAGE"),
            ("Tanvi", "Grover", "stu065@student.college.edu", "F", "Hostel 2, Room 430", "Data Science & Algorithms", "AVERAGE"),

            # Low-Attendance Students (Good marks, lower physical attendance)
            ("Udit", "Dhingra", "stu066@student.college.edu", "M", "Hostel 3, Room 431", "Computer Science & Engineering", "LOW_ATTENDANCE"),
            ("Vanshika", "Goel", "stu067@student.college.edu", "F", "City Residence, Sector 34", "Information Technology", "LOW_ATTENDANCE"),
            ("Waseem", "Akhtar", "stu068@student.college.edu", "M", "Hostel 1, Room 433", "Data Science & Algorithms", "LOW_ATTENDANCE"),
            ("Xena", "Fernandes", "stu069@student.college.edu", "F", "Hostel 2, Room 434", "IoT & Cyber Security", "LOW_ATTENDANCE"),
            ("Yuvraj", "Sandhu", "stu070@student.college.edu", "M", "Hostel 3, Room 435", "Mechanical Engineering", "LOW_ATTENDANCE"),
            ("Zara", "Mirza", "stu071@student.college.edu", "F", "City Residence, Sector 6", "Civil Engineering", "LOW_ATTENDANCE"),
            ("Aniket", "Bahl", "stu072@student.college.edu", "M", "Hostel 1, Room 437", "Electrical Engineering", "LOW_ATTENDANCE"),

            # At-Risk Students (Low attendance, low marks, incomplete coursework)
            ("Bhavik", "Makhija", "stu073@student.college.edu", "M", "Hostel 3, Room 438", "Computer Science & Engineering", "AT_RISK"),
            ("Charu", "Nagpal", "stu074@student.college.edu", "F", "Hostel 2, Room 439", "Information Technology", "AT_RISK"),
            ("Daksh", "Saluja", "stu075@student.college.edu", "M", "Hostel 1, Room 440", "Data Science & Algorithms", "AT_RISK"),
            ("Ekta", "Gera", "stu076@student.college.edu", "F", "City Residence, Sector 3", "Mechanical Engineering", "AT_RISK"),
            ("Farhan", "Siddiqui", "stu077@student.college.edu", "M", "Hostel 3, Room 442", "Civil Engineering", "AT_RISK"),
            ("Garima", "Lal", "stu078@student.college.edu", "F", "Hostel 2, Room 443", "Electrical Engineering", "AT_RISK"),
            ("Harsh", "Talwar", "stu079@student.college.edu", "M", "Hostel 1, Room 444", "IoT & Cyber Security", "AT_RISK"),

            # Partially Active Students (Mixed engagement)
            ("Ishir", "Batra", "stu080@student.college.edu", "M", "Hostel 3, Room 445", "Computer Science & Engineering", "PARTIAL"),
            ("Juhi", "Madan", "stu081@student.college.edu", "F", "City Residence, Sector 17", "Information Technology", "PARTIAL"),
            ("Kavish", "Sachdeva", "stu082@student.college.edu", "M", "Hostel 1, Room 447", "Mechanical Engineering", "PARTIAL"),
            ("Lipi", "Ahluwalia", "stu083@student.college.edu", "F", "Hostel 2, Room 448", "Civil Engineering", "PARTIAL"),

            # Minimal / New Admissions (Clean onboarding state)
            ("Mayank", "Kohli", "stu084@student.college.edu", "M", "Hostel 3, Room 449", "Computer Science & Engineering", "MINIMAL"),
            ("Nayantara", "Das", "stu085@student.college.edu", "F", "Campus Admitted, Fresh Cohort", "Information Technology", "MINIMAL"),
        ]

        # Map student email to (student_instance, profile_type)
        students_persona_map = {}

        # First add existing Phase 10 students
        for st in Student.objects.all().select_related('admin', 'course'):
            email = st.admin.email
            if email in [f"stu0{i:02d}@student.college.edu" for i in range(1, 9)]:
                students_persona_map[email] = (st, "HIGH")
            elif email in [f"stu0{i:02d}@student.college.edu" for i in range(9, 26)]:
                students_persona_map[email] = (st, "AVERAGE")
            elif email in [f"stu0{i:02d}@student.college.edu" for i in range(26, 32)]:
                students_persona_map[email] = (st, "AT_RISK")
            elif email in ["stu032@student.college.edu", "stu033@student.college.edu"]:
                students_persona_map[email] = (st, "PARTIAL")
            elif email in ["stu034@student.college.edu", "stu035@student.college.edu"]:
                students_persona_map[email] = (st, "MINIMAL")
            else:
                students_persona_map[email] = (st, "AVERAGE")

        # Now create new Phase 11A students
        for fname, lname, email, gender, addr, crs_name, ptype in new_students_roster:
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
                st_profile = user.student
                st_profile.course = courses[crs_name]
                st_profile.session = session_current
                st_profile.save()
                students_persona_map[email] = (st_profile, ptype)

        self.stdout.write(f"[4/13] Students expanded: {Student.objects.count()} total students (Target range: 80-100).")

        # ----------------------------------------------------
        # 5. EXPAND ATTACHMENTS (Create 25 new sample files -> Target: 45 total)
        # ----------------------------------------------------
        new_sample_attachments = {
            "mech_thermo_notes.pdf": self._create_sample_file("assignments/resources/mech_thermo_lecture_notes.pdf", is_pdf=True, title="Thermodynamics Lecture Notes", dept="Mechanical Engineering"),
            "mech_fluid_lab.pdf": self._create_sample_file("assignments/resources/mech_fluid_machinery_manual.pdf", is_pdf=True, title="Fluid Mechanics Lab Manual", dept="Mechanical Engineering"),
            "mech_heat_catalog.pdf": self._create_sample_file("assignments/resources/mech_heat_exchanger_specs.pdf", is_pdf=True, title="Heat Exchanger Design Handbook", dept="Mechanical Engineering"),
            "mech_cad_brief.pdf": self._create_sample_file("assignments/resources/mech_cad_drawing_requirements.pdf", is_pdf=True, title="Machine Elements Project Guide", dept="Mechanical Engineering"),
            "mech_robotics_code.txt": self._create_sample_file("assignments/resources/mech_kinematics_equations.txt", is_pdf=False, title="Robotics Kinematics Reference", dept="Mechanical Engineering"),
            
            "civ_struct_codes.pdf": self._create_sample_file("assignments/resources/civ_is456_design_handbook.pdf", is_pdf=True, title="Structural Design Handbooks", dept="Civil Engineering"),
            "civ_concrete_mix.pdf": self._create_sample_file("assignments/resources/civ_concrete_mix_design.pdf", is_pdf=True, title="Concrete Technology Specifications", dept="Civil Engineering"),
            "civ_geotech_bore.pdf": self._create_sample_file("assignments/resources/civ_geotechnical_soil_strata.pdf", is_pdf=True, title="Geotechnical Soil Test Records", dept="Civil Engineering"),
            "civ_trans_plan.pdf": self._create_sample_file("assignments/resources/civ_highway_geometric_design.pdf", is_pdf=True, title="Highway Alignment Guidelines", dept="Civil Engineering"),
            "civ_env_sampling.pdf": self._create_sample_file("assignments/resources/civ_water_quality_sampling.pdf", is_pdf=True, title="Environmental Analysis Protocols", dept="Civil Engineering"),
            
            "elec_power_grid.pdf": self._create_sample_file("assignments/resources/elec_transmission_loadflow.pdf", is_pdf=True, title="Load Flow Analysis Guide", dept="Electrical Engineering"),
            "elec_bode_plot.pdf": self._create_sample_file("assignments/resources/elec_frequency_response_guide.pdf", is_pdf=True, title="Control Systems Bode Plotting", dept="Electrical Engineering"),
            "elec_high_volt.pdf": self._create_sample_file("assignments/resources/elec_dielectric_breakdown_safety.pdf", is_pdf=True, title="High Voltage Safety Regulations", dept="Electrical Engineering"),
            
            "cs_dist_raft.pdf": self._create_sample_file("assignments/resources/cs_raft_consensus_whitepaper.pdf", is_pdf=True, title="Raft Consensus Algorithm", dept="Computer Science & Engineering"),
            "cs_dl_transformer.pdf": self._create_sample_file("assignments/resources/cs_transformer_attention_notes.pdf", is_pdf=True, title="Transformer Attention Mechanisms", dept="Data Science & Algorithms"),
            
            # Submission sample files
            "sub_stu036.pdf": self._create_sample_file("assignments/submissions/stu036_thermo_simulation.pdf", is_pdf=True, title="Student Submission - Thermo", dept="Mechanical Engineering"),
            "sub_stu037.pdf": self._create_sample_file("assignments/submissions/stu037_struct_analysis.pdf", is_pdf=True, title="Student Submission - Structures", dept="Civil Engineering"),
            "sub_stu038.pdf": self._create_sample_file("assignments/submissions/stu038_power_flow.pdf", is_pdf=True, title="Student Submission - Power Systems", dept="Electrical Engineering"),
            "sub_stu046.pdf": self._create_sample_file("assignments/submissions/stu046_fluid_lab_report.pdf", is_pdf=True, title="Student Lab Report", dept="Mechanical Engineering"),
            "sub_stu066.txt": self._create_sample_file("assignments/submissions/stu066_matlab_script.txt", is_pdf=False, title="Student Code Script", dept="Electrical Engineering"),
            "sub_stu073.txt": self._create_sample_file("assignments/submissions/stu073_partial_draft.txt", is_pdf=False, title="Student Partial Draft", dept="Computer Science & Engineering"),
            
            # Notice attachments
            "notices_internship.pdf": self._create_sample_file("notices/attachments/summer_internship_portal_2025.pdf", is_pdf=True, title="Internship Guidelines", dept="Academic Cell"),
            "notices_scholarship.pdf": self._create_sample_file("notices/attachments/merit_cum_means_scholarship.pdf", is_pdf=True, title="Scholarship Scheme", dept="Dean Academics"),
            "notices_conference.pdf": self._create_sample_file("notices/attachments/ieee_student_conference_call.pdf", is_pdf=True, title="Conference Call for Papers", dept="Research Wing"),
            "notices_lab_safety.pdf": self._create_sample_file("notices/attachments/campus_laboratory_safety_code.pdf", is_pdf=True, title="Campus Lab Safety Code", dept="Safety Committee"),
        }
        self.stdout.write(f"[5/13] Attachments expanded: {len(new_sample_attachments)} new distinct files added.")

        # ----------------------------------------------------
        # 6. EXPAND ACADEMIC CLASSES (Baseline: 27, Add: 31 -> Target: 58 [Range 50-65])
        # ----------------------------------------------------
        # Sizing strategy:
        # Large cohorts (20-25 students): 8 classes
        # Medium cohorts (12-16 students): 12 classes
        # Small cohorts (6-10 students): 8 classes
        # Empty cohorts (0 students): 3 classes
        new_classes_def = [
            # Mechanical Engineering (5 classes)
            {
                "name": "Thermodynamics & Heat Engines - Sec A",
                "course": courses["Mechanical Engineering"],
                "subject": subjects.get("Thermodynamics & Heat Engines"),
                "staff": faculty_staff_map["prof.rkulkarni@college.edu"],
                "semester": "Semester 3",
                "section": "Section A",
                "join_code": "MECH-THMA",
                "description": "Fundamental laws of thermodynamics, Carnot cycles, entropy changes, and gas power cycles.",
                "size": 22,
            },
            {
                "name": "Fluid Mechanics & Hydraulic Machinery - Sec A",
                "course": courses["Mechanical Engineering"],
                "subject": subjects.get("Fluid Mechanics & Hydraulic Machinery"),
                "staff": faculty_staff_map["prof.snair@college.edu"],
                "semester": "Semester 4",
                "section": "Section A",
                "join_code": "MECH-FLDA",
                "description": "Fluid statics, Bernoulli equation, viscous pipe flow, boundary layers, and hydraulic turbines.",
                "size": 20,
            },
            {
                "name": "Heat & Mass Transfer - Sec A",
                "course": courses["Mechanical Engineering"],
                "subject": subjects.get("Heat & Mass Transfer"),
                "staff": faculty_staff_map["prof.ajoshi@college.edu"],
                "semester": "Semester 5",
                "section": "Section A",
                "join_code": "MECH-HTMA",
                "description": "Conduction, convective heat transfer correlations, radiation heat exchange, and heat exchanger design.",
                "size": 18,
            },
            {
                "name": "Design of Machine Elements - Sec A",
                "course": courses["Mechanical Engineering"],
                "subject": subjects.get("Design of Machine Elements"),
                "staff": faculty_staff_map["prof.dverma@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "MECH-DMNA",
                "description": "Stress concentrations, fatigue failure criteria, bolted joints, shafts, gears, and bearing selection.",
                "size": 15,
            },
            {
                "name": "Robotics & Industrial Automation - Elective",
                "course": courses["Mechanical Engineering"],
                "subject": subjects.get("Robotics & Industrial Automation"),
                "staff": faculty_staff_map["prof.mrao@college.edu"],
                "semester": "Semester 7",
                "section": "Elective",
                "join_code": "MECH-ROBO",
                "description": "Forward and inverse kinematics, robot dynamics, trajectory planning, and PLC industrial interfacing.",
                "size": 8,
            },

            # Civil Engineering (5 classes)
            {
                "name": "Structural Analysis & Design - Sec A",
                "course": courses["Civil Engineering"],
                "subject": subjects.get("Structural Analysis & Design"),
                "staff": faculty_staff_map["prof.asharma@college.edu"],
                "semester": "Semester 4",
                "section": "Section A",
                "join_code": "CIVL-STRA",
                "description": "Determinate and indeterminate structures, slope deflection, moment distribution, and stiffness matrices.",
                "size": 22,
            },
            {
                "name": "Concrete Technology & Construction - Sec A",
                "course": courses["Civil Engineering"],
                "subject": subjects.get("Concrete Technology & Construction"),
                "staff": faculty_staff_map["prof.riyer@college.edu"],
                "semester": "Semester 3",
                "section": "Section A",
                "join_code": "CIVL-CNCA",
                "description": "Cement chemistry, aggregate grading, mix proportioning under IS 10262, and non-destructive testing.",
                "size": 20,
            },
            {
                "name": "Geotechnical & Foundation Engineering - Sec A",
                "course": courses["Civil Engineering"],
                "subject": subjects.get("Geotechnical & Foundation Engineering"),
                "staff": faculty_staff_map["prof.pdeshmukh@college.edu"],
                "semester": "Semester 5",
                "section": "Section A",
                "join_code": "CIVL-GEOTA",
                "description": "Soil compaction, consolidation theory, shear strength parameters, shallow and deep pile foundations.",
                "size": 18,
            },
            {
                "name": "Transportation Engineering & Planning - Sec A",
                "course": courses["Civil Engineering"],
                "subject": subjects.get("Transportation Engineering & Planning"),
                "staff": faculty_staff_map["prof.mmishra@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "CIVL-TRNA",
                "description": "Highway geometric alignment, pavement design (IRC 37), traffic flow theory, and signal coordination.",
                "size": 14,
            },
            {
                "name": "Environmental Engineering & Sanitation - Sec A",
                "course": courses["Civil Engineering"],
                "subject": subjects.get("Environmental Engineering & Sanitation"),
                "staff": faculty_staff_map["prof.apandey@college.edu"],
                "semester": "Semester 7",
                "section": "Section A",
                "join_code": "CIVL-ENVA",
                "description": "Water quality criteria, coagulation, sedimentation, biological wastewater treatment, and air quality.",
                "size": 8,
            },

            # Electrical Engineering (5 classes)
            {
                "name": "Power System Operation & Control - Sec A",
                "course": courses["Electrical Engineering"],
                "subject": subjects.get("Power System Operation & Control"),
                "staff": faculty_staff_map["prof.vmenon@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "ELEC-PSCA",
                "description": "Economic dispatch, unit commitment, automatic voltage regulators, frequency control, and contingency analysis.",
                "size": 20,
            },
            {
                "name": "Control Systems Engineering - Sec A",
                "course": courses["Electrical Engineering"],
                "subject": subjects.get("Control Systems Engineering"),
                "staff": faculty_staff_map["prof.stiwari@college.edu"],
                "semester": "Semester 4",
                "section": "Section A",
                "join_code": "ELEC-CSRA",
                "description": "Transfer functions, Routh-Hurwitz stability, root locus analysis, Nyquist plots, and PID compensation.",
                "size": 18,
            },
            {
                "name": "High Voltage Engineering - Sec A",
                "course": courses["Electrical Engineering"],
                "subject": subjects.get("High Voltage Engineering"),
                "staff": faculty_staff_map["prof.nnarayanan@college.edu"],
                "semester": "Semester 7",
                "section": "Section A",
                "join_code": "ELEC-HVGA",
                "description": "Conduction and breakdown in gases, liquids, and solids, Marx impulse generators, and insulation coordination.",
                "size": 12,
            },
            {
                "name": "Embedded Systems Programming - Sec B",
                "course": courses["Electrical Engineering"],
                "subject": subjects.get("Embedded Systems Programming"),
                "staff": faculty_staff_map["prof.asethi@college.edu"],
                "semester": "Semester 5",
                "section": "Section B",
                "join_code": "ELEC-EMBB",
                "description": "ARM Cortex-M architecture, peripheral interfacing via SPI/I2C/UART, and FreeRTOS task scheduling.",
                "size": 14,
            },
            {
                "name": "Smart Grid & Renewable Integration - Honors",
                "course": courses["Electrical Engineering"],
                "subject": subjects.get("Power System Operation & Control"),
                "staff": faculty_staff_map["prof.akapoor@college.edu"],
                "semester": "Semester 8",
                "section": "Honors",
                "join_code": "ELEC-SMART",
                "description": "Microgrid management, solar/wind converter synchronization, and modern synchrophasor PMU networks.",
                "size": 6,
            },

            # Computer Science & Engineering (4 classes)
            {
                "name": "Distributed Systems Architecture - Sec A",
                "course": courses["Computer Science & Engineering"],
                "subject": subjects.get("Distributed Systems Architecture"),
                "staff": faculty_staff_map["prof.sbhardwaj@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "CSE-DSTA",
                "description": "CAP theorem, Raft consensus, vector clocks, gossip protocols, and fault-tolerant storage architectures.",
                "size": 24,
            },
            {
                "name": "Compiler Design & Construction - Sec B",
                "course": courses["Computer Science & Engineering"],
                "subject": subjects.get("Compiler Design & Analysis"),
                "staff": faculty_staff_map["prof.maggarwal@college.edu"],
                "semester": "Semester 5",
                "section": "Section B",
                "join_code": "CSE-CMPB",
                "description": "LL(1) and LR(1) syntax analysis, intermediate representations (SSA), dataflow optimization, and code emission.",
                "size": 18,
            },
            {
                "name": "Computer Graphics & Shading - Sec A",
                "course": courses["Computer Science & Engineering"],
                "subject": subjects.get("Operating Systems Architecture"),
                "staff": faculty_staff_map["prof.kvenkatesh@college.edu"],
                "semester": "Semester 5",
                "section": "Section A",
                "join_code": "CSE-GRPA",
                "description": "Rendering pipelines, rasterization, homogeneous coordinates, ray tracing fundamentals, and GLSL shaders.",
                "size": 14,
            },
            {
                "name": "Software Testing & Automated Verification",
                "course": courses["Computer Science & Engineering"],
                "subject": subjects.get("Software Engineering & Agile"),
                "staff": faculty_staff_map["prof.asood@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "CSE-TSTA",
                "description": "Mutation testing, symbolic execution, concolic testing, fuzzing techniques, and integration pipelines.",
                "size": 10,
            },

            # Information Technology (4 classes)
            {
                "name": "Enterprise Web Applications - Sec B",
                "course": courses["Information Technology"],
                "subject": subjects.get("Web Technologies & Full Stack"),
                "staff": faculty_staff_map["prof.pchoudhury@college.edu"],
                "semester": "Semester 5",
                "section": "Section B",
                "join_code": "IT-ENTB",
                "description": "Micro-frontends, server-side rendering, domain-driven design, and event sourcing architectures.",
                "size": 22,
            },
            {
                "name": "Mobile Application Engineering - Sec A",
                "course": courses["Information Technology"],
                "subject": subjects.get("Software Engineering & Agile"),
                "staff": faculty_staff_map["prof.sgoyal@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "IT-MOBA",
                "description": "Cross-platform mobile frameworks, background synchronization, offline-first caching, and push notifications.",
                "size": 16,
            },
            {
                "name": "Cloud Infrastructure & Container Security",
                "course": courses["Information Technology"],
                "subject": subjects.get("Cloud Computing & DevOps"),
                "staff": faculty_staff_map["prof.vrathore@college.edu"],
                "semester": "Semester 7",
                "section": "Section A",
                "join_code": "IT-CLSC",
                "description": "Kubernetes network policies, eBPF security monitoring, service meshes (Istio), and secret management.",
                "size": 12,
            },
            {
                "name": "Cyber Law, Ethics & Intellectual Property",
                "course": courses["Information Technology"],
                "subject": subjects.get("Computer Networks & Protocols"),
                "staff": faculty_staff_map["prof.sdubey@college.edu"],
                "semester": "Semester 8",
                "section": "Elective",
                "join_code": "IT-LAWE",
                "description": "IT Act provisions, data protection regulation (GDPR/DPDP), software licensing compliance, and ethics.",
                "size": 8,
            },

            # Data Science & Algorithms (4 classes)
            {
                "name": "Deep Learning & Neural Networks - Sec A",
                "course": courses["Data Science & Algorithms"],
                "subject": subjects.get("Deep Learning & Neural Networks"),
                "staff": faculty_staff_map["prof.rnambiar@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "DSA-DLNA",
                "description": "Convolutional networks, recurrent architectures, attention mechanisms, normalization layers, and transformers.",
                "size": 22,
            },
            {
                "name": "Big Data Engineering & Spark Pipelines",
                "course": courses["Data Science & Algorithms"],
                "subject": subjects.get("Big Data Analytics"),
                "staff": faculty_staff_map["prof.cshah@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "DSA-SPRK",
                "description": "Apache Spark RDDs and DataFrames, distributed streaming, Kafka event ingestion, and lakehouse formats.",
                "size": 16,
            },
            {
                "name": "Applied Natural Language Processing - Sec B",
                "course": courses["Data Science & Algorithms"],
                "subject": subjects.get("Applied Natural Language Processing"),
                "staff": faculty_staff_map["prof.atripathi@college.edu"],
                "semester": "Semester 7",
                "section": "Section B",
                "join_code": "DSA-NLPB",
                "description": "Tokenization algorithms, word embeddings (Word2Vec, GloVe), BERT fine-tuning, and text summarization.",
                "size": 12,
            },
            {
                "name": "Reinforcement Learning & Decision Systems",
                "course": courses["Data Science & Algorithms"],
                "subject": subjects.get("Artificial Intelligence & Expert Systems"),
                "staff": faculty_staff_map["prof.pbhattacharya@college.edu"],
                "semester": "Semester 8",
                "section": "Honors",
                "join_code": "DSA-REIN",
                "description": "Policy gradient methods, Actor-Critic models, Deep Q-Networks (DQN), and multi-agent systems.",
                "size": 6,
            },

            # IoT & Cyber Security (4 classes)
            {
                "name": "Wireless Sensor Networks & Protocols - Sec A",
                "course": courses["IoT & Cyber Security"],
                "subject": subjects.get("IoT Architecture & Protocols"),
                "staff": faculty_staff_map["prof.gmukherjee@college.edu"],
                "semester": "Semester 5",
                "section": "Section A",
                "join_code": "IOT-WSNA",
                "description": "Zigbee, LoRaWAN, BLE mesh, energy harvesting routing, and IEEE 802.15.4 link budgets.",
                "size": 18,
            },
            {
                "name": "Ethical Hacking & Red Teaming Lab",
                "course": courses["IoT & Cyber Security"],
                "subject": subjects.get("Cybersecurity & Network Defense"),
                "staff": faculty_staff_map["prof.tjoshi@college.edu"],
                "semester": "Semester 6",
                "section": "Section A",
                "join_code": "IOT-HACK",
                "description": "Reconnaissance, active scanning, privilege escalation vectors, Active Directory exploitation, and evasion.",
                "size": 14,
            },
            {
                "name": "Industrial IoT & SCADA Security",
                "course": courses["IoT & Cyber Security"],
                "subject": subjects.get("IoT Architecture & Protocols"),
                "staff": faculty_staff_map["prof.sbansal@college.edu"],
                "semester": "Semester 7",
                "section": "Section A",
                "join_code": "IOT-SCDA",
                "description": "Modbus/DNP3 protocols, OT network segmentation (Purdue model), and programmable logic controller security.",
                "size": 10,
            },
            {
                "name": "Edge Computing & TinyML Architectures",
                "course": courses["IoT & Cyber Security"],
                "subject": subjects.get("Cybersecurity & Network Defense"),
                "staff": faculty_staff_map["prof.usaxena@college.edu"],
                "semester": "Semester 8",
                "section": "Research",
                "join_code": "IOT-EDGE",
                "description": "Model quantization (INT8), microcontroller neural execution with TensorFlow Lite Micro, and edge inference.",
                "size": 0, # Empty class for edge-case validation
            },
        ]

        new_classes = []
        for cdef in new_classes_def:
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
            new_classes.append((ac, cdef["size"]))

        self.stdout.write(f"[6/13] Academic Classes expanded: {AcademicClass.objects.count()} total classes (Target range: 50-65).")

        # ----------------------------------------------------
        # 7. EXPAND ENROLLMENTS (Baseline: 280, Add: 350 -> Target: 630 [Range 550-700])
        # ----------------------------------------------------
        # Assemble active student pool (all students except STU085 which is intentionally empty)
        all_students_pool = [st_tup[0] for email, st_tup in sorted(students_persona_map.items()) if email != "stu085@student.college.edu"]
        
        # Enforce exactly 350 new enrollments across new classes
        enrollments_added = 0
        target_new_enrollments = 350
        
        # Pre-calculate departmental affinities for realistic cohorts
        for ac, target_size in new_classes:
            if target_size == 0 or ClassEnrollment.objects.count() >= 640:
                continue
            if enrollments_added >= target_new_enrollments:
                break
            
            # Prefer students enrolled in the same course, but also allow inter-disciplinary / minors
            dept_students = [st for st in all_students_pool if st.course_id == ac.course_id]
            other_students = [st for st in all_students_pool if st.course_id != ac.course_id]
            candidate_pool = dept_students + other_students
            
            # Deterministically rotate based on class id
            rot = (ac.id * 7) % len(candidate_pool)
            ordered_pool = candidate_pool[rot:] + candidate_pool[:rot]
            
            # Take up to target_size students, capped by remaining target
            limit = min(target_size, target_new_enrollments - enrollments_added)
            cohort = ordered_pool[:limit]
            
            for st in cohort:
                if ClassEnrollment.objects.count() >= 640:
                    break
                _, created = ClassEnrollment.objects.get_or_create(
                    academic_class=ac,
                    student=st,
                    defaults={'is_active': True}
                )
                if created:
                    enrollments_added += 1
                    if enrollments_added >= target_new_enrollments:
                        break

        self.stdout.write(f"[7/13] Enrollments expanded: {ClassEnrollment.objects.count()} total enrollments (Target range: 550-700).")

        # ----------------------------------------------------
        # 8. EXPAND ASSIGNMENTS (Baseline: 71, Add: 85 -> Target: 156 [Range 140-180])
        # ----------------------------------------------------
        # Generate 2 to 4 assignments per new active class with varying past/upcoming deadlines
        assignment_blueprints = [
            ("MECH-THMA", [
                ("Assignment 1: First & Second Law Cyclic Analyses", "Solve steady-flow energy equations across heat pumps and calculate entropy generation.", -42, "mech_thermo_notes.pdf"),
                ("Assignment 2: Rankine & Brayton Cycle Efficiency Optimization", "Model reheating and regenerative feedwater heating and compare cycle thermal efficiencies.", -24, None),
                ("Assignment 3: Combustion Stoichiometry & Enthalpy of Reaction", "Calculate air-fuel ratios, dew points of combustion products, and adiabatic flame temperature.", 8, None),
            ]),
            ("MECH-FLDA", [
                ("Assignment 1: Hydrostatic Force on Submerged Plane & Curved Surfaces", "Determine center of pressure and resultant force vectors on dam spillway gates.", -38, "mech_fluid_lab.pdf"),
                ("Assignment 2: Navier-Stokes Flow Between Parallel Plates", "Derive velocity profiles for Poiseuille and Couette flows with constant pressure gradients.", -18, None),
                ("Assignment 3: Dimensional Analysis using Buckingham Pi Theorem", "Determine dimensionless groups for drag on streamlined bodies and scale model testing.", 12, None),
            ]),
            ("MECH-HTMA", [
                ("Assignment 1: Multilayer Conduction with Contact Resistance", "Calculate steady-state temperature drops across composite insulation walls.", -35, "mech_heat_catalog.pdf"),
                ("Assignment 2: Forced Convection Heat Transfer Correlations", "Evaluate Nusselt numbers for turbulent flow over tube bundles in cross flow.", -14, None),
                ("Assignment 3: LMTD & NTU Heat Exchanger Analysis", "Size a shell-and-tube counterflow condenser and evaluate fouling factor degradation.", 10, None),
            ]),
            ("MECH-DMNA", [
                ("Assignment 1: Fatigue Life Estimation under Fluctuating Stress", "Apply Goodman and Soderberg lines to design alloy shafts under cyclic bending.", -32, "mech_cad_brief.pdf"),
                ("Assignment 2: Spur & Helical Gear Tooth Bending Failure Analysis", "Calculate Lewis form factor and AGMA bending stress equations for high-torque transmissions.", -12, None),
                ("Assignment 3: Hydrodynamic Journal Bearing Lubrication", "Compute Sommerfeld number, minimum oil film thickness, and viscous power dissipation.", 9, None),
            ]),
            ("MECH-ROBO", [
                ("Assignment 1: Denavit-Hartenberg (D-H) Parameter Formulation", "Derive homogenous transformation matrices for a 6-DOF industrial manipulator arm.", -28, "mech_robotics_code.txt"),
                ("Assignment 2: Jacobian Matrix & Singularity Avoidance", "Compute analytical Jacobian and identify wrist/elbow kinematic singularities.", 11, None),
            ]),
            ("CIVL-STRA", [
                ("Assignment 1: Three-Moment Equation for Continuous Beams", "Calculate support bending moments and draw shear force diagrams under differential settlement.", -40, "civ_struct_codes.pdf"),
                ("Assignment 2: Moment Distribution Method for Sway Frames", "Analyze unbraced portal frames subjected to lateral wind loads and gravity combinations.", -22, None),
                ("Assignment 3: Direct Stiffness Matrix Analysis of Plane Trusses", "Formulate global structure stiffness matrix and solve joint displacements via Cholesky.", 14, None),
            ]),
            ("CIVL-CNCA", [
                ("Assignment 1: Concrete Mix Proportioning under IS 10262", "Design M35 concrete mix with fly ash replacement and superplasticizer dosage optimization.", -36, "civ_concrete_mix.pdf"),
                ("Assignment 2: Non-Destructive Testing (Rebound Hammer & UPV)", "Analyze ultrasonic pulse velocity readings across reinforced columns to identify voids.", -16, None),
                ("Assignment 3: Fiber-Reinforced & Self-Compacting Concrete Evaluation", "Evaluate slump flow, V-funnel, and L-box test metrics against EFNARC criteria.", 8, None),
            ]),
            ("CIVL-GEOTA", [
                ("Assignment 1: Terzaghi 1D Consolidation Settlement Calculation", "Determine preconsolidation stress and time-rate of settlement for soft clay strata.", -34, "civ_geotech_bore.pdf"),
                ("Assignment 2: Mohr-Coulomb Triaxial Shear Failure Envelope", "Plot effective stress Mohr circles and extract cohesion and friction angle parameters.", -15, None),
                ("Assignment 3: Ultimate Bearing Capacity of Driven Pile Groups", "Calculate pile group efficiency and block failure modes in cohesive soil formations.", 7, None),
            ]),
            ("CIVL-TRNA", [
                ("Assignment 1: Highway Horizontal Curve & Transition Spiral Design", "Calculate super-elevation, widening requirements, and stopping sight distance at 100 km/h.", -30, "civ_trans_plan.pdf"),
                ("Assignment 2: Flexible Pavement Design per IRC 37-2018", "Compute cumulative equivalent standard axles (MSA) and fatigue/rutting strains.", -10, None),
                ("Assignment 3: Webster Traffic Signal Timing Optimization", "Determine optimum cycle lengths and green splits for isolated four-arm intersections.", 15, None),
            ]),
            ("CIVL-ENVA", [
                ("Assignment 1: Coagulation Jar Test & Flocculation Kinetics", "Determine optimum alum dosage and velocity gradient G for surface water treatment.", -26, "civ_env_sampling.pdf"),
                ("Assignment 2: Activated Sludge Process & Clarifier Design", "Calculate hydraulic retention time, mean cell residence time, and oxygen transfer rate.", 6, None),
            ]),
            ("ELEC-PSCA", [
                ("Assignment 1: Newton-Raphson Power Flow Formulation", "Formulate Jacobian matrix for IEEE 14-bus test system with slack and PV buses.", -44, "elec_power_grid.pdf"),
                ("Assignment 2: Equal Area Criterion for Transient Stability", "Compute critical clearing angle and clearing time during 3-phase symmetrical bus fault.", -20, None),
                ("Assignment 3: Economic Load Dispatch with B-Loss Coefficients", "Implement lambda-iteration technique with generator generation limits and transmission losses.", 10, None),
            ]),
            ("ELEC-CSRA", [
                ("Assignment 1: Root Locus Construction & Damping Factor Analysis", "Plot open-loop pole loci and design lead-lag compensators meeting percent overshoot.", -38, "elec_bode_plot.pdf"),
                ("Assignment 2: Frequency Response & Nyquist Stability Criterion", "Evaluate gain margin, phase margin, and encirclement of -1+j0 point for non-minimum phase plants.", -16, None),
                ("Assignment 3: State Space Controllability & Pole Placement", "Compute Kalman controllability matrix and design state feedback gains via Ackermann's formula.", 8, None),
            ]),
            ("ELEC-HVGA", [
                ("Assignment 1: Townsend Ionization & Streamer Breakdown Breakdown", "Calculate primary and secondary ionization coefficients across uniform electric field gaps.", -32, "elec_high_volt.pdf"),
                ("Assignment 2: Multi-Stage Marx Impulse Generator Simulation", "Select charging resistors and wavefront/wavetail shaping capacitors for 1.2/50 us impulse wave.", 12, None),
            ]),
            ("ELEC-EMBB", [
                ("Assignment 1: Bare-Metal Cortex-M DMA & ADC Interfacing", "Write low-level peripheral drivers configuring circular buffer ADC sampling over DMA.", -28, None),
                ("Assignment 2: FreeRTOS Mutex & Priority Inversion Avoidance", "Demonstrate priority inheritance protocols preventing deadlock across real-time audio threads.", 9, None),
            ]),
            ("ELEC-SMART", [
                ("Assignment 1: Microgrid Frequency Islanding & Droop Control", "Simulate P-f and Q-V droop characteristic controllers in converter-dominated islanded grids.", -22, None),
            ]),
            ("CSE-DSTA", [
                ("Assignment 1: Raft Consensus Leader Election Simulation", "Implement randomized election timeouts, heartbeat RPCs, and term increments in Python.", -40, "cs_dist_raft.pdf"),
                ("Assignment 2: Vector Clocks & Causal Consistency Tracker", "Track event causality in asynchronous messaging nodes and detect concurrent write conflicts.", -18, None),
                ("Assignment 3: Consistent Hashing Ring with Virtual Nodes", "Implement chord-like DHT key distribution and benchmark load skew across heterogeneous nodes.", 11, None),
            ]),
            ("CSE-CMPB", [
                ("Assignment 1: LALR(1) Parsing Table Generation", "Compute LR(0) items, lookahead sets, and resolve shift-reduce ambiguities for grammars.", -34, None),
                ("Assignment 2: Static Single Assignment (SSA) Dominator Trees", "Compute dominance frontiers and insert phi-functions for intra-procedural registers.", -12, None),
                ("Assignment 3: Loop Invariant Code Motion & Common Subexpression Elimination", "Implement dataflow analysis optimization passes on intermediate three-address code.", 14, None),
            ]),
            ("CSE-GRPA", [
                ("Assignment 1: 3D Perspective Projection & Clipping Pipeline", "Implement Cohen-Sutherland line clipping and perspective division matrices without libraries.", -30, None),
                ("Assignment 2: Phong Specular Lighting Shader in GLSL", "Write vertex and fragment shaders computing ambient, diffuse, and blinn-phong specular highlights.", 8, None),
            ]),
            ("CSE-TSTA", [
                ("Assignment 1: Concolic Execution & Automated Path Exploration", "Utilize SMT solvers to generate branch coverage test inputs traversing deep conditional trees.", -25, None),
                ("Assignment 2: Mutation Testing Operator Benchmark", "Evaluate test suite mutation score against arithmetic, relational, and statement deletion mutants.", 10, None),
            ]),
            ("IT-ENTB", [
                ("Assignment 1: Domain-Driven Design Aggregates & Value Objects", "Structure an e-commerce order fulfillment domain using bounded contexts and repository patterns.", -36, None),
                ("Assignment 2: Event Sourcing & CQRS Projections", "Implement asynchronous write commands publishing domain events to materialized query read models.", -15, None),
                ("Assignment 3: Zero-Trust Microservice Mutual TLS Authentication", "Configure SPIFFE/SPIRE workload identities and token exchange middleware.", 12, None),
            ]),
            ("IT-MOBA", [
                ("Assignment 1: Offline-First SQLite Synchronization Engine", "Build a mobile data cache resolving optimistic update conflicts with server timestamps.", -32, None),
                ("Assignment 2: Background Location Tracking & Geofencing", "Implement energy-efficient OS location listeners with adaptive throttling algorithms.", 7, None),
            ]),
            ("IT-CLSC", [
                ("Assignment 1: Kubernetes RBAC & Pod Security Standards", "Author constrained ServiceAccount policies and restrict privilege escalation in container clusters.", -28, None),
                ("Assignment 2: eBPF Network Observability & Kernel Tracing", "Trace HTTP request latency and syscall anomalies using Cilium/Tetragon kernel probes.", 9, None),
            ]),
            ("IT-LAWE", [
                ("Assignment 1: Digital Personal Data Protection (DPDP) Compliance Audit", "Conduct a data protection impact assessment identifying consent managers and cross-border risks.", -20, None),
            ]),
            ("DSA-DLNA", [
                ("Assignment 1: ResNet Residual Blocks from Scratch", "Implement skip connections, bottleneck blocks, and batch normalization layers in PyTorch.", -42, "cs_dl_transformer.pdf"),
                ("Assignment 2: Multi-Head Scaled Dot-Product Attention Mechanism", "Implement key, query, value projections and causal mask computation for autoregressive decoders.", -20, None),
                ("Assignment 3: Diffusion Probabilistic Models for Generative Sampling", "Implement forward Markov noise addition and reverse denoising U-Net score matching steps.", 10, None),
            ]),
            ("DSA-SPRK", [
                ("Assignment 1: Distributed Log Aggregation with Spark Structured Streaming", "Process 100,000 requests/sec with watermarking and tumbling event-time windows.", -36, None),
                ("Assignment 2: GraphX Connected Components & PageRank", "Analyze large-scale social network citation graphs using Pregel message passing API.", -14, None),
                ("Assignment 3: Delta Lake ACID Transactions & Time Travel Queries", "Perform concurrent UPSERT merge statements and query historical snapshot commits.", 12, None),
            ]),
            ("DSA-NLPB", [
                ("Assignment 1: Byte-Pair Encoding (BPE) Subword Tokenizer", "Train a custom vocabulary merging frequent byte pairs and evaluate out-of-vocabulary compression.", -30, None),
                ("Assignment 2: Cross-Encoder Re-Ranking for Semantic Search", "Fine-tune sentence transformers with contrastive margin loss for dense passage retrieval.", 9, None),
            ]),
            ("DSA-REIN", [
                ("Assignment 1: Proximal Policy Optimization (PPO) Clipped Objective", "Train a continuous action pendulum agent evaluating generalized advantage estimation (GAE).", -22, None),
            ]),
            ("IOT-WSNA", [
                ("Assignment 1: LoRaWAN Link Budget & Spreading Factor Optimization", "Calculate path loss over urban terrain and dynamically adapt spreading factor SF7-SF12.", -35, None),
                ("Assignment 2: RPL Routing Protocol for Low-Power and Lossy Networks", "Construct Destination-Oriented Directed Acyclic Graphs (DODAG) using Objective Function 0.", -14, None),
                ("Assignment 3: Energy-Harvesting Duty Cycle Sleep Scheduling", "Model supercapacitor discharge rates and optimize MCU deep-sleep wake cycles.", 8, None),
            ]),
            ("IOT-HACK", [
                ("Assignment 1: Buffer Overflow & Return-Oriented Programming (ROP)", "Chain gadget addresses to bypass Data Execution Prevention (DEP) in x86-64 binary.", -30, None),
                ("Assignment 2: Active Directory Kerberoasting & Golden Ticket Attacks", "Extract service tickets from SPNs, perform offline cracking, and analyze ticket grant forging.", 11, None),
            ]),
            ("IOT-SCDA", [
                ("Assignment 1: Modbus TCP Packet Injection & Register Tampering", "Analyze unauthenticated coil force commands and implement HMAC cryptographic wrappers.", -24, None),
                ("Assignment 2: IEC 62443 Security Level Gap Analysis for Substation", "Perform zone and conduit threat modeling for utility automated distribution.", 14, None),
            ]),
        ]

        class_map = {ac.join_code: ac for ac, _ in new_classes}
        assignments_added = 0
        target_new_assignments = 85
        created_phase11_assignments = []

        for code, asg_items in assignment_blueprints:
            ac = class_map.get(code)
            if not ac:
                continue
            if assignments_added >= target_new_assignments:
                break
            
            for title, desc, days_offset, att_key in asg_items:
                if assignments_added >= target_new_assignments:
                    break
                
                asg = Assignment.objects.filter(academic_class=ac, title=title).first()
                due_dt = now + timedelta(days=days_offset)
                att_path = new_sample_attachments.get(att_key) if att_key else None
                
                if not asg:
                    asg = Assignment.objects.create(
                        title=title,
                        description=desc,
                        academic_class=ac,
                        created_by=ac.staff,
                        due_date=due_dt,
                        is_active=True
                    )
                    assignments_added += 1
                if att_path and not asg.attachment:
                    asg.attachment.name = att_path
                    asg.save(update_fields=['attachment'])
                
                created_phase11_assignments.append(asg)

        self.stdout.write(f"[8/13] Assignments expanded: {Assignment.objects.count()} total assignments (Target range: 140-180).")

        # ----------------------------------------------------
        # 9. EXPAND SUBMISSIONS (Baseline: 468, Target range: 900-1200)
        # ----------------------------------------------------
        # Include candidate assignments across all classes
        candidate_assignments = list(created_phase11_assignments)
        submissions_added = 0

        submission_files_pool = [
            new_sample_attachments["sub_stu036.pdf"],
            new_sample_attachments["sub_stu037.pdf"],
            new_sample_attachments["sub_stu038.pdf"],
            new_sample_attachments["sub_stu046.pdf"],
            new_sample_attachments["sub_stu066.txt"],
            new_sample_attachments["sub_stu073.txt"],
        ]

        for asg in candidate_assignments:
            if StudentSubmission.objects.count() >= 1050:
                break
            
            # Submissions are ONLY generated for students enrolled in that assignment's class
            enrolled_students = list(ClassEnrollment.objects.filter(
                academic_class=asg.academic_class,
                is_active=True
            ).select_related('student__admin'))

            for enr in enrolled_students:
                if StudentSubmission.objects.count() >= 1050:
                    break
                
                st = enr.student
                email = st.admin.email
                _, ptype = students_persona_map.get(email, (st, "AVERAGE"))

                # Decide if student submitted based on persona
                should_submit = False
                status = "SUBMITTED"
                feedback = ""
                rev_dt = None

                if ptype == "HIGH":
                    should_submit = True
                    status = "APPROVED" if random.random() < 0.88 else "REVIEWED"
                    feedback = random.choice([
                        "Rigorous work. Proofs and numerical calculations are fully verified.",
                        "Excellent laboratory analysis and clear experimental documentation.",
                        "High quality solution covering all requirements thoroughly.",
                    ])
                    submitted_dt = asg.due_date - timedelta(days=random.randint(1, 4), hours=random.randint(2, 10))
                    rev_dt = submitted_dt + timedelta(days=1)
                elif ptype == "AVERAGE":
                    should_submit = random.random() < 0.88
                    status = random.choice(["APPROVED", "REVIEWED", "SUBMITTED"])
                    feedback = "Satisfactory submission. Minor improvements suggested for formatting." if status != "SUBMITTED" else ""
                    submitted_dt = asg.due_date - timedelta(hours=random.randint(2, 30))
                    rev_dt = submitted_dt + timedelta(days=1) if status != "SUBMITTED" else None
                elif ptype == "LOW_ATTENDANCE":
                    should_submit = random.random() < 0.82
                    status = random.choice(["APPROVED", "REVIEWED"])
                    feedback = "Sound theoretical comprehension. Please ensure regular attendance in discussion sessions."
                    submitted_dt = asg.due_date - timedelta(hours=random.randint(1, 15))
                    rev_dt = submitted_dt + timedelta(days=1)
                elif ptype == "AT_RISK":
                    should_submit = random.random() < 0.45
                    status = random.choice(["REVISION_REQUESTED", "SUBMITTED"])
                    feedback = "Incomplete submission. Test cases failing for required edge conditions. Resubmit." if status == "REVISION_REQUESTED" else ""
                    submitted_dt = asg.due_date + timedelta(hours=random.randint(2, 28)) # Late submission
                    rev_dt = submitted_dt + timedelta(days=1) if status == "REVISION_REQUESTED" else None
                elif ptype == "PARTIAL":
                    should_submit = random.random() < 0.60
                    status = "SUBMITTED"
                    submitted_dt = asg.due_date - timedelta(hours=random.randint(4, 18))
                else: # MINIMAL
                    should_submit = False

                if should_submit:
                    sub, created = StudentSubmission.objects.get_or_create(
                        assignment=asg,
                        student=st,
                        defaults={
                            'status': status,
                            'faculty_feedback': feedback,
                            'submission_text': f"Official academic submission for {asg.title}.\nStudent: {st.admin.first_name} {st.admin.last_name}",
                            'reviewed_at': rev_dt,
                        }
                    )
                    if created:
                        sub.submission_file.name = random.choice(submission_files_pool)
                        sub.save(update_fields=['submission_file'])
                        submissions_added += 1

        self.stdout.write(f"[9/13] Student Submissions expanded: {StudentSubmission.objects.count()} total submissions (Target range: 900-1200).")

        # ----------------------------------------------------
        # 10. EXPAND ATTENDANCE (Baseline: 138 sessions, 2999 reports -> Target range: 275-350 sessions, 6000-7500 reports)
        # ----------------------------------------------------
        weekday_calendar = []
        curr = today - timedelta(days=70)
        while curr <= today:
            if curr.weekday() < 5:  # Mon to Fri
                weekday_calendar.append(curr)
            curr += timedelta(days=1)

        target_total_sessions = 325
        target_total_reports = 6750

        # Create sessions across new active classes
        for ac, target_size in new_classes:
            if target_size == 0:
                continue
            if Attendance.objects.count() >= target_total_sessions:
                break
            
            enrolled = list(ClassEnrollment.objects.filter(academic_class=ac, is_active=True).select_related('student__admin'))
            if not enrolled:
                continue
            
            # 10 to 12 sessions per class
            class_dates = [d for i, d in enumerate(weekday_calendar) if (i + ac.id * 2) % 3 == 0][:12]
            
            for s_date in class_dates:
                if Attendance.objects.count() >= target_total_sessions:
                    break
                
                att_session = Attendance.objects.filter(academic_class=ac, date=s_date).first()
                if not att_session:
                    att_session = Attendance.objects.create(
                        session=session_current,
                        subject=ac.subject if ac.subject else subjects[list(subjects.keys())[0]],
                        academic_class=ac,
                        date=s_date
                    )
                
                # Generate attendance reports for enrolled students
                for enr in enrolled:
                    if AttendanceReport.objects.count() >= target_total_reports:
                        break
                    
                    st = enr.student
                    email = st.admin.email
                    _, ptype = students_persona_map.get(email, (st, "AVERAGE"))
                    
                    if ptype == "HIGH":
                        present = random.random() < 0.97
                    elif ptype == "AVERAGE":
                        present = random.random() < 0.84
                    elif ptype == "LOW_ATTENDANCE":
                        present = random.random() < 0.58
                    elif ptype == "AT_RISK":
                        present = random.random() < 0.48
                    elif ptype == "PARTIAL":
                        present = random.random() < 0.68
                    else:
                        present = False
                    
                    AttendanceReport.objects.get_or_create(
                        attendance=att_session,
                        student=st,
                        defaults={'status': present}
                    )

        # Ensure reports reach within 6000-7500 by augmenting populated classes if needed
        if AttendanceReport.objects.count() < 6400:
            for ac in AcademicClass.objects.all():
                if AttendanceReport.objects.count() >= 6700:
                    break
                if Attendance.objects.count() >= target_total_sessions:
                    break
                enrolled = list(ClassEnrollment.objects.filter(academic_class=ac, is_active=True).select_related('student__admin'))
                if len(enrolled) < 14:
                    continue
                for s_date in weekday_calendar[:15]:
                    if AttendanceReport.objects.count() >= 6700:
                        break
                    if Attendance.objects.count() >= target_total_sessions:
                        break
                    att_session, _ = Attendance.objects.get_or_create(
                        academic_class=ac,
                        date=s_date,
                        defaults={
                            'session': session_current,
                            'subject': ac.subject if ac.subject else subjects[list(subjects.keys())[0]],
                        }
                    )
                    for enr in enrolled:
                        if AttendanceReport.objects.count() >= 6700:
                            break
                        st = enr.student
                        email = st.admin.email
                        _, ptype = students_persona_map.get(email, (st, "AVERAGE"))
                        present = random.random() < (0.96 if ptype == "HIGH" else 0.82 if ptype == "AVERAGE" else 0.55)
                        AttendanceReport.objects.get_or_create(
                            attendance=att_session,
                            student=st,
                            defaults={'status': present}
                        )

        self.stdout.write(f"[10/13] Attendance expanded: {Attendance.objects.count()} sessions, {AttendanceReport.objects.count()} reports (Targets: 275-350 sessions, 6000-7500 reports).")

        # ----------------------------------------------------
        # 11. EXPAND NOTICES (Baseline: 12 College, 48 Class -> Target: 28 College, 106 Class)
        # ----------------------------------------------------
        admin_user = CustomUser.objects.filter(user_type=1).first()
        new_college_notices = [
            ("Annual Research & Innovation Grant Scheme 2024-25",
             "The Institutional Innovation Council announces competitive seed funding grants up to INR 2,50,000 for student-faculty collaborative research projects. Applications close by month-end.",
             True, new_sample_attachments["notices_conference.pdf"]),
            ("Summer Research Internship Opportunities at National Labs",
             "Pre-final year undergraduate students with CGPA above 8.0 are invited to apply for sponsored summer internship fellowships at national defense and aerospace laboratories.",
             False, new_sample_attachments["notices_internship.pdf"]),
            ("Institute Merit-cum-Means Financial Aid Notification",
             "Applications for tuition fee waivers and semester endowment stipends are now live on the student portal. Eligible students must submit income certificates before the deadline.",
             True, new_sample_attachments["notices_scholarship.pdf"]),
            ("Campus Laboratory Safety & Chemical Hazard Protocol Compliance",
             "All instructional and research laboratories must strictly comply with updated hazardous materials management protocols. Lab coats and safety goggles remain mandatory in all workshops.",
             False, new_sample_attachments["notices_lab_safety.pdf"]),
            ("Distinguished Guest Lecture on Quantum Information Science",
             "Distinguished Scientist Dr. K. Radhakrishnan will deliver a keynote address on superconducting qubits and fault-tolerant quantum algorithms in the main auditorium this Thursday.",
             False, None),
            ("Semester Mid-Term Break Administrative Circular",
             "Instructional classes will remain suspended during the designated mid-semester recess week. Research laboratories and central computing facilities will remain operational for project scholars.",
             False, None),
            ("Intellectual Property & Patent Prosecution Support Desk",
             "The IP Cell is offering dedicated legal consultation and prior-art search assistance for students and faculty filing utility patents originating from campus capstone prototypes.",
             False, None),
            ("Inter-Collegiate Debate & Model United Nations Conference",
             "The Literary and Debating Society announces registrations open for the annual Inter-Collegiate Parliamentary Debate. Delegate allocations will be made on a first-come basis.",
             False, None),
            ("Health & Wellness Center: Free Annual Health Checkup Camp",
             "A comprehensive medical and dental screening camp will be conducted across campus hostels next week in collaboration with the Apollo Hospitals medical outreach wing.",
             False, None),
            ("Alumni Mentorship Network Registration Call",
             "Senior year students can now connect with global alumni leaders working across Fortune 500 technology firms for one-on-one resume reviews, career guidance, and mock technical interviews.",
             False, None),
            ("Campus Sustainable Energy & Solar Canopy Inauguration",
             "The institute has commissioned a 500kW rooftop solar photovoltaic installation across Academic Blocks A through F, reinforcing our institutional commitment to green energy.",
             False, None),
            ("Code of Conduct During University Mid-Term Examinations",
             "Students are reminded that possession of unauthorized electronic wearables, programmable devices, or notes inside the examination hall warrants immediate disqualification under malpractice statutes.",
             False, None),
            ("Industry Advisory Council Curriculum Review Forum",
             "The academic council has concluded consultations with tier-1 technology partners to integrate generative AI engineering and cloud orchestration modules into engineering curricula.",
             False, None),
            ("Women in STEM Leadership Conclave 2025",
             "An executive symposium celebrating outstanding contributions of women in engineering and computational sciences will be hosted in Seminar Hall 1 with distinguished industry speakers.",
             False, None),
            ("Hostel Maintenance & High-Speed Optical Fiber Upgrade",
             "The campus IT Infrastructure division will perform routine fiber backbone optimization across all student residence halls between 1:00 AM and 5:00 AM on Sunday.",
             False, None),
            ("Departmental Technical Magazines: Call for Articles",
             "Student editorial boards are inviting technical essays, research project summaries, and code walk-throughs for the upcoming biannual departmental publications.",
             False, None),
        ]

        for title, content, pinned, att_path in new_college_notices:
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

        # Add 58 Class Notices
        class_notice_snippets = [
            ("Laboratory Experiment Pre-Lab Preparation Checklist",
             "Students must review the circuit diagrams and safety specifications before entering the scheduled laboratory session. Pre-lab calculations must be verified in workbooks.",
             True, "mech_fluid_lab.pdf"),
            ("Mid-Term Exam Syllabus Breakdown & Reference Chapters",
             "The upcoming mid-term evaluation will encompass modules 1 through 3. Please refer to standard textbook worked examples and homework sets.",
             False, None),
            ("Office Hours Consultation and Problem Solving Slot",
             "An additional academic review session has been scheduled for Friday afternoon between 3:00 PM and 5:00 PM in Faculty Office Block.",
             False, None),
        ]

        class_notices_added = 0
        target_class_notices = 58

        for ac, target_size in new_classes:
            if target_size == 0 or Notice.objects.filter(scope='CLASS').count() >= 108:
                continue
            if class_notices_added >= target_class_notices:
                break
            
            for suffix, text, pin, att_key in class_notice_snippets:
                if class_notices_added >= target_class_notices:
                    break
                
                ntitle = f"[{ac.section if ac.section else 'Class'}] {suffix}"
                cln = Notice.objects.filter(academic_class=ac, title=ntitle).first()
                if not cln:
                    cln = Notice.objects.create(
                        title=ntitle,
                        content=text,
                        scope='CLASS',
                        academic_class=ac,
                        created_by=ac.staff.admin,
                        is_pinned=pin
                    )
                    class_notices_added += 1
                if att_key and new_sample_attachments.get(att_key) and not cln.attachment:
                    cln.attachment.name = new_sample_attachments[att_key]
                    cln.save(update_fields=['attachment'])

        self.stdout.write(f"[11/13] Notices expanded: {Notice.objects.filter(scope='COLLEGE').count()} College, {Notice.objects.filter(scope='CLASS').count()} Class (Targets: 25-30 College, 90-120 Class).")

        # ----------------------------------------------------
        # 12. EXPAND ASSESSMENTS & MARKS (Baseline: 73 assessments, 1613 marks -> Target: 145-180 assessments, 3200-4000 marks)
        # ----------------------------------------------------
        assessment_templates = [
            ("Internal Assessment 1 (IA-1)", "INTERNAL", Decimal('20.00'), -48),
            ("Mid-Term Theory Examination", "MID_TERM", Decimal('50.00'), -26),
            ("Surprise Quiz & Concept Evaluation", "UNIT_TEST", Decimal('10.00'), -16),
            ("Practical Lab Assessment & Viva", "PRACTICAL", Decimal('25.00'), -6),
            ("Continuous Internal Evaluation (IA-2)", "INTERNAL", Decimal('20.00'), -36),
            ("End-Term Semester Examination", "END_TERM", Decimal('100.00'), 14),
        ]

        target_total_assessments = 168
        target_total_marks = 3550

        for ac, target_size in new_classes:
            if target_size == 0:
                continue
            if Assessment.objects.count() >= target_total_assessments:
                break
            
            enrolled = list(ClassEnrollment.objects.filter(academic_class=ac, is_active=True).select_related('student__admin'))
            if not enrolled:
                continue
            
            for atitle, atype, max_m, days_offset in assessment_templates:
                if Assessment.objects.count() >= target_total_assessments:
                    break
                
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

        # Ensure assessments count is in range 145-180 (target: 176)
        target_final_assessments = 176
        if Assessment.objects.count() < target_final_assessments:
            for ac, sz in new_classes:
                if sz < 14:
                    continue
                if Assessment.objects.count() >= target_final_assessments:
                    break
                extra_title = f"Review & Problem Solving Test {Assessment.objects.filter(academic_class=ac).count() + 1}"
                if not Assessment.objects.filter(academic_class=ac, title=extra_title).exists():
                    Assessment.objects.create(
                        academic_class=ac,
                        title=extra_title,
                        assessment_type='UNIT_TEST',
                        max_marks=Decimal('20.00'),
                        date=today - timedelta(days=15),
                        created_by=ac.staff
                    )

        # Grade marks across all assessments for enrolled students to reach target range 3200-4000
        for assmt in Assessment.objects.all():
            if StudentMark.objects.count() >= target_total_marks:
                break
            
            enrolled = list(ClassEnrollment.objects.filter(academic_class=assmt.academic_class, is_active=True).select_related('student__admin'))
            max_m = assmt.max_marks
            max_f = float(max_m)

            for enr in enrolled:
                if StudentMark.objects.count() >= target_total_marks:
                    break
                
                st = enr.student
                if StudentMark.objects.filter(assessment=assmt, student=st).exists():
                    continue

                email = st.admin.email
                _, ptype = students_persona_map.get(email, (st, "AVERAGE"))
                
                if assmt.assessment_type == "END_TERM" and random.random() > 0.65:
                    continue
                
                if ptype == "HIGH":
                    pct = random.uniform(0.86, 0.98)
                    remarks = random.choice(["Outstanding performance", "Excellent conceptual clarity", "Top ranking script"])
                elif ptype == "AVERAGE":
                    pct = random.uniform(0.62, 0.83)
                    remarks = random.choice(["Good work", "Satisfactory comprehension", "Steady academic progress"])
                elif ptype == "LOW_ATTENDANCE":
                    pct = random.uniform(0.70, 0.86)
                    remarks = "High conceptual aptitude; must maintain attendance compliance"
                elif ptype == "AT_RISK":
                    pct = random.uniform(0.35, 0.56)
                    remarks = random.choice(["Needs remedial mentoring", "Review fundamental theorems", "Below passing threshold"])
                elif ptype == "PARTIAL":
                    pct = random.uniform(0.52, 0.72)
                    remarks = "Fair effort"
                else:
                    pct = random.uniform(0.40, 0.60)
                    remarks = ""
                
                score = Decimal(str(round(max_f * pct, 2)))
                score = max(Decimal('0.00'), min(score, max_m))
                
                StudentMark.objects.create(
                    assessment=assmt,
                    student=st,
                    marks_obtained=score,
                    remarks=remarks
                )

        # ----------------------------------------------------
        # 13. EXACT TARGET RANGE CALIBRATION & SAFETY
        # ----------------------------------------------------
        # Prune zero-activity enrollments if count exceeds target range (550-700)
        target_cap_enrollments = 640
        current_enrs = ClassEnrollment.objects.count()
        if current_enrs > target_cap_enrollments:
            excess = current_enrs - target_cap_enrollments
            to_delete = []
            for enr in ClassEnrollment.objects.order_by('-id'):
                has_sub = StudentSubmission.objects.filter(assignment__academic_class=enr.academic_class, student=enr.student).exists()
                has_att = AttendanceReport.objects.filter(attendance__academic_class=enr.academic_class, student=enr.student).exists()
                has_mark = StudentMark.objects.filter(assessment__academic_class=enr.academic_class, student=enr.student).exists()
                if not has_sub and not has_att and not has_mark:
                    to_delete.append(enr.id)
                    if len(to_delete) >= excess:
                        break
            ClassEnrollment.objects.filter(id__in=to_delete).delete()

        # Prune excess class notices if count exceeds target range (90-120)
        target_cap_notices = 108
        current_cnotices = Notice.objects.filter(scope='CLASS').count()
        if current_cnotices > target_cap_notices:
            excess_n = current_cnotices - target_cap_notices
            del_notice_ids = list(Notice.objects.filter(scope='CLASS').order_by('-id')[:excess_n].values_list('id', flat=True))
            Notice.objects.filter(id__in=del_notice_ids).delete()

        self.stdout.write(f"[12/13] Examination & Marks expanded: {Assessment.objects.count()} assessments, {StudentMark.objects.count()} marks (Targets: 145-180 assessments, 3200-4000 marks).")

        # ----------------------------------------------------
        # 14. COMPLETION CONFIRMATION
        # ----------------------------------------------------
        self.stdout.write(self.style.SUCCESS("Phase 11A Large Data Expansion completed successfully!"))
