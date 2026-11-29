@echo off
title College ERP - Starting Server
color 0A

echo.
echo  ======================================================
echo     College ERP - Academic Management System
echo  ======================================================
echo.

:: Navigate to the project root directory
cd /d "%~dp0"

:: Detect and activate virtual environment if present
if exist "venv\Scripts\activate.bat" (
    echo  [INFO] Activating virtual environment: venv
    call "venv\Scripts\activate.bat"
    goto :venv_done
)
if exist ".venv\Scripts\activate.bat" (
    echo  [INFO] Activating virtual environment: .venv
    call ".venv\Scripts\activate.bat"
    goto :venv_done
)
if exist "env\Scripts\activate.bat" (
    echo  [INFO] Activating virtual environment: env
    call "env\Scripts\activate.bat"
    goto :venv_done
)
:venv_done

echo  [1/4] Checking Python installation...
set "PY_CMD="
python --version >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
) else (
    py --version >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=py"
    )
)

if "%PY_CMD%"=="" (
    echo  [ERROR] Python is not installed or not found in PATH.
    echo  Please install Python 3.8+ or activate your virtual environment.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('%PY_CMD% --version') do echo  [OK] Found %%i.
echo.

echo  [2/4] Verifying dependencies...
%PY_CMD% -c "import django, PIL, requests, whitenoise" >nul 2>&1
if errorlevel 1 (
    echo  [INFO] Installing / updating required dependencies from requirements.txt...
    %PY_CMD% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo  [ERROR] Failed to install dependencies from requirements.txt.
        pause
        exit /b 1
    )
    echo  [OK] Dependencies installed successfully.
) else (
    echo  [OK] Dependencies verified.
)
echo.

:: Ensure static_collected directory exists to suppress Whitenoise warning
if not exist "static_collected" (
    mkdir "static_collected" >nul 2>&1
)

echo  [3/4] Applying database migrations...
%PY_CMD% manage.py migrate --noinput
if errorlevel 1 (
    echo  [ERROR] Failed to apply database migrations.
    pause
    exit /b 1
)
echo  [OK] Database up to date.
echo.

echo  [4/4] Starting College ERP Server...
echo.
echo  ======================================================
echo   College ERP is running at: http://127.0.0.1:8000/
echo  ------------------------------------------------------
echo   Default Credentials (Detailed list in DEMO_CREDENTIALS.md):
echo     - Administrator: admin@admin.com / admin
echo     - Faculty (CSE): prof.sharma@college.edu / Demo@Password123
echo     - Faculty (DS):  prof.patel@college.edu / Demo@Password123
echo     - Student (Top): stu001@student.college.edu / Demo@Password123
echo     - Student (Avg): stu009@student.college.edu / Demo@Password123
echo     - Student (Risk):stu026@student.college.edu / Demo@Password123
echo     - Legacy Staff:  staffone@staff.com / staffone
echo     - Legacy Student:studentone@student.com / studentone
echo  ------------------------------------------------------
echo   Academic Modules: Attendance, Assignments, Notices, Marks
echo   Press Ctrl+C in this terminal window to stop the server.
echo  ======================================================
echo.

:: Open default browser after a short delay
start "" /b cmd /c "ping 127.0.0.1 -n 3 >nul && start http://127.0.0.1:8000/"

:: Start Django development server
%PY_CMD% manage.py runserver 127.0.0.1:8000

pause
