@echo off
set PATH=%APPDATA%\Python\Python314\Scripts;%PATH%
if not defined EA_REPO set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
set EA=%EA_REPO%
cd /d "%~dp0"
echo ===================================================================
echo  RQ1.3 - Rule 4 vs LLM judge on the same 270 pairs (FREE)
echo ===================================================================
uv run --python 3.13 --project %EA% --with openpyxl --with scipy python combine_270.py || goto :err
echo.
echo DONE. Take your screenshot now, or open RQ1.3_270_pairs.xlsx
pause
exit /b 0
:err
echo ERROR - take a screenshot of this window.
pause
