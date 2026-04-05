@echo off
title Sweet Spot Finder
color 0A
cd /d "D:\FYERS API\Sweetspot finder"

:: ============================================================
:: CHECK DHAN TOKEN EXPIRY ON EVERY LAUNCH
:: ============================================================
call :CHECK_DHAN_TOKEN

:MENU
cls
echo.
echo ============================================================
echo   SWEET SPOT FINDER
echo   D:\FYERS API\Sweetspot finder
echo ============================================================
echo.

:: Show live token status in header
if "%DHAN_TOKEN_OK%"=="1" (
    echo   Fyers  : AUTO  [reads from sector_monitor_config.json]
    echo   Dhan   : OK    [token active]
) else (
    echo   Fyers  : AUTO  [reads from sector_monitor_config.json]
    color 0C
    echo   Dhan   : EXPIRED or MISSING  ^<-- Update token ^(Option 6^)
    color 0A
)
echo.
echo ============================================================
echo.
echo  1. Run ALL stocks in watchlist
echo  2. Run SINGLE stock
echo  3. Show SUMMARY of saved results
echo  4. Install / Update dependencies
echo  5. Exit
echo  6. Update Dhan Token  [opens browser + updates config.py]
echo.
set /p choice="Enter choice (1-6): "

if "%choice%"=="1" goto ALL
if "%choice%"=="2" goto SINGLE
if "%choice%"=="3" goto SUMMARY
if "%choice%"=="4" goto INSTALL
if "%choice%"=="5" goto END
if "%choice%"=="6" goto UPDATE_DHAN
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
echo Installing / updating dependencies...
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
echo STEP 1: Opening Dhan API page in browser...
start https://web.dhan.co/apps/api
echo.
echo STEP 2: On that page:
echo   - Click "Generate new Access Token"
echo   - Click the copy icon next to the token
echo.
echo STEP 3: Come back here and paste the token.
echo         ^(Right-click in this window to paste^)
echo.
set /p NEW_TOKEN="Paste new Dhan token: "
echo.

if "%NEW_TOKEN%"=="" (
    echo No token entered. Cancelled.
    pause
    goto MENU
)

:: Use Python to safely update only the token line in config.py
echo Updating config.py...
python -c "
import re, sys

config_path = r'D:\FYERS API\Sweetspot finder\config.py'
new_token   = sys.argv[1]

try:
    with open(config_path, 'r') as f:
        content = f.read()

    pattern     = r'(DHAN_ACCESS_TOKEN\s*=\s*\").*?(\")'
    replacement = r'\g<1>' + new_token + r'\g<2>'
    new_content = re.sub(pattern, replacement, content)

    if new_content == content:
        print('ERROR: DHAN_ACCESS_TOKEN line not found in config.py')
        sys.exit(1)

    with open(config_path, 'w') as f:
        f.write(new_content)

    print('SUCCESS')
except Exception as e:
    print(f'ERROR: {e}')
    sys.exit(1)
" "%NEW_TOKEN%"

if %errorlevel%==0 (
    color 0A
    echo.
    echo ============================================================
    echo   Token updated successfully in config.py!
    echo   Valid for 24 hours.
    echo   Next update needed: tomorrow morning before running.
    echo ============================================================
    set DHAN_TOKEN_OK=1
) else (
    color 0C
    echo.
    echo   Update failed. Please edit config.py manually.
    echo   Set: DHAN_ACCESS_TOKEN = "your_token_here"
    color 0A
)
echo.
pause
goto MENU

:: ============================================================
:: CHECK_DHAN_TOKEN subroutine
:: Reads config.py - checks token is non-empty and looks valid
:: ============================================================
:CHECK_DHAN_TOKEN
set DHAN_TOKEN_OK=0
python -c "
import re, sys
try:
    with open(r'D:\FYERS API\Sweetspot finder\config.py', 'r') as f:
        content = f.read()
    match = re.search(r'DHAN_ACCESS_TOKEN\s*=\s*\"(.*?)\"', content)
    if match:
        token = match.group(1).strip()
        if token and token.startswith('eyJ') and len(token) > 50:
            sys.exit(0)
    sys.exit(1)
except:
    sys.exit(1)
" 2>nul
if %errorlevel%==0 set DHAN_TOKEN_OK=1
goto :eof

:: ============================================================
:END
exit
