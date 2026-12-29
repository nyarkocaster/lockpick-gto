@echo off
rem Many-way theory, 29 December 2026: richer inputs (33 per hand, ranges ranked against the hands in play).
rem 1) converts all harvested river starts again with nturn33.exe into rec33 (about 30 GB; skipped if under 60 GB is free)
rem 2) converts the test set, 3) trains the wide network on the graphics card. Logs: convert_log.txt, train_wide33.log.
if not defined MW_MIN (set MW_MIN=1 & start "many-way inputs 33" /min /low cmd /c "%~f0" & exit /b)
cd /d "%~dp0"
set MW_REC=rec33
set MW_EXE=nturn33.exe
set MW_NEED_GB=60
venv312\Scripts\python.exe convert.py 4 > convert33_screen.txt 2>&1
if errorlevel 1 exit /b 1
venv312\Scripts\python.exe convert_test33.py > convert_test33_screen.txt 2>&1
set NF=33
set DIMS=256,128,512,256
set HH=256
set TRAIN=rec33/A_w*.bin;rec33/D_w2[0-6].bin
set TEST=old:test33/old.bin,deep:rec33/D_w27.bin
venv312\Scripts\python.exe train.py wide33 60000 none netWide33.bin > train_wide33_screen.txt 2>&1
