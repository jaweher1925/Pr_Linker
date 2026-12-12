@echo off
set PATH=%APPDATA%\Python\Python314\Scripts;%PATH%
if not defined EA_REPO set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
set EA=%EA_REPO%
cd /d "%~dp0"
uv run --python 3.13 --project %EA% --with openpyxl --with scipy --with scikit-learn python table_270_with_sonnet.py
pause
