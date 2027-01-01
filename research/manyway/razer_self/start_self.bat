@echo off
rem Many-way theory, 1 January 2027: training records from the research solver's own river solves, 2 to 5 players, thin lines included.
rem 7 workers at low priority beside the harvest. Progress: self_w0.log to self_w6.log. To stop cleanly: stop_self.bat.
cd /d "%~dp0"
if exist self_stop del self_stop
for /L %%k in (0,1,6) do start "self %%k" /min /low cmd /c "..\manyway_train\venv312\Scripts\python.exe run_self.py %%k > self_w%%k_screen.txt 2>&1"
