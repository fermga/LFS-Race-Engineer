@echo off
rem Starts the LFS Race Engineer of this PC for the assistant that has this plugin. They
rem talk through this file. Setup leaves written where the program is since version 0.8.0.
setlocal
set "SYSTEM=%SystemRoot%\System32"
set "PLACE=Software\Microsoft\Windows\CurrentVersion\App Paths\lfs-race-engineer.exe"
set "AGAIN="
set "PAGE="
:look
for %%r in (HKCU HKLM) do (
  for /f "tokens=1,2,*" %%a in ('%SYSTEM%\reg.exe query "%%r\%PLACE%" /v Path 2^>nul') do (
    set "FOLDER=%%c"
    if "%%a"=="Path" if exist "%%c\lfs-race-engineer.exe" goto start
  )
)
if defined AGAIN goto missing
rem A folder with letters that the code page of the console lacks can only be read in UTF-8.
set "AGAIN=yes"
for /f "tokens=2 delims=:." %%p in ('%SYSTEM%\chcp.com 2^>nul') do set "PAGE=%%p"
%SYSTEM%\chcp.com 65001 >nul 2>nul
goto look
:missing
if defined PAGE %SYSTEM%\chcp.com %PAGE% >nul 2>nul
echo LFS Race Engineer 0.8.0 or later is not on this PC: https://github.com/fermga/LFS-Race-Engineer/releases/latest 1>&2
exit /b 1
:start
if defined PAGE %SYSTEM%\chcp.com %PAGE% >nul 2>nul
"%FOLDER%\lfs-race-engineer.exe" --mcp
