@echo off
title Instalacion Agente Biometrico ZK9500
echo.
echo ============================================
echo  Instalacion Agente Biometrico - Hotel
echo ============================================
echo.

set CARPETA=%~dp0
set PYTHON=%CARPETA%python\python.exe

:: Verificar si ya esta instalado Python portable
if exist "%PYTHON%" goto instalar_libs

echo [1/3] Descargando Python portable...
powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip' -OutFile '%CARPETA%python.zip'"
if errorlevel 1 (
    echo ERROR: No se pudo descargar Python. Verifique la conexion a internet.
    pause
    exit /b 1
)

echo [2/3] Instalando Python portable...
powershell -Command "Expand-Archive -Path '%CARPETA%python.zip' -DestinationPath '%CARPETA%python' -Force"
del "%CARPETA%python.zip"

:: Habilitar pip en Python embeddable
echo import site > "%CARPETA%python\python311._pth.tmp"
type "%CARPETA%python\python311._pth" >> "%CARPETA%python\python311._pth.tmp" 2>nul
move /y "%CARPETA%python\python311._pth.tmp" "%CARPETA%python\python311._pth" >nul

powershell -Command "Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile '%CARPETA%python\get-pip.py'"
"%PYTHON%" "%CARPETA%python\get-pip.py" --no-warn-script-location

:instalar_libs
echo [3/3] Instalando libreria websockets...
"%PYTHON%" -m pip install websockets --quiet --no-warn-script-location

:: Crear acceso directo en inicio de Windows
echo Configurando inicio automatico con Windows...
set STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
copy "%CARPETA%iniciar-lector.vbs" "%STARTUP%\agente-biometrico.vbs" >nul 2>nul

echo.
echo ============================================
echo  Instalacion completada correctamente
echo ============================================
echo.
echo El agente biometrico se iniciara automaticamente
echo cada vez que encienda la computadora.
echo.
echo Iniciando el agente ahora...
timeout /t 2 >nul
start "" wscript "%CARPETA%iniciar-lector.vbs"
pause
