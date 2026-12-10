@echo off
rem Abre ObseX mostrando el registro en esta ventana. Sirve para ver errores.
rem Lo normal es abrir ObseX.exe, que hace lo mismo sin ventana negra.
title ObseX
cd /d "%~dp0"
if exist "runtime\python.exe" (
  "runtime\python.exe" -I obsex_pc.py %*
  if errorlevel 1 pause
  exit /b
)
set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY (python --version >nul 2>nul && set "PY=python")
if not defined PY (
  echo.
  echo  Falta la carpeta "runtime" y tampoco hay Python 3.10 o mas nuevo en esta computadora.
  echo  Descomprimi de nuevo el archivo completo de ObseX, o instala Python con:
  echo     winget install Python.Python.3.12
  echo.
  pause
  exit /b 1
)
%PY% -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3, 10) else 1)"
if errorlevel 1 (
  echo.
  echo  Hace falta Python 3.10 o mas nuevo. El que hay instalado es mas viejo.
  echo.
  pause
  exit /b 1
)
%PY% -c "import fastapi, uvicorn, multipart" >nul 2>nul
if errorlevel 1 (
  echo.
  echo  Instalando lo necesario, una sola vez: fastapi, uvicorn y python-multipart, desde pypi.org
  echo.
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo  No se pudo instalar. Revisa la conexion a internet y volve a abrir este archivo.
    echo.
    pause
    exit /b 1
  )
)
%PY% obsex_pc.py %*
if errorlevel 1 pause
