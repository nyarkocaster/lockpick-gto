@echo off
rem Many-way harvest, deep and wide, 40 minutes allowed per spot (theory chat, 27 December 2026).
rem Random three-player turn spots with stacks up to 35 pots behind and wide soft-edged ranges; keeps their river starts.
rem Runs 8 workers (numbers 20 to 27) at low priority, each in its own minimised window.
rem To stop cleanly: double-click stop_harvest.bat (each worker finishes the spot in hand, up to 40 minutes). Closing the windows also works.
cd /d "%~dp0"
if exist harvest_stop del harvest_stop
for /L %%k in (20,1,27) do start "harvest deep40 %%k" /min /low cmd /c "harvest40.exe pontiac.exe %%k 4000 300 deep 2400 > worker_%%k_screen.txt 2>&1"
echo Started 8 workers. Progress is in harvest_w20.log to harvest_w27.log in this folder.
timeout /t 8
