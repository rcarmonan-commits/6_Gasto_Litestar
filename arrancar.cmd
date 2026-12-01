@echo off
rem Doble clic para arrancar en Windows sin abrir PowerShell a mano.
rem   arrancar.cmd           -> sin Docker
rem   arrancar.cmd docker    -> con Docker
rem   arrancar.cmd pruebas   -> pruebas
set MODO=%1
if "%MODO%"=="" set MODO=local
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0arrancar.ps1" -Modo %MODO%
pause
