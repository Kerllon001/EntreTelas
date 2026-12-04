@echo off
setlocal
cd /d "%~dp0"
set "ENTRETELAS_PY="
if exist ".venv\Scripts\python.exe" set "ENTRETELAS_PY=%CD%\.venv\Scripts\python.exe"
if defined ENTRETELAS_PY goto executar
py -3.12 -c "import numpy, PIL" >nul 2>&1
if not errorlevel 1 (
    py -3.12 app.py --abrir %*
    goto fim
)
python -c "import numpy, PIL" >nul 2>&1
if not errorlevel 1 (
    python app.py --abrir %*
    goto fim
)
rem Aceita o runtime local fornecido pelo Codex Desktop, quando disponivel.
for /f "usebackq delims=" %%G in (`where git.exe 2^>nul`) do (
    if exist "%%~dpG..\..\..\python\python.exe" set "ENTRETELAS_PY=%%~dpG..\..\..\python\python.exe"
)
if defined ENTRETELAS_PY goto executar
for /f "usebackq delims=" %%P in (`powershell -NoProfile -Command "(Get-AppxPackage -Name 'OpenAI.CodexPrimaryRuntime*' -ErrorAction SilentlyContinue | Sort-Object Version -Descending | Select-Object -First 1).InstallLocation" 2^>nul`) do (
    if exist "%%P\dependencies\python\python.exe" set "ENTRETELAS_PY=%%P\dependencies\python\python.exe"
)
if defined ENTRETELAS_PY goto executar
echo Para usar o EntreTelas, instale o Python 3.12 e siga a secao de instalacao do README.md.
pause
exit /b 1
:executar
"%ENTRETELAS_PY%" app.py --abrir %*
:fim
if errorlevel 1 pause
