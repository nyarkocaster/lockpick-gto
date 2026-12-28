@echo off
rem Many-way theory: trains two networks on the graphics card, one after the other (theory chat, 28 December 2026).
rem 1) wideFull: the present wide size on all records. 2) big: about four times larger.
rem Logs: train_wideFull.log and train_big.log. Results: netWideFull.bin and netBig.bin in this folder.
if not defined MW_MIN (set MW_MIN=1 & start "many-way training" /min cmd /c "%~f0" & exit /b)
cd /d "%~dp0"
set DIMS=256,128,512,256
set HH=256
venv312\Scripts\python.exe train.py wideFull 60000 none netWideFull.bin > train_wideFull_screen.txt 2>&1
set DIMS=512,256,1024,512
set HH=512
venv312\Scripts\python.exe train.py big 80000 none netBig.bin > train_big_screen.txt 2>&1
