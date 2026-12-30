@echo off
rem Links Lockpick GTO to the Claude desktop app. Keep this file in the same folder as pontiac-windows-x64.exe.
title Link Lockpick to Claude
cd /d "%~dp0"
if not exist "pontiac-windows-x64.exe" (
  echo This file needs pontiac-windows-x64.exe in the same folder.
  echo Download it from the Lockpick GTO releases page, put the two files together, and run this again.
  echo.
  pause
  exit /b 1
)
pontiac-windows-x64.exe mcp --install > "%TEMP%\lockpick-link.txt"
if errorlevel 1 (
  echo Lockpick could not be linked. What it said:
  echo.
  type "%TEMP%\lockpick-link.txt"
  echo.
  pause
  exit /b 1
)
echo Lockpick is linked to the Claude desktop app.
echo.
echo 1. Quit Claude completely: right-click its icon near the clock and choose Quit.
echo 2. Open Claude again.
echo 3. Start a chat and say: Use Lockpick to teach me a river spot.
echo.
echo Keep pontiac-windows-x64.exe in this folder. If you move it, run this file again.
echo To undo the link:  pontiac-windows-x64.exe mcp --remove
echo.
pause
