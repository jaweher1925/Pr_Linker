@echo off
set PATH=%APPDATA%\Python\Python314\Scripts;%PATH%
if not defined EA_REPO set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
set EA=%EA_REPO%
echo ===================================================================
echo  LLM judge with SONNET 5.5 (low) on the same 270 pairs  (PAID - Anthropic API)
echo  Opus 4.8 results are NOT run again.
echo ===================================================================
cd /d "%~dp0..\6_Sample_50PRs\2_LLM_judge_Sonnet"
uv run --python 3.13 --project %EA% --with anthropic --with openpyxl --with scipy python run_judge.py --sample 50 || goto :err
cd /d "%~dp0..\8_Sample_50PRs_from150\2_LLM_judge_Sonnet"
uv run --python 3.13 --project %EA% --with anthropic --with openpyxl --with scipy python run_judge.py --sample from150 || goto :err
cd /d "%~dp0"
uv run --python 3.13 --project %EA% --with openpyxl --with scipy --with scikit-learn python compare_opus_vs_sonnet.py || goto :err
echo.
echo DONE. Open Opus_vs_Sonnet_270_pairs.xlsx
pause
exit /b 0
:err
echo ERROR - take a screenshot of this window.
pause
