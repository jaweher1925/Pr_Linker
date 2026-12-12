@echo off
set PATH=%APPDATA%\Python\Python314\Scripts;%PATH%
if not defined EA_REPO set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
set EA=%EA_REPO%
set RUN=uv run --python 3.13 --project %EA% --with anthropic --with openpyxl --with matplotlib
cd /d "%~dp0"
echo ===================================================================
echo  STEP 3 - Linker v5: R1 same repo, R2 30 days, R3 shared file (net diff)
echo ===================================================================
%RUN% python step4_run_linker_v5.py || goto :err
%RUN% python step4b_netdiff_v5.py || goto :err
echo.
echo DONE.
pause
exit /b 0
:err
echo ERROR - take a screenshot of this window.
pause
