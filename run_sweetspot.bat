@echo off
title Sweet Spot Finder
color 0A
cd /d "D:\FYERS API\Sweetspot finder"

if not exist "config.py" (
    echo ERROR: config.py not found. Check folder path.
    pause & exit
)

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python not found in PATH.
    pause & exit
)

set DHAN_TOKEN_OK=0
python check_token.py >nul 2>&1
if %errorlevel%==0 set DHAN_TOKEN_OK=1

:MENU
cls
echo.
echo ============================================================
echo   SWEET SPOT FINDER
echo   D:\FYERS API\Sweetspot finder
echo ============================================================
echo.
echo   Fyers : AUTO  [reads from access_token.txt]
if "%DHAN_TOKEN_OK%"=="1" (
    echo   Dhan  : OK    [token active]
) else (
    echo   Dhan  : EXPIRED or MISSING  -- use Option 7 to update
)
echo.
echo ============================================================
echo.
echo   1. Run SWEET SPOT — ALL stocks
echo   2. Run SWEET SPOT — Single stock
echo   3. Run SESSION ANALYSIS — ALL stocks
echo   4. Run SESSION ANALYSIS — Single stock
echo   5. Show SUMMARY of saved results
echo   6. Install / Update dependencies
echo   7. Update Dhan Token
echo   8. Exit
echo.
set /p choice="Enter choice (1-8): "

if "%choice%"=="1" goto ALL
if "%choice%"=="2" goto SINGLE
if "%choice%"=="3" goto SESS_ALL
if "%choice%"=="4" goto SESS_SINGLE
if "%choice%"=="5" goto SUMMARY
if "%choice%"=="6" goto INSTALL
if "%choice%"=="7" goto UPDATE_DHAN
if "%choice%"=="8" goto END
goto MENU

:ALL
echo.
echo Running sweet spot analysis for all stocks...
echo Results save after each stock - safe to Ctrl+C and resume.
echo.
python main.py
echo.
pause & goto MENU

:SINGLE
echo.
set /p sym="Enter symbol (e.g. COFORGE, DLF, RELIANCE): "
echo.
python main.py --symbol %sym%
echo.
pause & goto MENU

:SESS_ALL
echo.
echo Running SESSION ANALYSIS for all stocks...
echo Detects morning / mid-morning / afternoon / closing behavior.
echo.
python main.py --sessions
echo.
pause & goto MENU

:SESS_SINGLE
echo.
set /p sym="Enter symbol for session analysis: "
echo.
python main.py --sessions --symbol %sym%
echo.
pause & goto MENU

:SUMMARY
echo.
python main.py --summary
echo.
pause & goto MENU

:INSTALL
echo.
echo Installing dependencies...
python -m pip install fyers-apiv3 dhanhq pandas numpy --upgrade
echo.
pause & goto MENU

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
echo   1. Click Generate new Access Token
echo   2. Copy the token
echo   3. Right-click here to paste below
echo.
set /p NEW_TOKEN="Paste new Dhan token: "
echo.
if "%NEW_TOKEN%"=="" (
    echo Cancelled.
    pause & goto MENU
)
python update_token.py "%NEW_TOKEN%"
if %errorlevel%==0 (
    echo Token updated successfully. Valid 24 hours.
    set DHAN_TOKEN_OK=1
) else (
    echo Update failed. Edit DHAN_ACCESS_TOKEN in config.py manually.
)
echo.
pause & goto MENU

:END
exit
