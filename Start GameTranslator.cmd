@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m gametranslator
if errorlevel 1 pause
