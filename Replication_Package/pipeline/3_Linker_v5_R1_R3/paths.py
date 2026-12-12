"""Shared paths for all steps of Sprint 4 (same file in every step folder).
REPO = Mohamed's evolution-assurance repo (data + the paper's linker/judge code). Change it here or set EA_REPO."""
import os

REPO = os.environ.get("EA_REPO", r"C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance")
if not os.path.isdir(REPO):
    REPO = os.path.expanduser("~/ea")
HERE = os.path.dirname(os.path.abspath(__file__))          # this step folder
S4 = os.path.dirname(HERE)                                  # ...\Sprint4_Linker
RAW_V5 = os.path.join(REPO, "data", "raw_v5")              # step 1: AIDev v5 tables
RAW_V3 = os.path.join(REPO, "data", "raw_linker")          # AIDev v3 tables (used for task types)
DB = os.path.join(REPO, "data", "duckdb", "aidev_v5.duckdb")
V5_REPO = "hao-li/AIDev-7.6M"
OUT1 = os.path.join(S4, "3_Linker_v5_R1_R3", "output")     # R1-R3 results
OUT2 = os.path.join(S4, "4_Rule4_R4", "output")            # R4 results
RESULTS = os.path.join(OUT1, "results")
RESULTS_R4 = os.path.join(OUT2, "results")
ROOT = OUT1
MANUAL = os.path.join(S4, "5_Manual_check")                # ground truth (my labels)
JUDGE = os.path.join(S4, "6_LLM_judge", "output")
for d in (RESULTS, RESULTS_R4):
    os.makedirs(d, exist_ok=True)
