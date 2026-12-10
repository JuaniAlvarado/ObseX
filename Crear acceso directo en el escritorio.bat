@echo off
cd /d "%~dp0"
set "DESTINO=Abrir ObseX.bat"
if exist "ObseX.exe" set "DESTINO=ObseX.exe"
powershell -NoProfile -Command "$d=[Environment]::GetFolderPath('Desktop'); $s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'ObseX.lnk')); $s.TargetPath=(Join-Path '%~dp0' '%DESTINO%'); $s.WorkingDirectory='%~dp0'; $s.IconLocation=(Join-Path '%~dp0' 'static\icons\obsex.ico'); $s.WindowStyle=7; $s.Description='ObseX'; $s.Save()"
if errorlevel 1 (
  echo No se pudo crear el acceso directo.
) else (
  echo Listo: hay un acceso directo "ObseX" en el escritorio.
)
pause
