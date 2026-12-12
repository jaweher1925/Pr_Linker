@echo off
set PATH=%APPDATA%\Python\Python314\Scripts;%PATH%
if not defined EA_REPO set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
set EA=%EA_REPO%
echo ===================================================================
echo  LLM judge SONNET 5.5 (low) on the 611 pairs kept by R4 - 1,000 new PRs
echo  PAID - Anthropic API. If it stops, run it again: it continues.
echo ===================================================================
cd /d "%~dp0"
uv run --python 3.13 --project %EA% --with anthropic --with openpyxl --with pyarrow python run_judge_1000.py || goto :err
echo.
echo DONE. Open output\Sonnet_judge_1000_new_PRs_R4_kept.xlsx
pause
exit /b 0
:err
echo ERROR - take a screenshot of this window.
pause
