@echo off
set PATH=%APPDATA%\Python\Python314\Scripts;%PATH%
if not defined EA_REPO set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
set EA=%EA_REPO%
cd /d "%~dp0"
echo  Compare Opus 4.8 vs Sonnet 5.5 (FREE - uses the saved answers, no API call)
uv run --python 3.13 --project %EA% --with openpyxl --with scipy --with scikit-learn python compare_opus_vs_sonnet.py || goto :err
echo DONE. Open Opus_vs_Sonnet_270_pairs.xlsx
pause
exit /b 0
:err
echo ERROR - take a screenshot of this window.
pause
