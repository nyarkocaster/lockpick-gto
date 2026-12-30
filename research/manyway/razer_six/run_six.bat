@echo off
rem Many-way theory, 30 December 2026: memory-light turn solver on a six-player test spot, then a longer five-player run.
rem Results: six_log.txt and five_log.txt in this folder. Runs at low priority beside the harvest.
if not defined MW_MIN (set MW_MIN=1 & start "many-way six" /min /low cmd /c "%~f0" & exit /b)
cd /d "%~dp0"
set HH=256
set DIMS=256,128,512,256
set NT_LIGHT=1
set NT_TNB=1
set NT_TKR=0
set NT_TREM=0.005
set NT_DAMP=0.5
set NT_MIX=0.5
set NT_RIVERS=13
set NT_ROUNDS=4
nturnL.exe six.txt 120 netWide33.bin > six_log.txt 2>&1
set NT_ROUNDS=10
nturnL.exe five.txt 120 netWide33.bin > five_log.txt 2>&1
