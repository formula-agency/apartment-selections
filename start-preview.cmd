@echo off
cd /d "%~dp0"
echo Open http://localhost:8080 in your browser.
echo Press Ctrl+C to stop the server.
python -m http.server 8080 --bind 127.0.0.1 --directory dist
pause
