@echo off
rem Many-way theory: turns the harvested river starts into training records (rec folder). Low priority, 4 processes.
rem Safe to stop (close the window) and run again: it carries on from where it stopped. Progress: rec\progress_*.txt and convert_log.txt.
if not defined MW_MIN (set MW_MIN=1 & start "many-way convert" /min /low cmd /c "%~f0" & exit /b)
cd /d "%~dp0"
venv312\Scripts\python.exe convert.py 4 > convert_screen.txt 2>&1
