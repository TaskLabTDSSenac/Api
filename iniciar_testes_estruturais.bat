@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Ambiente virtual nao encontrado. Prepare a .venv conforme o README.
    pause
    exit /b 1
)

if not exist "tests\estruturais\" (
    echo A pasta tests\estruturais nao existe.
    echo Crie a pasta e adicione nela seus arquivos de teste com o prefixo test_.
    pause
    exit /b 1
)

dir /b /a-d "tests\estruturais\test_*.py" >nul 2>&1
if errorlevel 1 (
    echo Nenhum arquivo test_*.py foi encontrado em tests\estruturais.
    echo Crie seu primeiro arquivo de teste nessa pasta e tente novamente.
    pause
    exit /b 1
)

echo Executando os testes estruturais...
".venv\Scripts\python.exe" -m pytest -v tests\estruturais
set "TEST_EXIT_CODE=%ERRORLEVEL%"

echo.
echo Codigo de saida do pytest: %TEST_EXIT_CODE%
pause
exit /b %TEST_EXIT_CODE%
