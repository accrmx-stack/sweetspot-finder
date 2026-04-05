@echo off
title Sweet Spot Finder
color 0A
cd /d "D:\FYERS API\Sweetspot finder"

:: ============================================================
:: CHECK FOLDER EXISTS
:: ============================================================
if not exist "config.py" (
    echo.
    echo ERROR: config.py not found in current folder.
    echo Make sure all files are in D:\FYERS API\Sweetspot finder\
    echo.
    pause
    exit
)

:: ============================================================
:: CHECK PYTHON
:: ============================================================
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo ERROR: Python not found in PATH.
    echo Install Python from python.org and add to PATH.
    echo.
    pause
    exit
)

:: ============================================================
:: CHECK DHAN TOKEN — uses separate check_token.py
:: ============================================================
set DHAN_TOKEN_OK=0
python check_token.py >nul 2>&1
if %errorlevel%==0 set DHAN_TOKEN_OK=1

:: ============================================================
:MENU
cls
echo.
echo ============================================================
echo   SWEET SPOT FINDER
echo   D:\FYERS API\Sweetspot finder
echo ============================================================
echo.
echo   Fyers : AUTO  [reads from sector_monitor_config.json]
if "%DHAN_TOKEN_OK%"=="1" (
    echo   Dhan  : OK    [token active]
) else (
    echo   Dhan  : EXPIRED or MISSING  -- use Option 5 to update
)
echo.
echo ============================================================
echo.
echo   1. Run ALL stocks in watchlist
echo   2. Run SINGLE stock
echo   3. Show SUMMARY of saved results
echo   4. Install / Update dependencies
echo   5. Update Dhan Token
echo   6. Exit
echo.
set /p choice="Enter choice (1-6): "

if "%choice%"=="1" goto ALL
if "%choice%"=="2" goto SINGLE
if "%choice%"=="3" goto SUMMARY
if "%choice%"=="4" goto INSTALL
if "%choice%"=="5" goto UPDATE_DHAN
if "%choice%"=="6" goto END
goto MENU

:: ============================================================
:ALL
echo.
echo Starting full watchlist analysis...
echo Results save after each stock - safe to Ctrl+C and resume.
echo.
python main.py
echo.
echo Done. Check results folder.
pause
goto MENU

:: ============================================================
:SINGLE
echo.
set /p sym="Enter symbol (e.g. COFORGE, INFY, RELIANCE): "
echo.
echo Running analysis for %sym%...
echo.
python main.py --symbol %sym%
echo.
echo Done. Check results folder.
pause
goto MENU

:: ============================================================
:SUMMARY
echo.
python main.py --summary
echo.
pause
goto MENU

:: ============================================================
:INSTALL
echo.
echo Installing dependencies...
echo.
pip install fyers-apiv3 dhanhq pandas numpy --upgrade
echo.
echo Done.
pause
goto MENU

:: ============================================================
:UPDATE_DHAN
cls
echo.
echo ============================================================
echo   DHAN TOKEN UPDATE
echo ============================================================
echo.
echo Opening Dhan API page in browser...
start https://web.dhan.co/apps/api
echo.
echo Steps:
echo   1. On browser page - click Generate new Access Token
echo   2. Click the copy icon next to the token ^(eyJ...^)
echo   3. Come back here - right-click to paste below
echo.
set /p NEW_TOKEN="Paste new Dhan token: "
echo.

if "%NEW_TOKEN%"=="" (
    echo No token entered. Cancelled.
    pause
    goto MENU
)

:: Call separate Python script to update config.py
python update_token.py "%NEW_TOKEN%"

if %errorlevel%==0 (
    echo.
    echo Token saved. Valid for 24 hours.
    set DHAN_TOKEN_OK=1
) else (
    echo.
    echo Update failed. Edit DHAN_ACCESS_TOKEN in config.py manually.
)
echo.
pause
goto MENU

:: ============================================================
:END
exit
