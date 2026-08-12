@echo off
cd /d "%~dp0"
echo ============================================
echo   EMVision one-click commit (add+commit+push)
echo ============================================
set /p MSG=Commit message: 
if "%MSG%"=="" set MSG=auto commit
echo.
git add -A
git commit -m "%MSG%"
git push
echo.
echo Done. Press any key to close.
pause >nul
