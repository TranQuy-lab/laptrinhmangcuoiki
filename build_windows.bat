@echo off
cd /d "%~dp0"
pip install iroh pyinstaller

echo [1/2] Dong goi May 2 (server.py - chay ngam, khong giao dien)...
pyinstaller --noconsole --onedir --collect-all iroh --name ProxyMay2 --distpath dist server.py
if errorlevel 1 goto :err

echo [2/2] Dong goi May 1 (client.py - tu mo App Dashboard bang Edge)...
pyinstaller --noconsole --onedir --collect-all iroh --name ProxyMay1 --distpath dist client.py
if errorlevel 1 goto :err

copy /Y "dist\ProxyMay2\*.bat" "dist\ProxyMay2\" >nul 2>&1
echo.
echo XONG! File chay:
echo   May 2: dist\ProxyMay2\ProxyMay2.exe  (kem 2 file .bat de bat/tat tu khoi dong)
echo   May 1: dist\ProxyMay1\ProxyMay1.exe
pause
exit /b 0

:err
echo Dong goi loi. Kiem tra Python va pip da cai chua.
pause
exit /b 1
