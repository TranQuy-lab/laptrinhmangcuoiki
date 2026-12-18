@echo off
rem run-win.bat — chay server.py ngam tren Windows (khong cua so console)
rem   run-win.bat          -> start
rem   run-win.bat stop     -> dung
rem   run-win.bat status   -> xem
setlocal
cd /d "%~dp0"
set QUIET=1
set C2_HOST=127.0.0.1
set C2_PORT=18443
set PROXY_PORT=18081

if /i "%1"=="stop" (
  where pythonw >nul 2>&1
  powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | Where-Object { $_.CommandLine -like '*server.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
  echo stopped
  exit /b 0
)
if /i "%1"=="status" (
  powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*server.py*' } | Select-Object ProcessId,Name,CommandLine | Format-List"
  netstat -ano | findstr ":18443 :18081"
  exit /b 0
)

rem pythonw.exe: Python GUI stub, khong tao console window, chay tiep tuc sau khi dong cmd
where pythonw >nul 2>&1
if errorlevel 1 (
  echo khong co pythonw.exe trong PATH — cai Python hoac dung py -3 -m ... 
  exit /b 1
)
start "" /b pythonw server.py
echo started (pythonw server.py)
