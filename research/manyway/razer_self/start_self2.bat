@echo off
rem Many-way theory, 1 January 2027, version 2: workers 10 to 16; six spots in ten start from the network. To stop: stop_self2.bat.
cd /d "%~dp0"
if exist self_stop2 del self_stop2
for /L %%k in (10,1,16) do start "self %%k" /min /low cmd /c "..\manyway_train\venv312\Scripts\python.exe run_self2.py %%k > self_w%%k_screen.txt 2>&1"
