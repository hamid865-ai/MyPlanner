@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3.8 -m pip install -r requirements-win7.txt
if errorlevel 1 goto failed
py -3.8 -m PyInstaller --noconfirm --clean --windowed --onedir --name "My Planner" --add-data "dashboard.ui;." --add-data "assets/pieces/01_desktop_scenic_background.jpg;assets/pieces" main.py
if errorlevel 1 goto failed
echo.
echo Build completed: dist\My Planner\My Planner.exe
echo Next: open MyPlanner.iss in Inno Setup and compile.
pause
exit /b 0
:failed
echo Build failed. Review the error above.
pause
exit /b 1
