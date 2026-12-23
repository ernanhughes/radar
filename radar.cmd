@echo off
setlocal
cd /d "%~dp0"
if not defined ZEROMODEL_ROOT set "ZEROMODEL_ROOT=C:\Projects\zeromodel"
set "PYTHONPATH=%ZEROMODEL_ROOT%\packages\core\src;%ZEROMODEL_ROOT%\packages\artifacts\src"
python -B -m radar_app.server %*
endlocal
