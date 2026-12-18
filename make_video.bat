@echo off
setlocal
REM Paste your free provider keys below, after the = (no spaces, no quotes).
REM Leave a line empty if you do not have that key. Do not commit real keys to GitHub.
set GROQ_API_KEY=
set GEMINI_API_KEY=
REM Choose en or hi. Three styles will be created in this language.
set LANGUAGE=en
REM VIDEO_STYLE=all creates Roblox + Cartoon + Stickman. You can select one style.
set VIDEO_STYLE=all
set WORKERS=2
set PYTHONUNBUFFERED=1
cd /d "%~dp0"
py -3.11 pipeline\make_batch.py
if errorlevel 1 (
  echo.
  echo AutoShorts V2 stopped because a style failed. Completed videos are preserved.
) else (
  echo.
  echo All three videos are in the videos folder.
)
echo.
pause
