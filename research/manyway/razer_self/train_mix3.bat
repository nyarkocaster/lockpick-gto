@echo off
rem Many-way theory, 1 January 2027: continue the 33-input wide network on harvest records and the research solver's own records together (30% of each batch).
rem Labels further than 3 pots from showdown share are ignored. Result: netMix33b.bin, log train_mix33b.log (2 January, with records from real spot shapes).
if not defined MW_MIN (set MW_MIN=1 & start "many-way mixed training" /min cmd /c "%~f0" & exit /b)
cd /d "%~dp0"
set NF=33
set DIMS=256,128,512,256
set HH=256
set TRAIN=rec33/A_w*.bin;rec33/D_w2[0-6].bin
set TRAIN2=../manyway_self/self_w*[0-5].bin
set P2=0.3
set DMAX=3
set TEST=self:../manyway_self/self_w16.bin;../manyway_self/self_w26.bin,old:test33/old.bin,deep:rec33/D_w27.bin
set LR=3e-4
venv312\Scripts\python.exe train2.py mix33b 50000 netWide33.bin netMix33b.bin > train_mix33b_screen.txt 2>&1
