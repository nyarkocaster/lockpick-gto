@echo off
rem Many-way theory, 1 January 2027: continue the 33-input wide network on records from the research solver's own river solves.
rem Reads ..\manyway_self\self_w0..5.bin, tests on self_w6.bin and the old test set. Result: netSelf33.bin, log train_self33.log.
if not defined MW_MIN (set MW_MIN=1 & start "many-way self training" /min cmd /c "%~f0" & exit /b)
cd /d "%~dp0"
set NF=33
set DIMS=256,128,512,256
set HH=256
set TRAIN=../manyway_self/self_w*[0-5].bin
set TEST=self:../manyway_self/self_w16.bin,old:test33/old.bin
set LR=5e-4
venv312\Scripts\python.exe train.py self33 40000 netWide33.bin netSelf33.bin > train_self33_screen.txt 2>&1
