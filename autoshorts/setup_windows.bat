@echo off
setlocal
cd /d "%~dp0"
echo Installing AutoShorts V2 dependencies...
py -3.11 -m pip install --upgrade pip
py -3.11 -m pip install kokoro-onnx soundfile numpy requests
cd engine
call npm install
call npx playwright install chromium
cd ..
echo.
echo Setup finished. Run make_video.bat to create three videos.
pause
