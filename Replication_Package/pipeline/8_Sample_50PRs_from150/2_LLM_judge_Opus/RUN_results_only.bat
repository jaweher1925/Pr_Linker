@echo off
set PATH=%APPDATA%\Python\Python314\Scripts;%PATH%
if not defined EA_REPO set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
set EA=%EA_REPO%
cd /d "%~dp0"
echo ===================================================================
echo  STEP 8.2 - results only (FREE - uses the saved answers)
echo ===================================================================
uv run --python 3.13 --project %EA% --with anthropic --with openpyxl --with scipy python run_judge.py --sample from150 --results-only || goto :err
echo.
echo DONE. Open output\LLM_judge_result_from150PRs.xlsx
pause
exit /b 0
:err
echo ERROR - take a screenshot of this window.
pause
