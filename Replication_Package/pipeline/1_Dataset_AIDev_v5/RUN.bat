@echo off
set PATH=%APPDATA%\Python\Python314\Scripts;%PATH%
if not defined EA_REPO set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
set EA=%EA_REPO%
set RUN=uv run --python 3.13 --project %EA% --with anthropic --with openpyxl --with matplotlib
cd /d "%~dp0"
echo ===================================================================
echo  STEP 1 - download AIDev v5, task types, database (3-4 h the first time)
echo ===================================================================
%RUN% python step1_download_v5.py || goto :err
%RUN% python step2_task_type_v5.py || goto :err
%RUN% python step3_build_lake_v5.py || goto :err
%RUN% python step0_data_analysis_v3_v5.py || goto :err
echo.
echo DONE.
pause
exit /b 0
:err
echo ERROR - take a screenshot of this window.
pause
