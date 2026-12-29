@echo off
rem Starts the LFS Race Engineer of this PC for the assistant that has this plugin. They
rem talk through this file. Setup leaves written where the program is since version 0.8.0.
setlocal
set "QUERY=%SystemRoot%\System32\reg.exe query"
set "PLACE=Software\Microsoft\Windows\CurrentVersion\App Paths\lfs-race-engineer.exe"
for %%r in (HKCU HKLM) do (
  for /f "tokens=2,*" %%a in ('%QUERY% "%%r\%PLACE%" /v Path 2^>nul') do (
    set "FOLDER=%%b"
    if exist "%%b\lfs-race-engineer.exe" goto start
  )
)
echo LFS Race Engineer 0.8.0 or later is not on this PC: https://github.com/fermga/LFS-Race-Engineer/releases/latest 1>&2
exit /b 1
:start
"%FOLDER%\lfs-race-engineer.exe" --mcp
