@echo off
set PATH=%APPDATA%\Python\Python314\Scripts;%PATH%
if not defined EA_REPO set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
set EA=%EA_REPO%
cd /d "%~dp0"
echo ===================================================================
echo  STEP 8.2 - LLM judge on batch 2 (PAID - Anthropic API) - after RUN_R4
echo ===================================================================
uv run --python 3.13 --project %EA% --with anthropic --with openpyxl --with scipy python run_judge.py --sample batch2 || goto :err
echo.
echo DONE. Open output\LLM_judge_result_batch2PRs.xlsx
pause
exit /b 0
:err
echo ERROR - take a screenshot of this window.
pause
