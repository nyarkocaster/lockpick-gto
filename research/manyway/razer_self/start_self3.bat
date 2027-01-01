@echo off
rem Many-way theory, 1 January 2027, version 3: workers 20 to 26; spots drawn from real turn starts. To stop: stop_self3.bat.
cd /d "%~dp0"
if exist self_stop3 del self_stop3
for /L %%k in (20,1,26) do start "self %%k" /min /low cmd /c "..\manyway_train\venv312\Scripts\python.exe run_self3.py %%k > self_w%%k_screen.txt 2>&1"
