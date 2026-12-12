@echo off
REM ======================================================================
REM  Replication package - Jaweher Hichri (GVSU, 2026)
REM  Runs the thesis pipeline step by step. Edit ONE line below first.
REM ======================================================================
REM  Path to the research group's evolution-assurance repository:
set EA_REPO=C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance
REM  API keys (only for the paid judge steps and GitHub downloads):
REM    set ANTHROPIC_API_KEY=...   set GITHUB_TOKEN=...
set P=%~dp0pipeline

:menu
echo.
echo  ================= THESIS PIPELINE =================
echo   1  Dataset: download and prepare AIDev v5              (Section 3.3)
echo   2  Linker v3: reproduce the original study             (Section 3.4)
echo   3  Linker v5: rules R1-R3, candidate pairs             (Sections 3.5-3.7)
echo   4  Rule 4 on the labeled samples (50 + 150 PRs)        (Section 3.10)
echo   5  Opus 4.8 judge results, from saved answers  [free]  (Section 3.11)
echo   6  Combine the 270-pair comparison table               (Section 4.2.3)
echo   7  Sonnet 5.5 judge on the 270 pairs           [PAID]
echo   8  Compare Opus vs Sonnet, build Table 270     [free]  (Section 4.2.3)
echo   9  Draw the 1,000 new agent PRs                         (Section 4.2.4)
echo  10  Rule 4 on the 1,000 new PRs (2,335 pairs)            (Section 4.2.4)
echo  11  Cost estimate for the Sonnet run            [free]
echo  12  Sonnet 5.5 judge on the 611 R4-kept pairs    [PAID]  (Section 4.2.4)
echo  13  Build the results archive (570 pairs)                 (Chapter 4)
echo   A  Run all FREE steps in order (1-6, 8-11, 13)
echo   Q  Quit
set /p c=Choose: 
if /i "%c%"=="Q" goto :eof
if /i "%c%"=="A" goto all
call :s%c%
goto menu

:all
for %%i in (1 2 3 4 5 6 8 9 10 11 13) do call :s%%i
echo ALL FREE STEPS DONE.
goto menu

:s1
call "%P%\1_Dataset_AIDev_v5\RUN.bat" & goto :eof
:s2
call "%P%\2_Linker_v3_reproduce_paper\RUN_ALL_v3.bat" & goto :eof
:s3
call "%P%\3_Linker_v5_R1_R3\RUN.bat" & goto :eof
:s4
call "%P%\6_Sample_50PRs\1_R4\RUN_R4.bat"
call "%P%\7_Sample_150PRs\1_R4\RUN_R4.bat"
call "%P%\8_Sample_50PRs_from150\1_R4\RUN_R4.bat" & goto :eof
:s5
call "%P%\6_Sample_50PRs\2_LLM_judge_Opus\RUN_results_only.bat"
call "%P%\8_Sample_50PRs_from150\2_LLM_judge_Opus\RUN_results_only.bat" & goto :eof
:s6
call "%P%\RUN_combine_270.bat" & goto :eof
:s7
call "%P%\10_Judge_Opus_vs_Sonnet\RUN_1_Sonnet_judge_270_pairs.bat" & goto :eof
:s8
call "%P%\10_Judge_Opus_vs_Sonnet\RUN_2_compare_only.bat"
call "%P%\10_Judge_Opus_vs_Sonnet\RUN_3_table_270_with_Sonnet.bat" & goto :eof
:s9
call "%P%\9_New_1000PRs_R1_R4\1_Random_1000_PRs\RUN_draw.bat" & goto :eof
:s10
call "%P%\9_New_1000PRs_R1_R4\2_R4\RUN_R4.bat" & goto :eof
:s11
call "%P%\9_New_1000PRs_R1_R4\3_LLM_judge_Sonnet\RUN_0_check_cost_free.bat" & goto :eof
:s12
call "%P%\9_New_1000PRs_R1_R4\3_LLM_judge_Sonnet\RUN_Sonnet_611_R4_kept.bat" & goto :eof
:s13
call "%P%\11_Results_Archive\RUN_build_archive.bat" & goto :eof
