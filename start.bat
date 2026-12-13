@echo off
chcp 65001 > nul
title FAMILYMIRA // Пульт управления
color 0B

echo ========================================================
echo    FAMILYMIRA v1.30.0 — АВТОМАТИЧЕСКИЙ ВЗВОД СРЕДЫ
echo ========================================================
call "%~dp0hello\Scripts\activate.bat"
echo [OK] Виртуальное окружение (hello) активно!
echo.
echo Выберите действие:
echo   [1] Запустить сервер (http://127.0.0)
echo   [2] Прогнать тесты и проверку БД
echo   [3] Просто открыть консоль со средой (hello)
echo.
set /p choice="Введите номер (1-3): "

if "%choice%"=="1" (
    python manage.py runserver 127.0.0.1:8080
) else if "%choice%"=="2" (
    python manage.py check
    python manage.py test storage_control --noinput
    cmd /k
) else (
    cmd /k
)
