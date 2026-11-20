@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo ==================================================
echo   CashBacker (Советник) - локальный запуск
echo ==================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Создание Python-окружения .venv...
    where py >nul 2>&1
    if %errorlevel%==0 (
        py -m venv .venv
    ) else (
        python -m venv .venv
    )
    if errorlevel 1 (
        echo Ошибка: не удалось создать виртуальное окружение Python.
        pause
        exit /b 1
    )
    echo Установка зависимостей backend...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -e ./backend
    if errorlevel 1 (
        echo Ошибка: не удалось установить зависимости backend.
        pause
        exit /b 1
    )
) else (
    echo [1/4] Python-окружение .venv найдено.
)

if not exist "frontend\node_modules" (
    echo [2/4] Установка зависимостей frontend...
    pushd frontend
    call npm install
    if errorlevel 1 (
        popd
        echo Ошибка: не удалось установить зависимости frontend.
        pause
        exit /b 1
    )
    popd
) else (
    echo [2/4] Зависимости frontend найдены.
)

if not defined DATABASE_URL (
    set "DATABASE_URL=sqlite:///./cashbacker.db"
)

echo [3/4] Инициализация и заполнение базы данных...
pushd backend
"%~dp0.venv\Scripts\python.exe" -m app.init_db
if errorlevel 1 (
    popd
    echo Ошибка при инициализации базы данных.
    pause
    exit /b 1
)
"%~dp0.venv\Scripts\python.exe" scripts\seed.py
if errorlevel 1 (
    popd
    echo Ошибка при заполнении базы данных.
    pause
    exit /b 1
)
popd

echo [4/4] Запуск серверов backend и frontend...
start "CashBacker Backend (:8000)" /D "%~dp0backend" cmd /k ""%~dp0.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
start "CashBacker Frontend (:5173)" /D "%~dp0frontend" cmd /k "set VITE_API_MODE=http&& npm run dev -- --port 5173"

timeout /t 3 /nobreak >nul
start "" "http://localhost:5173"

echo.
echo Система запущена:
echo   Frontend UI:   http://localhost:5173
echo   Backend API:   http://127.0.0.1:8000
echo   Swagger Docs:  http://127.0.0.1:8000/docs
echo.
echo Для остановки закройте окна Backend и Frontend.
pause
