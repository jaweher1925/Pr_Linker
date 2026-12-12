@echo off
set PATH=%APPDATA%\Python\Python314\Scripts;%PATH%
if not defined EA_REPO set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
set EA=%EA_REPO%
echo FREE: shows how many pairs and tokens, does NOT call the API.
cd /d "%~dp0"
uv run --python 3.13 --project %EA% --with openpyxl --with pyarrow python run_judge_1000.py --all --dry-run
pause
