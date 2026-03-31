@echo off
echo Starting Ha Tang TCTT Manager 2026...

:: Kiem tra xem Python co ton tai khong
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo Python khong ton tai. Vui long cai dat Python va them vao PATH.
    pause
    exit
)

:: Tao moi truong ao neu chua co
IF NOT EXIST "venv" (
    echo Dang tao moi truong ao python - virtual environment...
    python -m venv venv
)

:: Kich hoat moi truong ao
call venv\Scripts\activate

:: Cai dat thu vien tu requirements.txt
echo Dang cai dat cac thu vien can thiet...
pip install -r requirements.txt

:: Chay ung dung
echo Dang chay ung dung Flask...
python app.py

pause
